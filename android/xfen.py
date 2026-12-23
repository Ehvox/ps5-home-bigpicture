# Fenêtres X11 (Xwayland de gamescope) : cacher, montrer, regarder si quelque chose y est dessiné. Utilisé par android.py et fenetre.py.
# Une fenêtre d'opacité nulle n'est jamais choisie par gamescope, mais il ne refait son choix qu'à l'écriture de STEAM_GAME.
import ctypes as C
P, U = C.c_void_p, C.c_ulong
class Img(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('w', 'h', 'xo', 'fmt')] + [('data', P)] + [(n, C.c_int) for n in ('bo', 'bu', 'bb', 'bp', 'depth', 'bpl', 'bpp')]
class Attr(C.Structure):
    _fields_ = [(n, C.c_int) for n in ('x', 'y', 'w', 'h', 'bw', 'depth')] + [('reste', C.c_long * 24)]
X, T = C.CDLL('libX11.so.6'), C.CDLL('libXtst.so.6')
for f in ('XOpenDisplay',): getattr(X, f).restype = P
for f in ('XDefaultRootWindow', 'XInternAtom', 'XStringToKeysym'): getattr(X, f).restype = U
for f, a in {'XOpenDisplay': [C.c_char_p], 'XDefaultRootWindow': [P], 'XInternAtom': [P, C.c_char_p, C.c_int], 'XSelectInput': [P, U, C.c_long], 'XPending': [P], 'XFlush': [P],
             'XNextEvent': [P, P], 'XSync': [P, C.c_int], 'XChangeProperty': [P, U, U, U, C.c_int, C.c_int, P, C.c_int], 'XDeleteProperty': [P, U, U],
             'XResizeWindow': [P, U, C.c_uint, C.c_uint], 'XGetWindowAttributes': [P, U, P], 'XFree': [P], 'XConnectionNumber': [P], 'XStringToKeysym': [C.c_char_p],
             'XKeysymToKeycode': [P, U], 'XGrabKey': [P, C.c_int, C.c_uint, U, C.c_int, C.c_int, C.c_int], 'XUngrabKey': [P, C.c_int, C.c_uint, U], 'XUngrabKeyboard': [P, U],
             'XGetImage': [P, U, C.c_int, C.c_int, C.c_uint, C.c_uint, U, C.c_int]}.items(): getattr(X, f).argtypes = a
X.XGetImage.restype = C.POINTER(Img)
ERR = C.CFUNCTYPE(C.c_int, P, P)(lambda d, e: 0); X.XSetErrorHandler(ERR)      # fenêtre déjà partie : sans importance
class Ecran:
    def __init__(self, nom=None):
        self.d = d = X.XOpenDisplay(nom.encode() if nom else None)
        if not d: raise OSError('pas de serveur X')
        self.racine = X.XDefaultRootWindow(d); self.opa = X.XInternAtom(d, b'_NET_WM_WINDOW_OPACITY', 0); self.jeu = X.XInternAtom(d, b'STEAM_GAME', 0)
        X.XSelectInput(d, self.racine, 1 << 19); X.XSync(d, 0)      # SubstructureNotify : prévenu dès la création d'une fenêtre
        self.ev = (C.c_long * 24)()
    def voile(self, w, on, app):
        d = self.d; X.XChangeProperty(d, w, self.opa, 6, 32, 0, (U * 1)(0 if on else 0xffffffff), 1)
        if app: X.XChangeProperty(d, w, self.jeu, 6, 32, 0, (U * 1)(app), 1)
        else: X.XDeleteProperty(d, w, self.jeu)
        X.XSync(d, 0)
    def taille(self, w, l, h): X.XResizeWindow(self.d, w, l, h); X.XSync(self.d, 0)
    def evenements(self):     # (type, fenêtre, largeur, touche)
        while X.XPending(self.d):
            e = self.ev; X.XNextEvent(self.d, C.byref(e)); i = C.cast(C.byref(e), C.POINTER(C.c_int))
            yield e[0] & 0xffffffff, e[5], i[14], i[21]
    def image(self, w):       # quelques lignes de la fenêtre, en couleurs réduites ; pas vers .37 : l'assistant Google y écrit « Connexion Internet établie »
        a = Attr(); r = []
        if not X.XGetWindowAttributes(self.d, w, C.byref(a)) or a.w < 200: return None
        for k in (.06, .2, .47, .5, .54, .66, .8):
            i = X.XGetImage(self.d, w, 0, int(a.h * k), a.w, 1, U(-1).value, 2)
            if not i: return None
            o = C.string_at(i[0].data, i[0].bpl); X.XFree(i[0].data); X.XFree(i)
            r += [(o[j] >> 4, o[j + 1] >> 4, o[j + 2] >> 4) for j in range(0, a.w * 4 - 4, 32)]
        return r
dessinee = lambda i: bool(i) and len(set(i)) >= 4      # autre chose qu'un aplat
