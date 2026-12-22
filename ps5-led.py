#!/usr/bin/env python3
# Barre lumineuse de la manette (DualSense / DualShock 4), pour le plugin PS5 Nav. Service utilisateur, sans root :
# SteamOS laisse l'utilisateur écrire dans /sys/class/leds/*:rgb:indicator. Écoute sur 127.0.0.1 seulement et ne fait
# qu'une chose : POST /led avec dans le corps « rrggbb », ou « rrggbb,rrggbb,... » (6 au plus) pour passer de l'une à l'autre en fondu,
# suivi de « ;secondes » pour se poser ensuite sur la première couleur et ne plus rien écrire (en jeu : la barre est laissée au jeu).
# La couleur est remise quand la manette se reconnecte.
import glob
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 8251
ORIGIN = "https://steamloopback.host"      # l'interface de Steam ; toute autre page est refusée
color, until, shown, seen, lock = None, None, None, {}, threading.Lock()
HOLD, SLIDE, STEP = 1.2, 3.0, 1 / 15          # une couleur tenue, passage à la suivante, pas d'écriture (s)
wake = threading.Event()


def nodes():
    out = {}
    for d in glob.glob("/sys/class/leds/*:rgb:indicator"):
        try:
            with open(d + "/multi_index") as f:
                order = f.read().split()
            if sorted(order) == ["blue", "green", "red"]:
                out[d] = (os.stat(d).st_ino, order)
        except OSError:
            pass
    return out


def write(d, order, c):
    v = {"red": int(c[0:2], 16), "green": int(c[2:4], 16), "blue": int(c[4:6], 16)}
    with open(d + "/multi_intensity", "w") as f:
        f.write(" ".join(str(v[k]) for k in order))


def rgb(c):
    return [int(c[i:i + 2], 16) for i in (0, 2, 4)]


def slide(a, b, sec):                      # fondu doux de a vers b ; False si une autre demande est arrivée
    global shown
    n = max(1, round(sec / STEP))
    for i in range(1, n + 1):
        k = i / n
        k = k * k * (3 - 2 * k)
        c = "".join(f"{round(x + (y - x) * k):02x}" for x, y in zip(rgb(a), rgb(b)))
        if c != shown:
            shown = c
            apply()
        if wake.wait(STEP):
            return False
    return True


def fade():
    while True:
        wake.wait()
        wake.clear()
        pal, end = color, until
        i = 0
        ok = slide(shown or pal[0], pal[0], .35)
        while ok and len(pal) > 1:
            if wake.wait(HOLD):
                break
            if end and time.monotonic() > end:
                slide(shown, pal[0], .8)
                break
            i = (i + 1) % len(pal)
            ok = slide(shown, pal[i], SLIDE)


def apply(only_new=False):
    global seen
    with lock:
        now = nodes()
        n = 0
        for d, (ino, order) in now.items():
            if shown and not (only_new and seen.get(d) == ino):
                try:
                    write(d, order, shown)
                    n += 1
                except OSError as e:
                    print("led", d, e, flush=True)
        seen = {d: v[0] for d, v in now.items()}
        return n


class H(BaseHTTPRequestHandler):
    def reply(self, code, body=b""):
        self.send_response(code)
        self.send_header("Access-Control-Allow-Origin", ORIGIN)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        global color, until
        if self.path != "/led" or self.headers.get("Origin") != ORIGIN:
            return self.reply(403)
        n = min(int(self.headers.get("Content-Length") or 0), 64)
        c = self.rfile.read(n).decode("ascii", "replace").strip().lower()
        m = re.fullmatch(r"([0-9a-f]{6}(?:,[0-9a-f]{6}){0,5})(?:;(\d{1,3}))?", c)
        if not m:
            return self.reply(400)
        color, until = m[1].split(","), time.monotonic() + int(m[2]) if m[2] else None
        wake.set()
        self.reply(200, str(len(nodes())).encode())

    def log_message(self, *a):
        pass


def watch():                               # manette rebranchée : nouvelle entrée dans /sys, couleur à remettre
    while True:
        time.sleep(4)
        apply(only_new=True)


if __name__ == "__main__":
    threading.Thread(target=fade, daemon=True).start()
    threading.Thread(target=watch, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
