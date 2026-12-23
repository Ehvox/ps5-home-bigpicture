#!/usr/bin/env python3
# Android TV tenu prêt derrière l'accueil PS5 (service bc250-android). Démarrer Android prend ~15 s : on ne le fait plus à chaque ouverture.
#  - une seule session, fenêtre invisible ; figée (aucun processeur) dès qu'aucune appli n'est ouverte, dégelée en ~50 ms ;
#  - lancer.sh se connecte à la prise et demande une appli : la connexion vit aussi longtemps que l'appli, dans les deux sens ;
#  - « Quitter » (menu PS) : l'appli est mise en pause et laissée telle quelle, elle reprend aussitôt. Vraiment refermée après 40 min, ou si on
#    la quitte deux fois de suite en moins de 15 s (appli bloquée : la troisième ouverture repart à neuf), ou si la mémoire manque ;
#  - un jeu démarre : Android est arrêté et sa mémoire rendue ; il revient tout seul quelques secondes après la fin du jeu ;
#  - Spotify (musique.py) : l'appli quittée continue de jouer, sur l'accueil et dans les jeux. Seule exception, GTA VI (Kyty) : Android est toujours arrêté.
#  - menu « … » de Médias, « Désinstaller » : même adresse, ?retirer=paquet ; Android retire l'appli, applis.py met la liste à jour ;
#  - PS5 Nav prévient dès l'appui (http sur 127.0.0.1, port et jeton dans medias/prise.json) : l'appli s'ouvre cachée pendant que Steam lance le raccourci.
# Demandes (une ligne JSON) : {"paquet":…, "url":…, "app":numéro Steam}   {"cmd":"etat"|"arret"|"tenir"}   (tenir : reste dégelé tant que la connexion dure)
import ctypes as C, json, os, secrets, select, signal, socket, subprocess, sys, time, types, urllib.parse
sys.path[:0] = ['/usr/lib/waydroid']
import dbus, gbinder
import tools.config, tools.helpers.drivers
from tools.interfaces import IPlatform
from xfen import X, Ecran, dessinee
from clavier import Clavier
from musique import Musique, dossiers
D = os.path.dirname(os.path.abspath(__file__)); RUN = os.environ.get('XDG_RUNTIME_DIR', '/run/user/1000'); PRISE = RUN + '/bc250-android.sock'
ACCUEILS = ('org.lineageos.tv.launcher', 'com.google.android.tungsten.setupwraith')      # 2e : assistant Google inachevé, il sert alors d'accueil
JOURNAL = os.path.expanduser('~/.local/share/Steam/logs/gameprocess_log.txt'); MAGASIN = 'com.android.vending'
BACK, WAKEUP, PAUSE = 158, 143, 201
SYSTEME = ('com.android.vending', 'com.android.tv.settings', 'com.android.documentsui', 'com.google.android.tv.remote.service')      # jamais désinstallées
now = time.monotonic; dit = lambda *a: print(*a, flush=True)
sys.stdout.reconfigure(line_buffering=True)

def jeu():      # un vrai jeu tourne-t-il ? 1 : oui (« reaper SteamLaunch AppId=… » ; nos tuiles de Médias ne comptent pas), 2 : GTA VI (Kyty)
    r = 0
    for p in os.listdir('/proc'):
        if p.isdigit():
            try: l = open(f'/proc/{p}/cmdline', 'rb').read(3000)
            except OSError: continue
            if b'kyty' in l.lower():      # Kyty ferme Steam pendant GTA VI : l'émulateur compte tout seul
                try:
                    if b'\0SteamLaunch\0' in l or open(f'/proc/{p}/comm').read().strip() == 'kyty_emulator': return 2
                except OSError: pass
            if b'\0SteamLaunch\0AppId=' in l and b'bc250-androidtv' not in l: r = 1
    return r
def libre(): return next(int(l.split()[1]) >> 10 for l in open('/proc/meminfo') if l.startswith('MemAvailable'))      # Mo
def conteneur(m, *a, t=20):
    try: return dbus.Interface(dbus.SystemBus().get_object('id.waydro.Container', '/ContainerManager'), 'id.waydro.ContainerManager').get_dbus_method(m)(*a, timeout=t)
    except dbus.DBusException as e: dit('conteneur', m, ':', e.get_dbus_message())

differe = lambda i, v: sum(x != y for x, y in zip(i, v)) > 4      # un petit logo sur fond noir compte déjà (Prime Video)

class Android:      # une session : cage + waydroid, fenêtre cachée
    def __init__(self, ecran):
        self.e = ecran; self.fen = 0; self.p = self.clav = None; self.pret = self.gele = self.montree = False; self.t0 = now(); self.pids = {}; self.scan = self.eveil = self.quand = 0; self.liste = self.laissee = self.vite = None
        try: self.accueil = [[tuple(x) for x in i] for i in json.load(open(D + '/accueil.json'))]
        except (OSError, ValueError, TypeError): self.accueil = []
        self.nom = RUN + '/bc250-android.wl'; self.args = types.SimpleNamespace(work='/var/lib/waydroid', config='/var/lib/waydroid/waydroid.cfg', cache={}, log='/dev/null')
        for f in (D + '/.taille', self.nom):
            if os.path.lexists(f): os.unlink(f)
        # l'image doit être en 1080p avant qu'Android ne démarre : on attend que la fenêtre ait été agrandie
        self.cage = subprocess.Popen(['cage', '--', 'bash', '-c', f'for i in $(seq 100); do [ -e "{D}/.taille" ] && break; sleep .03; done; echo "$WAYLAND_DISPLAY" > "{self.nom}"; exec waydroid session start'],
                                     env={k: v for k, v in os.environ.items() if k not in ('WAYLAND_DISPLAY', 'LD_PRELOAD', 'LD_LIBRARY_PATH')}, stderr=subprocess.DEVNULL)
    def vit(self): return self.cage.poll() is None
    def amorce(self):      # sans bloquer : Android a-t-il fini de démarrer ?
        if not self.p:
            a = self.args; tools.helpers.drivers.loadBinderNodes(a)
            sm = gbinder.ServiceManager('/dev/' + a.BINDER_DRIVER, a.SERVICE_MANAGER_PROTOCOL, a.BINDER_PROTOCOL)
            if not sm.is_present(): return
            r, _ = sm.get_service_sync(IPlatform.SERVICE_NAME)
            if not r: return
            self.p = IPlatform.IPlatform(r); self.sm = sm
        if self.p.getprop('sys.boot_completed', '') != '1': return
        self.clav = Clavier(RUN + '/' + open(self.nom).read().strip()); self.pret = True; dit(f'Android prêt en {now() - self.t0:.1f} s'); self.catalogue()
    def catalogue(self):      # liste des applis installées, pour l'onglet Médias
        if not self.liste or self.liste.poll() is not None: self.liste = subprocess.Popen(['python3', D + '/applis.py'], stdout=subprocess.DEVNULL)
    def retire(self, n):      # désinstalle. Le removeApp de Waydroid échoue pour ce qui vient du Play Store (il veut d'abord s'en déclarer l'installateur) :
        if self.p.getprop('ro.build.version.sdk', '') != '36': return self.p.removeApp(n) == 0      # on appelle donc le gestionnaire d'Android, comme son menu Paramètres
        r, _ = self.sm.get_service_sync('package'); c = gbinder.Client(r, 'android.content.pm.IPackageManager'); q = c.new_request()
        q.append_string16(n); q.append_int32(0xffffffff)      # deletePackageAsUser(paquet, dernière version, aucun rappel, utilisateur 0, options 0)
        for x in (0x73622a85, 0, 0, 0, 0, 0, 0, 0, 0): q.append_int32(x)      # les 7 premiers : un objet vide
        r, st = c.transact_sync_reply(51, q)      # numéro d'Android 16, lu dans framework.jar
        return not st and r.init_reader().read_int32()[1] == 0
    def degele(self):
        if self.gele: conteneur('Unfreeze'); self.gele = False
    def fige(self):
        if not self.gele: conteneur('Freeze'); self.gele = True
    def retient(self):      # empreinte de l'accueil d'Android (page Google), pour ne jamais le prendre pour une appli
        self.cherche(ACCUEILS); i = self.e.image(self.fen)
        if i and any(self.plan(h) == 0 for h in ACCUEILS) and all(differe(i, v) for v in self.accueil): self.accueil = [i] + self.accueil[:3]; json.dump(self.accueil, open(D + '/accueil.json', 'w'))
    def ferme_tout(self):      # referme les applis restées ouvertes : IWaydroidTask.removeAllVisibleRecentTasks()
        try:
            sm = gbinder.ServiceManager('/dev/anbox-hwbinder', 'hidl', 'hidl'); r, _ = sm.get_service_sync('vendor.waydroid.task@1.0::IWaydroidTask/default')
            if not r: return dit('fermeture : service absent')
            self.laissee = None; c = gbinder.Client(r, 'vendor.waydroid.task@1.0::IWaydroidTask'); c.transact_sync_reply(3, c.new_request())
        except Exception as x: dit('fermeture :', x)
    def plan(self, n):      # premier plan d'Android = oom_score_adj 0
        try: return int(open(f'/proc/{self.pids[n]}/oom_score_adj').read())
        except (KeyError, OSError, ValueError): self.pids.pop(n, 0); return 999
    def cherche(self, noms):
        if all(n in self.pids for n in noms) or now() - self.scan < .25: return
        self.scan = now(); v = {n.encode(): n for n in noms}
        for p in os.listdir('/proc'):
            if p.isdigit():
                try: n = v.get(open(f'/proc/{p}/cmdline', 'rb').read(200).split(b'\0')[0])
                except OSError: continue
                if n: self.pids[n] = p
    def arret(self):
        t = now(); conteneur('Stop', True); self.cage.terminate()
        try: self.cage.wait(5)
        except subprocess.TimeoutExpired: self.cage.kill(); self.cage.wait()
        dit(f'Android arrêté en {now() - t:.1f} s, {libre()} Mo libres')

class Service:
    rythme = 0
    def __init__(self):
        self.a = None; self.appli = None; self.tenus = []; self.retire = None; self.repos = self.magasin = self.echecs = 0; self.jeu = jeu(); self.tj = now() - (0 if self.jeu else 60); self.m = Musique(); self.tic = now(); self.f8 = 0; self.jeu == 2 and self.m.bouge(phase='jeu')
        self.e = Ecran(); X.XSetIOErrorHandler(IOE); self.f8k = X.XKeysymToKeycode(self.e.d, X.XStringToKeysym(b'F8')) & 255
        if os.path.exists(PRISE): os.unlink(PRISE)
        self.s = socket.socket(socket.AF_UNIX); self.s.bind(PRISE); os.chmod(PRISE, 0o600); self.s.listen(4); self.s.setblocking(False)
        self.h = socket.socket(); self.h.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); self.h.bind(('127.0.0.1', 0)); self.h.listen(4); self.h.setblocking(False); self.jeton = secrets.token_hex(12)
        for d in dossiers(): json.dump({'port': self.h.getsockname()[1], 'jeton': self.jeton}, open(d + '/prise.json', 'w'))
        self.ino = C.CDLL(None).inotify_init1(0o4000); self.suivi = None; self.suivre()
        self.depart = now() + (0 if float(open('/proc/uptime').read().split()[0]) > 180 else 25)      # laisse d'abord Steam s'ouvrir
    def suivre(self):      # journal des jeux de Steam : prévient à la seconde où un jeu démarre ou s'arrête
        try: i = os.stat(JOURNAL).st_ino
        except OSError: return
        if i != self.suivi: self.suivi = i; C.CDLL(None).inotify_add_watch(self.ino, JOURNAL.encode(), 2)
    # -- appli ouverte
    def ouvre(self, s, q):
        o = self.appli
        if o and s and not o.s and o.n == q['paquet']:      # Steam a fini de lancer le raccourci d'une appli déjà préparée
            o.s = s; o.app = int(q.get('app') or 0); dit(f'  Steam prêt à {now() - o.t:.2f} s'); return self.a and self.a.fen and self.a.e.voile(self.a.fen, True, o.app)
        if o: self.quitte('remplacée', ferme=False)
        self.appli = types.SimpleNamespace(s=s, n=q['paquet'], url=q.get('url') or '', app=int(q.get('app') or 0), t=now(), demande=0, vu=0, pret=0, sorti=0, img=0, avant=None, cat=now(), encore=0); self.repos = 0
        dit(f'{time.strftime("%H:%M:%S")} {"ouvrir" if s else "préparer"} {self.appli.n}' + ('' if self.a and self.a.pret else ' (Android pas encore prêt)')); self.depart = 0
    def demande(self):
        a, o = self.a, self.appli; a.degele(); a.clav.touche(WAKEUP, .005); o.avant = a.e.image(a.fen); a.e.voile(a.fen, True, o.app)
        r = a.p.launchIntent('android.intent.action.VIEW', o.url) if o.url else ''
        a.p.setprop('waydroid.active_apps', 'Waydroid')
        if r != o.n: a.p.launchApp(o.n)
        o.demande = now(); X.XGrabKey(a.e.d, self.f8k, 1 << 15, a.e.racine, 0, 1, 1)
    def suit(self):
        a, o = self.a, self.appli; t = now(); autres = ACCUEILS + ((a.laissee,) if a.laissee and a.laissee != o.n else ()); a.cherche((o.n,) + autres); p = a.plan(o.n)
        if p == 0 and not o.vu: o.vu = t
        if not a.montree and p != 0 and t - o.demande > 1.5 * (1 + o.encore) and o.encore < 4: o.encore += 1; dit(f'  relancée ({p})'); a.p.launchApp(o.n)      # demande perdue (appli tout juste refermée)
        chez = p != 0 and any(a.plan(h) == 0 for h in autres)      # l'accueil, ou l'appli laissée dessous
        o.sorti = o.sorti + 1 if a.montree and chez else 0
        if o.sorti == 2: return self.quitte("sortie de l'appli", ferme=False)
        if not o.s and t - o.t > 15: return self.quitte("Steam n'a pas suivi", ferme=True)
        if not a.montree and t - o.img > .05:
            o.img = t; i = a.e.image(a.fen); neuf = i and all(differe(i, v) for v in a.accueil + ([o.avant] if o.avant and a.laissee != o.n else []))
            o.pret = (o.pret or t) if o.vu and dessinee(i) and neuf else 0
            if o.s and ((o.pret and t - o.pret > .12) or (o.vu and t - o.vu > 9) or t - o.demande > 20):      # rien vu à temps : on montre quand même
                a.montree = True; a.e.voile(a.fen, False, o.app); dit(f'  montrée {"" if o.pret else "(délai) "}à {t - o.t:.2f} s, dont Android {t - o.demande:.2f} s'); self.echecs = 0
        if o.n == MAGASIN and t - o.cat > 5: o.cat = t; a.catalogue()      # appli installée ou retirée : sa tuile suit
    def quitte(self, pourquoi, ferme):
        a, o = self.a, self.appli; self.appli = None
        if a and a.fen: a.e.voile(a.fen, True, 0); a.montree = False
        if o.s: o.s.close()
        dit(f'{time.strftime("%H:%M:%S")} fin de {o.n} : {pourquoi}')
        if a and a.pret and o.demande:
            X.XUngrabKey(a.e.d, self.f8k, 1 << 15, a.e.racine); X.XFlush(a.e.d)
            self.m.lire(); joue = self.m.joue
            if joue: dit('  la musique continue')
            else: a.clav.touche(PAUSE, .01)      # sinon le son reprendrait au prochain dégel
            a.quand = now()
            vite = ferme and not joue and now() - o.t < 15; bloquee = vite and a.vite == o.n; a.vite = o.n if vite and not bloquee else None
            if ferme and not joue and (bloquee or libre() < 3500): a.ferme_tout()
            elif ferme: a.laissee = o.n
            elif a.laissee == o.n: a.laissee = None
        self.magasin = now() if o.n == MAGASIN else 0; self.repos = now() + (180 if self.magasin else 5)      # 5 s : Android referme son canal audio 3 s après la pause. Play Store : on laisse finir un téléchargement
    def coupe(self):
        if self.appli: self.quitte('Android arrêté', ferme=False)
        if self.a: self.a.arret(); self.a = None
        self.repos = 0; self.m.veut = []; self.m.perdu('jeu' if self.jeu == 2 else 'pret')
    # -- demandes
    def recoit(self, s):
        try: s.settimeout(1); q = json.loads(s.makefile().readline() or '{}')
        except (OSError, ValueError): return s.close()
        c = q.get('cmd')
        if q.get('paquet'): return self.ouvre(s, q)
        if c == 'tenir':
            if self.a and self.a.pret: self.a.degele(); s.sendall(b'ok\n')
            self.tenus.append(s); return
        if c == 'arret': self.coupe(); self.depart = now() + 3600
        try: s.sendall((json.dumps({'android': 'arrêté' if not self.a else 'démarre' if not self.a.pret else 'figé' if self.a.gele else 'éveillé', 'appli': self.appli and self.appli.n, 'jeu': self.jeu, 'libre_Mo': libre()}, ensure_ascii=False) + '\n').encode())
        except OSError: pass
        s.close()
    def appui(self):      # GET /JETON?paquet=…&url=…  ; mauvais jeton : on raccroche sans répondre
        try:
            s, _ = self.h.accept(); s.settimeout(.5); u = urllib.parse.urlsplit(s.recv(8192).split(b' ')[1].decode())
            if u.path == '/' + self.jeton and not self.jeu:
                q = dict(urllib.parse.parse_qsl(u.query)); s.sendall(b'HTTP/1.1 204 No Content\r\nAccess-Control-Allow-Origin: *\r\nConnection: close\r\n\r\n')
                if q.get('retirer'): self.retirer(q['retirer'])
                elif q.get('paquet') and not (self.appli and self.appli.n == q['paquet'] and not q.get('url')): self.ouvre(None, q)
            s.close()
        except (OSError, IndexError, ValueError): pass
    def retirer(self, n):      # désinstaller : seulement une appli de la liste, ni système ni ouverte
        try: ok = n in json.load(open(D + '/installees.json')) and n not in SYSTEME
        except (OSError, ValueError): ok = False
        if not ok or self.appli and self.appli.n == n: return dit('désinstaller', repr(n[:80]), ': refusé')
        self.retire = n; self.depart = 0
    def parti(self, s):      # l'autre bout a-t-il raccroché ?
        try: return s.recv(64) == b''
        except BlockingIOError: return False
        except OSError: return True
    def tour(self):
        a, o = self.a, self.appli; t = now()
        att = 20 if o and a and a.pret else 100 if a and not a.pret else self.rythme or 100 if self.repos else 10000
        l = [self.s, self.h, self.ino, self.m.r, X.XConnectionNumber(self.e.d)] + self.tenus + ([o.s] if o and o.s else [])
        po = select.poll()
        for f in l: po.register(f, select.POLLIN)
        prets = {f for f, _ in po.poll(att)}; t = now()
        for ty, w, larg, k in self.e.evenements():
            if ty == 16 and a and not a.fen and larg >= 300:
                self.e.voile(w, True, 0); self.e.taille(w, 1920, 1080); a.fen = w; open(D + '/.taille', 'w').close()
            elif ty == 2 and k == self.f8k and t - self.f8 > .15 and a and a.clav: self.f8 = t; X.XUngrabKeyboard(self.e.d, 0); X.XFlush(self.e.d); a.clav.touche(BACK, .02)      # rond = Retour
        if self.ino in prets:
            try: os.read(self.ino, 4096)
            except OSError: pass
        if self.ino in prets or t - self.tic > 10:
            self.tic = t; self.suivre(); j = jeu()
            if j != self.jeu:
                self.jeu = j; self.tj = t; dit(f'{time.strftime("%H:%M:%S")}', ('plus de jeu', 'un jeu démarre', 'GTA VI démarre')[j])
                if j == 2 or self.m.e['phase'] == 'jeu': self.m.bouge(phase='jeu' if j == 2 else 'pret')
            if self.a and (j and (not o or o.t < self.tj) or not o and libre() < 1500):      # le jeu passe avant, même si une appli était ouverte ; la musique, elle, reste (sauf GTA VI)
                if j == 2 or not self.m.garde() or libre() < 800: self.coupe()
                elif o: self.quitte('un jeu démarre', ferme=True)
                return
        if self.s.fileno() in prets:
            try: s, _ = self.s.accept(); self.recoit(s)
            except OSError: pass
        if self.h.fileno() in prets: self.appui()
        if self.m.r in prets: self.m.recoit()
        for s in self.tenus[:]:
            if s.fileno() in prets: s.setblocking(False); (self.parti(s) and (self.tenus.remove(s), s.close(), setattr(self, 'repos', t + 1)))
        a, o = self.a, self.appli
        if o and o.s and o.s.fileno() in prets:
            o.s.setblocking(False)
            if self.parti(o.s): self.quitte('fermée par Steam', ferme=True); return
        if a and not a.vit():
            dit('la session Android est tombée'); self.coupe(); self.echecs += 1; self.depart = now() + min(600, 10 * self.echecs ** 2); return
        if not a:
            if o or self.retire and not self.jeu or self.m.veut and self.jeu < 2 and libre() > 2500 or (t > self.depart and not self.jeu and t - self.tj > 20 and libre() > 4000): dit(time.strftime('%H:%M:%S'), 'démarrage'); self.a = Android(self.e)
            return
        if not a.pret:
            signal.alarm(20); a.amorce(); signal.alarm(0)
            if a.pret:
                self.repos = now() + 6
                for s in self.tenus: s.sendall(b'ok\n')
            elif t - a.t0 > 90: dit('Android ne démarre pas'); self.coupe(); self.echecs += 1; self.depart = now() + 60 * self.echecs
            return
        signal.alarm(20)      # un appel à Android qui ne revient pas : le service est relancé par systemd
        self.rythme = self.m.tour(self)
        if self.rythme: self.repos = max(self.repos, t + 5); a.quand = t      # la musique joue : Android reste éveillé
        if self.retire and not o:
            n, self.retire = self.retire, None; a.degele()
            try: x = 'demandé' if a.retire(n) else 'refusé par Android'
            except Exception as e: x = repr(e)
            dit(time.strftime('%H:%M:%S'), 'désinstaller', n, ':', x)
            if a.laissee == n: a.laissee = None
            self.magasin = t - 11; self.repos = t + 20      # la liste est relue dans 1 s puis toutes les 12 s
        if o: self.suit() if o.demande else self.demande()
        elif not self.tenus:
            if a.gele:
                if t - a.eveil > 1500:      # renouvelle le bail réseau (1 h)
                    a.degele(); self.repos = t + 5
                    if a.quand and t - a.quand > 2400: a.quand = 0; a.ferme_tout()
            elif not self.repos: self.repos = t + 2
            elif self.magasin and t - self.magasin > 12: self.magasin = t; a.catalogue()
            elif t > self.repos and (not a.liste or a.liste.poll() is not None): a.retient(); a.fige(); a.eveil = t; self.repos = 0
        signal.alarm(0)
IOE = C.CFUNCTYPE(C.c_int, C.c_void_p)(lambda d: os._exit(0))      # gamescope fermé
def main():
    C.CDLL(None).prctl(1, signal.SIGTERM); fini = []
    signal.signal(signal.SIGTERM, lambda *_: fini.append(1)); signal.signal(signal.SIGINT, lambda *_: fini.append(1)); signal.signal(signal.SIGPIPE, signal.SIG_IGN)
    v = Service(); dit('service prêt')
    if (conteneur('GetSession') or {}).get('state'): conteneur('Stop', True)      # reste d'une session précédente
    while not fini:
        v.tour()
        if v.jeu == 2 and not v.a and not v.appli:      # GTA VI : chaque Mo compte, on laisse la place à une boucle minuscule
            dit('service en veille'); os.unlink(PRISE); [os.set_inheritable(int(f), False) for f in os.listdir('/proc/self/fd') if int(f) > 2 and os.path.exists('/proc/self/fd/' + f)]; os.execv('/bin/sh', ['sh', D + '/veille.sh'])
    v.coupe(); os.unlink(PRISE)
if __name__ == '__main__': main()
