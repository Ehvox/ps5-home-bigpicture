#!/usr/bin/env python3
"""Génère src/particles.css : particules lumineuses qui dérivent lentement sur le fond de l'accueil
(façon menus PS4 / PS3), par-dessus l'illustration du jeu et sous les tuiles.

3 couches (loin / milieu / près) : chaque couche est un motif carré répété de points flous
(radial-gradient), qui monte d'exactement une hauteur de motif en boucle (raccord invisible),
avec un léger balancement horizontal. Seule la propriété transform est animée : le GPU déplace
une texture déjà dessinée, sans redessiner à chaque image.

Usage : python3 -I ps5-particles.py [graine]   puis ps5-theme-build.py
"""
import os, random, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "src", "particles.css")
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 5
FPS_MAIN, FPS_ECO = 60, 6   # images/s. Mesuré 18/12 (CPU de Steam, % d'un cœur) : figé 3, 6 im/s 36, 10 im/s 50, 24 im/s 56, sans limite 170
rnd = random.Random(seed)

# (pseudo-élément hôte, motif px, nb de points, rayon min/max px, opacité min/max du cœur, durée s, balancement px, scintillement s)
LAYERS = [
    (".{{#UEe4OXX8XVo-}}::before", 380, 14, 0.7, 1.5, .35, .6, 95, 18, 0),    # loin : petits, lents
    (".{{#PNqI-7IfIqw-}}::after",  560, 9,  1.4, 3.0, .25, .45, 62, 34, 7),    # milieu
    (".{{#Ii-H-52Dzjw-}}::after",  820, 5,  7,   14,  .06, .11, 40, 60, 11),   # près : grosses taches floues (bokeh)
]
TINTS = ["255,255,255", "214,232,255", "190,215,255", "255,244,226"]


def anim_for(i, dur, tw, fps):
    # fps >= 60 : animation libre (fluide, cadence de l'écran) ; sinon steps() = une mise à jour toutes les 1/fps s
    tm = "linear" if fps >= 60 else f"steps({max(1, round(dur / 4 * fps))}, end)"
    a = f"ps5part{i} {dur}s {tm} infinite"
    if tw:
        a += f", ps5twinkle{i} {tw}s " + ("ease-in-out" if fps >= 60 else f"steps({max(1, round(tw * fps))}, end)") + " infinite alternate"
    return a


def dots(size, n, rmin, rmax, amin, amax):
    out = []
    for _ in range(n):
        x, y = rnd.uniform(0, size), rnd.uniform(0, size)
        r = rnd.uniform(rmin, rmax)
        a = rnd.uniform(amin, amax)
        c = rnd.choice(TINTS)
        # cœur net puis halo : 0 -> 35 % du rayon plein, puis décroissance jusqu'au rayon
        out.append(f"radial-gradient(circle {r:.1f}px at {x:.0f}px {y:.0f}px, "
                   f"rgba({c},{a:.2f}) 0, rgba({c},{a*0.55:.2f}) {r*0.35:.1f}px, rgba({c},0) {r:.1f}px)")
    return out


css = ["/* GÉNÉRÉ par ps5-particles.py : ne pas modifier à la main (graine %d). */" % seed,
       "/* Option CSS Loader « Particules » ; arrêtées quand un jeu tourne ou après 5 min sans manette (classes ps5-ingame / ps5-idle posées par le plugin PS5 Nav). */", ""]
for i, (host, size, n, rmin, rmax, amin, amax, dur, sway, tw) in enumerate(LAYERS):
    sel = f".{{{{BasicHome}}}} .{{{{#DaA-L7ruhkI-}}}} {host}"
    anim = anim_for(i, dur, tw, FPS_MAIN)
    css.append(f"""{sel} {{
  content: "";
  position: absolute;
  left: -{sway}px;
  top: 0;
  width: calc(100% + {2 * sway}px);
  height: calc(100% + {size}px);
  z-index: 1;
  pointer-events: none;
  background-image:
    {(","+chr(10)+"    ").join(dots(size, n, rmin, rmax, amin, amax))};
  background-size: {size}px {size}px;
  background-repeat: repeat;
  will-change: transform;
  animation: {anim};
}}
@keyframes ps5part{i} {{
  0%   {{ transform: translate3d(0, 0, 0); }}
  25%  {{ transform: translate3d({sway}px, -{size/4:.0f}px, 0); }}
  50%  {{ transform: translate3d(0, -{size/2:.0f}px, 0); }}
  75%  {{ transform: translate3d(-{sway}px, -{3*size/4:.0f}px, 0); }}
  100% {{ transform: translate3d(0, -{size}px, 0); }}
}}""")
    if tw:
        css.append(f"@keyframes ps5twinkle{i} {{ from {{ opacity: 1; }} to {{ opacity: .35; }} }}")
    css.append("")
css.append("""/* jeu en cours : animation arrêtée (aucun calcul pendant la partie) */
html.ps5-ingame .{{BasicHome}} .{{#DaA-L7ruhkI-}} .{{#UEe4OXX8XVo-}}::before,
html.ps5-ingame .{{BasicHome}} .{{#DaA-L7ruhkI-}} .{{#PNqI-7IfIqw-}}::after,
html.ps5-ingame .{{BasicHome}} .{{#DaA-L7ruhkI-}} .{{#Ii-H-52Dzjw-}}::after { animation-play-state: paused !important; display: none !important; }
""")
css[-1] = css[-1].replace("html.ps5-ingame", "html:is(.ps5-ingame, .ps5-idle)")
open(OUT, "w").write("\n".join(css))
fl = ["/* GÉNÉRÉ par ps5-particles.py : option « Particules : Éco » (%d im/s, moins de CPU, mouvement saccadé). */" % FPS_ECO]
for i, (host, size, n, rmin, rmax, amin, amax, dur, sway, tw) in enumerate(LAYERS):
    fl.append(f".{{{{BasicHome}}}} .{{{{#DaA-L7ruhkI-}}}} {host} {{ animation: {anim_for(i, dur, tw, FPS_ECO)}; }}")
open(os.path.join(HERE, "src", "particles-eco.css"), "w").write("\n".join(fl) + "\n")
print("écrit :", OUT)
