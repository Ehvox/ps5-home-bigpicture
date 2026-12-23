# L'appli Spotify d'Android, vue et pilotée par sa « session multimédia » (ce que lisent aussi une montre ou un casque) : titre, pochette, position, commandes.
#  - android.py appelle tour() à chaque passage ; toutes les demandes à Android partent de là, jamais d'un autre fil ;
#  - PS5 Nav lit l'état et envoie ses commandes en http sur 127.0.0.1 (port et jeton dans medias/spotify.json) ;
#  - lancer une liste = ouvrir sa page dans l'appli cachée et appuyer sur « Lecture », comme à la main.
import http.server, json, os, queue, re, secrets, struct, subprocess, threading, time, urllib.parse, urllib.request
import gbinder
D = os.path.dirname(os.path.abspath(__file__)); SPOTIFY = 'com.spotify.tv.android'; OK, REVEIL = 28, 143
MGR, CTL = 'android.media.session.ISessionManager', 'android.media.session.ISessionController'
# numéros d'Android 16, lus dans framework.jar
SESSIONS, PAQUET, JOUER, PAUSE, SUIVANT, PRECEDENT, ALLER, PERSO, META, ETAT = 2, 5, 17, 22, 24, 25, 28, 31, 32, 33
RECO = ['37i9dQZF1DWTyiBJ6yEqeu', '37i9dQZF1DWYN9NBqvY7Tx', '37i9dQZF1DXdLEN7aqioXM', '37i9dQZF1DX1X23oiQRTB5', '37i9dQZEVXbIPWwFssbupI', '37i9dQZF1DWZjmJmeiazwd', '37i9dQZF1DWYRNXjFoiid2', '37i9dQZF1DXcBWIGoYBM5M', '37i9dQZF1DX4WYpdgoIcn6', '37i9dQZF1DWZeKCadgRdKQ']      # à écouter en jouant : listes tenues par Spotify
now = time.monotonic; dit = lambda *a: print(*a, flush=True)
def dossiers():      # dossiers medias/ lus par PS5 Nav : celui des sources du thème (« depot », écrit par install-androidtv.sh) et celui du thème en place
    d = lit('depot', None, brut=True); return [x for x in ([d + '/medias'] if d else []) + [os.path.expanduser('~/homebrew/themes/PS5 Home/medias')] if os.path.isdir(x)]
def lit(f, d, brut=False):
    try:
        with open(D + '/' + f) as x: return x.read().strip() if brut else json.load(x)
    except (OSError, ValueError): return d
def ecrit(f, v): t = D + '/' + f + '.tmp'; json.dump(v, open(t, 'w'), ensure_ascii=False); os.replace(t, D + '/' + f)
def oembed(uri):
    r = urllib.request.urlopen(urllib.request.Request('https://open.spotify.com/oembed?url=' + urllib.parse.quote(uri), headers={'User-Agent': 'Mozilla/5.0'}), timeout=10); d = json.load(r)
    return d.get('title') or '', d.get('thumbnail_url') or ''

class Colis:      # lecture d'un « Parcel » Android
    def __init__(self, r):
        b = []
        while r.bytes_remaining() >= 4: b.append(r.read_uint32()[1])
        self.b = struct.pack(f'<{len(b)}I', *b); self.o = 0
    def n(self, f, t): v = struct.unpack_from('<' + f, self.b, self.o)[0]; self.o += t; return v
    def i(self): return self.n('i', 4)
    def q(self): return self.n('q', 8)
    def texte(self, larg):
        n = self.i()
        if n < 0: return None
        v = self.b[self.o:self.o + n * larg].decode('utf-16-le' if larg == 2 else 'utf8', 'replace'); self.o += ((n + 1) * larg + 3) & ~3; return v
    def car(self):      # CharSequence ; mis en forme : non lu
        if self.i() != 1: raise ValueError('texte mis en forme')
        return self.texte(1)
    def bundle(self):
        n = self.i(); r = {}
        if n <= 0: return r
        fin = self.o + 4 + n; self.i()
        try:
            for _ in range(self.i()): c = self.texte(2); r[c] = self.val(self.i())
        except (ValueError, struct.error): pass      # type inconnu : on garde ce qui précède
        self.o = fin; return r
    def val(self, t):
        if t in (0, 10): return self.texte(2) if t == 0 else self.car()
        if t in (1, 9): return self.i()
        if t == 3: return self.bundle()
        if t == 6: return self.q()
        if t in (7, 8): return self.n('fd'[t - 7], (4, 8)[t - 7])
        if t in (2, 4, 11, 12, 16, 17, 21): n = self.i(); self.o += (n + 3) & ~3; return None
        if t != -1: raise ValueError(t)
genre = lambda u: 'collection' if ':collection' in u else (u.split(':') + ['', ''])[1]
image = lambda u, t: re.sub(r'^https://[^/]+/image/ab67616d0000[0-9a-f]{4}', 'https://i.scdn.co/image/ab67616d0000' + t, u or '')

class Musique:
    def __init__(self):
        self.v = 1; self.cond = threading.Condition(); self.cmds = queue.SimpleQueue(); self.r, self.w = os.pipe2(os.O_NONBLOCK | os.O_CLOEXEC); self.c = self.tache = None; self.veut = []; self.lu = self.quand = self.vite = self.joue_a = 0; self.jeton = secrets.token_hex(12)
        self.e = {'phase': 'pret', 'nom': 'Spotify', 'message': '', 'actif': False, 'statut': 'idle', 'titre': None, 'ctx': None, 'pos': 0, 't': 0, 'vit': 0, 'vol': lit('musique.json', {}).get('vol', 100), 'melange': False, 'rep': 'off', 'suite': [], 'autre': False, 'recents': lit('recents.json', []), 'reco': lit('reco.json', {}).get('l', [])}
        self.fil = queue.SimpleQueue(); self.son = threading.Event(); m = self
        class H(http.server.BaseHTTPRequestHandler):      # GET /JETON/etat?v=N (attend un changement, 25 s au plus)   GET /JETON/cmd?c=…
            def log_message(self, *a): pass
            def do_GET(self):
                u = urllib.parse.urlsplit(self.path); ch = u.path.split('/'); q = dict(urllib.parse.parse_qsl(u.query))
                if len(ch) != 3 or not secrets.compare_digest(ch[1].encode(), m.jeton.encode()): self.close_connection = True; return
                if ch[2] == 'etat':
                    with m.cond: m.cond.wait_for(lambda: str(m.v) != q.get('v'), 25); b = {**m.e, 'v': m.v, 'h': int(time.time() * 1000)}
                else: b = {'r': m.demande(q)}
                b = json.dumps(b, ensure_ascii=False).encode(); self.send_response(200)
                for k, x in (('Content-Type', 'application/json; charset=utf-8'), ('Access-Control-Allow-Origin', '*'), ('Cache-Control', 'no-store'), ('Content-Length', str(len(b)))): self.send_header(k, x)
                self.end_headers(); self.wfile.write(b)
        class S(http.server.ThreadingHTTPServer):
            daemon_threads = True
            def handle_error(self, *a): pass
        s = S(('127.0.0.1', 0), H)
        for d in dossiers(): json.dump({'port': s.server_address[1], 'jeton': self.jeton}, open(d + '/spotify.json', 'w'))
        for f in (s.serve_forever, self.reseau, self.volume): threading.Thread(target=f, daemon=True).start()
    def bouge(self, **k):
        with self.cond:
            if all(self.e.get(a) == b for a, b in k.items()): return
            self.e.update(k); self.v += 1; self.cond.notify_all()
    joue = property(lambda self: self.e['actif'] and self.e['statut'] in ('playing', 'buffering'))
    def garde(self): return bool(self.joue or self.tache or self.veut or self.e['titre'] and now() - self.joue_a < 600)      # en jeu : Android reste là pour la musique, encore 10 min après une pause
    # -- fil http
    def demande(self, q):
        if self.e['phase'] == 'jeu' or q.get('c') not in ('jouer', 'bascule', 'pause', 'suivant', 'precedent', 'aller', 'vol', 'melange', 'rep'): return False
        if q['c'] == 'jouer' and (self.e['autre'] or not re.fullmatch(r'spotify:[\w:.%-]{3,200}', q.get('uri', ''))): return False
        if q['c'] == 'vol': self.bouge(vol=max(0, min(100, int(q['v'])))); ecrit('musique.json', {'vol': self.e['vol']}); self.son.set(); return True
        self.cmds.put(q); os.write(self.w, b'.'); return True
    # -- fil réseau : noms et pochettes des listes, relus chez Spotify
    def reseau(self):
        while True:
            try: c = self.fil.get(timeout=3600)
            except queue.Empty: c = None
            if c:
                try: nom, img = oembed(c['uri'])
                except Exception: nom = img = ''      # liste privée
                t = self.e['titre'] or {}; nom = nom or {'collection': 'Titres likés', 'album': t.get('alb'), 'artist': t.get('art')}.get(c['type']) or 'Playlist avec « ' + t.get('nom', '') + ' »'
                self.bouge(recents=[{**c, 'nom': nom, 'img': img or t.get('img', '')}] + [x for x in self.e['recents'] if x['uri'] != c['uri']][:11]); ecrit('recents.json', self.e['recents'])
                if (self.e['ctx'] or {}).get('uri') == c['uri']: self.bouge(ctx={**c, 'nom': nom})
            if self.e['phase'] != 'jeu' and time.time() - lit('reco.json', {}).get('d', 0) > 3 * 86400:
                l = []
                for i in RECO:
                    try: n, g = oembed('spotify:playlist:' + i); l.append({'uri': 'spotify:playlist:' + i, 'type': 'playlist', 'nom': n, 'img': g})
                    except Exception: pass
                if len(l) >= 5: ecrit('reco.json', {'d': time.time(), 'l': l}); self.bouge(reco=l)
    # -- fil du son : volume de la musique ; 100 % pour les autres applis (PipeWire retient un seul volume pour tout Android)
    def volume(self):
        while True:
            self.son.wait(); self.son.clear(); fin = now() + 8
            while now() < fin and not self.son.is_set():
                v = 100 if self.e['autre'] else self.e['vol']; vu = 0
                try:
                    for x in json.loads(subprocess.run(['pactl', '-f', 'json', 'list', 'sink-inputs'], capture_output=True, text=True, timeout=3).stdout or '[]'):
                        if x['properties'].get('application.name') == 'Waydroid':
                            vu = 1
                            if any(c['value_percent'] != f'{v}%' for c in x['volume'].values()): subprocess.run(['pactl', 'set-sink-input-volume', str(x['index']), f'{v}%'], timeout=3)
                except (OSError, ValueError, KeyError, subprocess.SubprocessError): pass
                if vu: break
                time.sleep(.3)
    # -- Android (fil principal)
    def envoie(self, code, *a, c=None):
        c = c or self.c; q = c.new_request()
        for x in a: q.append_string16(x) if isinstance(x, str) else q.append_int32(0) if x is None else q.append_int64(x)
        r, st = c.transact_sync_reply(code, q)
        if st or not r: raise OSError(f'demande {code} : {st}')
        return r.init_reader()
    def trouve(self):      # la session de l'appli Spotify, parmi celles d'Android
        sm = gbinder.ServiceManager('/dev/anbox-binder', 'aidl6', 'aidl3'); r, _ = sm.get_service_sync('media_session')
        if not r: return
        m = gbinder.Client(r, MGR); q = m.new_request(); q.append_int32(0); q.append_int32(0); p, st = m.transact_sync_reply(SESSIONS, q)
        if st or not p: return
        x = p.init_reader()
        if x.read_int32()[1]: return
        for _ in range(x.read_int32()[1]):
            x.read_int32(); x.read_int32(); c = gbinder.Client(x.read_object(), CTL); y = self.envoie(PAQUET, c=c); y.read_int32()
            if y.read_string16() == SPOTIFY: return c, sm
    def perdu(self, phase='pret'): self.c = self.tache = None; self.bouge(phase=phase, actif=False, statut='idle', titre=None, ctx=None, vit=0)
    def lire(self):
        self.lu = now()
        try:
            if not self.c:
                t = self.trouve()
                if not t: return self.e['titre'] and self.perdu(self.e['phase'])
                self.c, self.sm = t
            p = Colis(self.envoie(ETAT)); st = 0
            if p.i() == 0 and p.i(): st = p.i()
            if st in (0, 1, 7): return self.bouge(actif=False, statut='idle', titre=None, ctx=None, vit=0)
            pos, vit, maj, _, _ = p.q(), p.n('f', 4), p.q(), p.q(), p.q(); act = set()
            for _ in range(p.i()): p.i(); act.add(p.texte(2)); p.car(); p.i(); p.bundle()
            p = Colis(self.envoie(META)); m = p.bundle() if p.i() == 0 and p.i() else {}
        except (OSError, ValueError, struct.error, TypeError, AttributeError) as x: self.c = None; return dit('musique :', x)
        g = lambda k: m.get('android.media.metadata.' + k) or ''; i = g('ART_URI') or g('ALBUM_ART_URI'); u = m.get('com.spotify.music.extra.CONTEXT_URI') or ''; e = self.e
        statut = {2: 'paused', 3: 'playing'}.get(st, 'buffering'); vit = vit if st == 3 else 0
        t = {'uri': g('MEDIA_ID') or g('TITLE'), 'type': 'track', 'nom': g('TITLE') or g('DISPLAY_TITLE'), 'art': g('ARTIST') or g('DISPLAY_SUBTITLE'), 'alb': g('ALBUM'), 'img': image(i, 'b273'), 'ims': image(i, '4851'), 'duree': g('DURATION') or 0}
        k = {'actif': True, 'statut': statut, 'titre': t if t['nom'] else e['titre'], 'melange': 'TURN_SHUFFLE_OFF' in act, 'rep': 'track' if 'TURN_REPEAT_OFF' in act else 'context' if 'TURN_REPEAT_ONE_ON' in act else 'off'}
        h = int(time.time() * 1000); pos += int((time.clock_gettime(time.CLOCK_BOOTTIME) * 1000 - maj) * vit)
        if vit != e['vit'] or statut != e['statut'] or t['uri'] != (e['titre'] or {}).get('uri') or abs(e['pos'] + (h - e['t']) * e['vit'] - pos) > 700: k.update(pos=max(0, pos), t=h, vit=vit)      # sinon l'avance déjà affichée est bonne : ne rien réveiller
        if u != (e['ctx'] or {}).get('uri', ''): x = next((x for x in e['recents'] if x['uri'] == u), None); k['ctx'] = {'uri': u, 'type': genre(u), 'nom': x['nom'] if x else ''} if u else None
        if st == 3 and u and genre(u) in ('playlist', 'album', 'artist', 'show', 'collection') and (e['recents'] or [{}])[0].get('uri') != u and self.retenu != u: self.retenu = u; self.fil.put({'uri': u, 'type': genre(u)})
        if statut != 'paused' and not self.joue: self.son.set()
        if statut != 'paused': self.joue_a = now()
        self.bouge(**k)
    retenu = None
    def lance(self, sv, uri):      # étapes, avec l'attente avant la suivante ; l'appli reste cachée
        a = sv.a; froid = not self.e['titre']; ou = lambda: (self.e['ctx'] or {}).get('uri'); avant = ou(); fait = lambda: self.joue and ou() != avant
        if froid: self.bouge(phase='demarre')
        a.clav.touche(REVEIL, .005); a.p.launchIntent('android.intent.action.VIEW', uri); a.p.setprop('waydroid.active_apps', 'Waydroid'); t = now()
        while now() - t < 20 and a.plan(SPOTIFY) != 0: a.cherche((SPOTIFY,)); yield .1
        yield 3 if froid else .8
        for _ in range(7):
            if fait(): break
            a.clav.touche(OK, .02)
            for _ in range(12):
                yield .15
                self.lire()
                if fait(): break
        dit(f'  musique : {"liste lancée" if fait() else "la liste ne démarre pas"} en {now() - t:.1f} s')
        if not sv.appli: a.laissee = SPOTIFY
        self.bouge(phase='pret')
    def execute(self, sv, q):
        c = q['c']; e = self.e; T = e['titre']
        if c == 'jouer' or c == 'bascule' and not T:
            u = q.get('uri') or (e['recents'] or [{}])[0].get('uri')
            if u and u != (e['ctx'] or {}).get('uri'): self.tache = self.lance(sv, u); self.quand = 0; return
            c = 'bascule'
            if self.joue: return
        if not self.c or not T: return
        if c == 'bascule' or c == 'pause':
            p = self.joue
            if c == 'pause' and not p: return
            self.envoie(PAUSE if p else JOUER, 'android'); self.bouge(statut='paused' if p else 'playing', pos=int(e['pos'] + (time.time() * 1000 - e['t']) * e['vit']), t=int(time.time() * 1000), vit=0)
            if not p: self.son.set(); self.joue_a = now()
        elif c == 'suivant':
            for _ in range(max(1, min(10, int(q.get('n') or 1)))): self.envoie(SUIVANT, 'android')
        elif c == 'precedent': self.envoie(PRECEDENT, 'android')
        elif c == 'aller': self.envoie(ALLER, 'android', max(0, int(q['ms'])))
        elif c == 'melange': self.envoie(PERSO, 'android', 'TURN_SHUFFLE_' + ('ON' if q.get('v') == '1' else 'OFF'), None)
        elif c == 'rep': self.envoie(PERSO, 'android', {'context': 'TURN_REPEAT_ALL_ON', 'track': 'TURN_REPEAT_ONE_ON'}.get(q.get('v'), 'TURN_REPEAT_OFF'), None)
    def recoit(self):      # demandes arrivées par http
        try: os.read(self.r, 64)
        except BlockingIOError: pass
        while not self.cmds.empty(): self.veut.append(self.cmds.get())
        if self.veut and self.e['phase'] == 'pret' and not self.e['titre']: self.bouge(phase='demarre')
    def tour(self, sv):      # Android est prêt. Rend le temps d'attente voulu avant le prochain passage (ms), 0 : plus rien à faire, il peut être figé
        a, t = sv.a, now(); self.bouge(autre=bool(sv.appli and sv.appli.n != SPOTIFY))
        if self.veut or self.tache: a.degele()
        elif a.gele: return 0
        if self.veut and not self.tache:
            self.lire()
            while self.veut and not self.tache:
                try: self.execute(sv, self.veut.pop(0))
                except (OSError, ValueError, KeyError) as x: self.c = None; dit('musique :', x)
            self.vite = t + 2; self.lu = t - .9
            if not self.tache: self.bouge(phase='pret')
        if self.tache and t >= self.quand:
            try: self.quand = t + next(self.tache)
            except StopIteration: self.tache = None; self.vite = t + 2
        if t - self.lu >= (.15 if t < self.vite else 1): self.lire()
        return 50 if self.tache else 100 if t < self.vite else 500 if self.joue else 0
