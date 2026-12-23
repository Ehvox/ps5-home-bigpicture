# Tuile de Médias → service bc250-android. Reste en vie tant que l'appli est ouverte : c'est ce que Steam surveille.
#   client.py PAQUET [ADRESSE]      client.py --etat | --arret      client.py --avec COMMANDE…  (Android éveillé le temps d'une commande, ex. reglage.py)
import json, os, socket, sys, time
S = os.environ.get('XDG_RUNTIME_DIR', '/run/user/1000') + '/bc250-android.sock'; v = sys.argv[1:]
def prise():
    for i in range(200):
        s = socket.socket(socket.AF_UNIX)
        try: s.connect(S); return s
        except OSError:
            if i == 0: os.system('env -u LD_PRELOAD -u LD_LIBRARY_PATH systemctl --user start --no-block bc250-android.service')
            time.sleep(.05)
    sys.exit('service bc250-android absent')
s = prise()
q = {'cmd': 'etat'} if v[0] == '--etat' else {'cmd': 'arret'} if v[0] == '--arret' else {'cmd': 'tenir'} if v[0] == '--avec' else {'paquet': v[0], 'url': v[1] if len(v) > 1 else '', 'app': int(os.environ.get('SteamGameId') or 0) >> 32}
s.sendall((json.dumps(q) + '\n').encode()); r = s.recv(4096)
if v[0] == '--avec': os.set_inheritable(s.fileno(), True); sys.exit(os.spawnvp(os.P_WAIT, v[1], v[1:]))
sys.stdout.write(r.decode())
