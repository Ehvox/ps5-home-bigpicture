#!/usr/bin/env python3
# Liste des applis Android installées, pour l'onglet « Médias » : medias/android.json { service: paquet }.
# Android démarré : la liste vient de lui (android.py relance ce script au démarrage et quand le Play Store est ouvert) et est gardée dans installees.json, relue sinon.
import json, os, re, shutil, subprocess
H = os.path.expanduser('~')
MOTIFS = {'youtube': r'youtube(?!.*music)', 'ytmusic': r'youtube.*music', 'prime': r'amazonvideo', 'canal': r'canal', 'molotov': r'molotov', 'netflix': r'netflix', 'disney': r'disney',
          'hbo': r'hbo|^com\.wbd', 'appletv': r'^com\.apple\.atve', 'crunchyroll': r'crunchyroll', 'twitch': r'twitch', 'spotify': r'spotify',
          'arte': r'\barte\b', 'francetv': r'francetv', 'tf1': r'\btf1\b|mytf1', 'm6': r'\bm6\b|m6replay'}
G = os.path.dirname(os.path.abspath(__file__)); C = G + '/installees.json'
try:
    pk = subprocess.run(['python3', '-I', G + '/reglage.py', 'applis'], capture_output=True, text=True, timeout=8).stdout.splitlines()
except Exception: pk = []
pk = dict(l.split('\t', 1) for l in pk if '\t' in l)
if 'com.android.vending' in pk: json.dump(pk, open(C, 'w'))
elif os.path.exists(C): pk = json.load(open(C))
CACHE = {'com.android.tv.settings', 'com.android.documentsui', 'com.google.android.tv.remote.service', 'com.android.vending'}      # applis du système
SANS = r''      # paquets sans tuile même installés, par exemple r'disney|youtube.*music'
if SANS: pk = {p: n for p, n in pk.items() if not re.search(SANS, p, re.I)}
try: depot = open(G + '/depot').read().strip()      # dossier des sources du thème, écrit par install-androidtv.sh
except OSError: depot = ''
T = H + '/homebrew/themes/PS5 Home'
tout = {i: p for i, m in MOTIFS.items() for p in sorted(pk) if re.search(m, p, re.I)}
M = (depot or T) + '/medias/'
try: fiches = {x['id'] for x in json.load(open(M + 'index.json'))}
except (OSError, ValueError): fiches = set(MOTIFS)
r = {i: p for i, p in tout.items() if i in fiches}      # tuile toujours présente ; les autres applis connues n'apparaissent que si elles sont installées, avec leur belle tuile
connues = {p: i for i, p in tout.items() if i not in fiches and os.path.exists(M + i + '.png')}
r['playstore'] = 'com.android.vending'
r['_autres'] = [{'id': connues.get(p) or 'a_' + p.replace('.', '_'), 'name': pk[p], 'and': p, 'icon': (connues.get(p) or 'and-' + p) + '.png', **({'logo': connues[p] + '-logo.png'} if p in connues and os.path.exists(M + connues[p] + '-logo.png') else {})} for p in sorted(pk) if p not in CACHE and p not in r.values()]
for d in ([depot + '/medias'] if depot else []) + [T + '/medias']:
    if not os.path.isdir(d): continue
    ic = H + '/.local/share/waydroid/data/icons/com.android.vending.png'
    if os.path.exists(ic) and not os.path.exists(d + '/playstore.png'): shutil.copyfile(ic, d + '/playstore.png')
    if os.path.exists(d + '/playstore.png') and not os.path.exists(d + '/playstore-logo.png'): shutil.copyfile(d + '/playstore.png', d + '/playstore-logo.png')      # sans ps5-tuiles.py : l'icône sert de logo
    for x in r['_autres']:
        ic = H + '/.local/share/waydroid/data/icons/' + x['and'] + '.png'
        if os.path.exists(ic) and not os.path.exists(d + '/' + x['icon']): shutil.copyfile(ic, d + '/' + x['icon'])
    with open(d + '/android.json.tmp', 'w') as f: json.dump(r, f)
    os.replace(d + '/android.json.tmp', d + '/android.json')
print('applis :', r)
