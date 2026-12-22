#!/usr/bin/env python3
# Liste des applis Android installées, pour l'onglet « Médias » : medias/android.json { service: paquet }.
# Android démarré : la liste vient de lui (lancer.sh relance ce script pendant qu'une appli est ouverte) et est gardée dans installees.json, relue sinon.
import json, os, re, shutil, subprocess
H = os.path.expanduser('~')
MOTIFS = {'youtube': r'youtube(?!.*music)', 'prime': r'amazonvideo', 'canal': r'canal', 'molotov': r'molotov', 'netflix': r'netflix',
          'hbo': r'hbo|^com\.wbd', 'crunchyroll': r'crunchyroll', 'twitch': r'twitch', 'spotify': r'spotify',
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
r = {i: p for i, m in MOTIFS.items() for p in sorted(pk) if re.search(m, p, re.I)}
r['playstore'] = 'com.android.vending'
r['_autres'] = [{'id': 'a_' + p.replace('.', '_'), 'name': pk[p], 'and': p, 'icon': 'and-' + p + '.png'} for p in sorted(pk) if p not in CACHE and p not in r.values()]
try: depot = open(G + '/depot').read().strip()      # dossier des sources du thème, écrit par install-androidtv.sh
except OSError: depot = ''
for d in ([depot + '/medias'] if depot else []) + [H + '/homebrew/themes/PS5 Home/medias']:
    if not os.path.isdir(d): continue
    ic = H + '/.local/share/waydroid/data/icons/com.android.vending.png'
    if os.path.exists(ic) and not os.path.exists(d + '/playstore.png'): shutil.copyfile(ic, d + '/playstore.png')
    for x in r['_autres']:
        ic = H + '/.local/share/waydroid/data/icons/' + x['and'] + '.png'
        if os.path.exists(ic) and not os.path.exists(d + '/' + x['icon']): shutil.copyfile(ic, d + '/' + x['icon'])
    with open(d + '/android.json.tmp', 'w') as f: json.dump(r, f)
    os.replace(d + '/android.json.tmp', d + '/android.json')
print('applis :', r)
