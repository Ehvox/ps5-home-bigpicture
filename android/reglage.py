#!/usr/bin/env python3
# Réglages Android sans sudo, par le service prévu pour ça dans waydroid. Session Android démarrée.
#   reglage.py lire secure|system|global CLE     reglage.py ecrire secure|system|global CLE VALEUR     reglage.py prop CLE [VALEUR]
import sys, types
sys.path.insert(0, '/usr/lib/waydroid')
import tools.config
from tools.interfaces import IPlatform
a = types.SimpleNamespace(work='/var/lib/waydroid', config='/var/lib/waydroid/waydroid.cfg', cache={}, log='/dev/null')
import subprocess
if 'RUNNING' not in subprocess.run(['waydroid', 'status'], capture_output=True, text=True).stdout.split('\n')[0]: sys.exit('Android arrêté')
p = IPlatform.get_service(a)
if not p: sys.exit('Android ne répond pas')
NS = {'secure': 0, 'system': 1, 'global': 2}
v = sys.argv[1:]
if v[0] == 'lire': print(p.settingsGetString(NS[v[1]], v[2]))
elif v[0] == 'ecrire': p.settingsPutString(NS[v[1]], v[2], v[3]); print(v[2], '=', p.settingsGetString(NS[v[1]], v[2]))
elif v[0] == 'prop':
    if len(v) > 2: p.setprop(v[1], v[2])
    print(v[1], '=', p.getprop(v[1], ''))
elif v[0] == 'applis': print('\n'.join(x['packageName'] + '\t' + x['name'] for x in p.getAppsInfo()))
elif v[0] == 'ouvrir':   # ouvrir PAQUET [ADRESSE] ; image complète d'Android + une appli : « waydroid app launch » seul laisse un écran noir sur la version TV
    p.setprop('waydroid.active_apps', 'Waydroid')
    r = p.launchIntent('android.intent.action.VIEW', v[2]) if len(v) > 2 else ''
    print('adresse ouverte par :', r or '-')
    if r != v[1]: p.launchApp(v[1])
