#!/usr/bin/env python3
# Site de Médias (Chrome) : sa fenêtre reste invisible tant que rien n'y est dessiné, l'écran de lancement PS5 reste donc visible derrière.
#   fenetre.py COMMANDE...            (les applis Android passent par android.py)
import ctypes as C, os, signal, subprocess, sys, time
from xfen import Ecran, dessinee
C.CDLL(None).prctl(1, signal.SIGTERM)
T0 = time.monotonic(); cmd = sys.argv[1:]; app = int(os.environ.get('SteamGameId') or 0) >> 32
try: e = Ecran()
except OSError: os.execvp(cmd[0], cmd)
enfant = subprocess.Popen(cmd); stop = lambda *_: enfant.poll() is None and enfant.terminate()
signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
fen = vu = pret = 0; montree = False
while enfant.poll() is None:
    for t, w, larg, _ in e.evenements():
        if t == 16 and not montree and larg >= 300: e.voile(w, True, app); fen = w; vu = vu or time.monotonic()
    if fen and not montree:
        t = time.monotonic(); pret = (pret or t) if t - vu > .2 and dessinee(e.image(fen)) else 0
        if (pret and t - pret > .15) or t - vu > 9:
            montree = True; e.voile(fen, False, app); print(f'montrée à {t - T0:.2f} s', flush=True)
    time.sleep(.2 if montree else .04)
