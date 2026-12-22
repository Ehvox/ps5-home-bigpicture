#!/usr/bin/env python3
# Rond de la manette = « Retour » de télécommande. Steam ne sait pas envoyer cette touche et Échap n'est pas un retour pour toutes les applis :
# le modèle de manette envoie F8, attrapé ici et remplacé par XF86Back. Lancé et arrêté par lancer.sh.
import ctypes as C, ctypes.util, signal, time
C.CDLL(None).prctl(1, signal.SIGTERM)      # s'arrête avec lancer.sh, même tué
X, T = C.CDLL('libX11.so.6'), C.CDLL('libXtst.so.6')
X.XOpenDisplay.restype = X.XDefaultRootWindow.restype = X.XStringToKeysym.restype = C.c_ulong
X.XOpenDisplay.argtypes = [C.c_char_p]
P = C.c_void_p
for f in (X.XDefaultRootWindow, X.XFlush): f.argtypes = [P]
X.XKeysymToKeycode.argtypes = [P, C.c_ulong]; X.XUngrabKeyboard.argtypes = [P, C.c_ulong]; X.XNextEvent.argtypes = [P, P]
X.XSync.argtypes = [P, C.c_int]
X.XGrabKey.argtypes = [P, C.c_int, C.c_uint, C.c_ulong, C.c_int, C.c_int, C.c_int]; T.XTestFakeKeyEvent.argtypes = [P, C.c_uint, C.c_int, C.c_ulong]
d = X.XOpenDisplay(None); k = lambda n: X.XKeysymToKeycode(d, X.XStringToKeysym(n)) & 255
f8, back = k(b'F8'), k(b'XF86Back')
X.XGrabKey(d, f8, 1 << 15, X.XDefaultRootWindow(d), 0, 1, 1)      # AnyModifier
e = (C.c_long * 24)(); last = 0
while True:
    X.XNextEvent(d, C.byref(e))
    if e[0] & 0xffffffff != 2 or time.monotonic() - last < .15: continue      # 2 = KeyPress ; ignore la répétition
    last = time.monotonic(); X.XUngrabKeyboard(d, 0); X.XSync(d, 0)
    T.XTestFakeKeyEvent(d, back, 1, 0); X.XFlush(d); time.sleep(.04); T.XTestFakeKeyEvent(d, back, 0, 0); X.XFlush(d)
