#!/usr/bin/env python3
"""Génère les particules dorées (src/particles.css, src/particles-eco.css) et le fond « ambiance » (src/ambient.css).
Empilement, du fond vers l'avant, sous toutes les pages (z-index négatifs dans .BasicUI) :
  .ps5-amb (-3) : lumière + dégradé sombre ; illustration du jeu (-2) ; .ps5-dust (-1) : particules, COMMUNES à l'accueil et aux jeux.
Les particules restent affichées en permanence : les réafficher coûtait ~0,4 s de gel (mesuré le 22/12). Seules les opacités changent.
Calques créés par PS5 Nav, qui pose html[data-ps5-amb] et html[data-ps5-dust]. Tout est dessiné en CSS (aucune image de Sony).
Usage : python3 -I ps5-ambient.py [graine]   puis ps5-theme-build.py"""
import os, random, re, sys
rnd = random.Random(int(sys.argv[1]) if len(sys.argv) > 1 else 11)
SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "src")
TINTS = ["255,226,178", "245,190,120", "228,150,92", "255,240,214", "206,140,104"]
# (motif px, nb, rayon min/max, opacité min/max, durée s, balancement px, scintillement s, px par changement de jeu)
# motif et px par changement : mêmes valeurs que SWEEP dans ps5nav.js
LAYERS = [(800, 64, .8, 1.8, .35, .95, 88, 22, 6, 30), (900, 30, 2.0, 4.0, .40, 1, 60, 34, 9, 70), (1000, 6, 5.5, 10, .12, .28, 36, 44, 13, 140)]
def pos(size):
    # la moitié des points en grappe diagonale (comme une nappe de poussière), le reste au hasard
    if rnd.random() < .5:
        t = rnd.gauss(.5, .2); x, y = size * t, size * (.75 - .5 * t) + rnd.gauss(0, size * .09)
    else: x, y = rnd.uniform(0, size), rnd.uniform(0, size)
    return min(max(x, 12), size - 12), min(max(y, 12), size - 12)
def dots(size, n, r0, r1, a0, a1):
    for _ in range(n):
        (x, y), r, a, c = pos(size), rnd.uniform(r0, r1), rnd.uniform(a0, a1), rnd.choice(TINTS)
        yield f"radial-gradient(circle {r:.1f}px at {x:.0f}px {y:.0f}px, rgba({c},{a:.2f}) 0, rgba({c},{a*.85:.2f}) {r*.62:.1f}px, rgba({c},0) {r:.1f}px)"

# lumière : couleurs d'origine, et leur version teintée (vivacité de chaque couleur, multipliée par --s)
FOND = """
    radial-gradient(60% 34% at 24% 92%, rgba(78,86,100,.50) 0%, rgba(60,66,80,.22) 50%, rgba(0,0,0,0) 100%),
    linear-gradient(100deg, #1a181c 0%, #1b191e 42%, #100f18 72%, #0b0a13 100%)"""
FAISCEAU = """
    radial-gradient(22% 30% at 15% -4%, rgba(214,176,168,.60) 0%, rgba(160,126,122,.25) 50%, rgba(0,0,0,0) 100%),
    conic-gradient(from 0deg at 15% -22%, rgba(0,0,0,0) 116deg, rgba(132,106,104,.42) 142deg, rgba(150,120,117,.46) 164deg, rgba(120,98,98,.22) 180deg, rgba(0,0,0,0) 193deg)"""
VIF = {"78,86,100": .04, "60,66,80": .035, "214,176,168": .105, "160,126,122": .09, "132,106,104": .075, "150,120,117": .085, "120,98,98": .065, "#1a181c": .018, "#1b191e": .02, "#100f18": .02, "#0b0a13": .02}
def teinte(t):
    def f(m):
        c, a = (m[1], m[2]) if m[1] else (m[3], "")
        return m[0] if c == "0,0,0" else f"oklch(from {c if c[0] == '#' else 'rgb(' + c.replace(',', ' ') + ')'} l calc({VIF[c]} * var(--s)) var(--h){' / ' + a if a else ''})"
    t = re.sub(r"gradient\(([^,]*),", r"gradient(\1 in srgb,", t)      # sans « in srgb », des couleurs oklch changeraient aussi la forme des dégradés
    return re.sub(r"rgba\((\d+,\d+,\d+),([\d.]+)\)|(#[0-9a-f]{6})", f, t)

bg = """/* GÉNÉRÉ par ps5-ambient.py : ne pas modifier à la main. */
.BasicUI.GamepadMode { isolation: isolate; }
.ps5-amb { position: fixed; inset: 0; z-index: -3; overflow: hidden; pointer-events: none; contain: strict; background: #100f18; }
/* un calque par teinte (PS5 Nav), pour passer de l'une à l'autre en fondu */
.ps5-amb > i { position: absolute; inset: 0; background: @FOND@; }
/* faisceau venant du haut à gauche */
.ps5-amb > i::before { content: ""; position: absolute; inset: 0; background: @FAISCEAU@; -webkit-mask-image: radial-gradient(95% 120% at 15% -5%, #000 0%, rgba(0,0,0,.55) 45%, rgba(0,0,0,0) 100%); }
/* autre couleur de particules : même clarté partout, seule la teinte change (--h : teinte, --s : 0 = gris … 1) */
.ps5-amb > i.t { background: @FOND_T@; }
.ps5-amb > i.t::before { background: @FAISCEAU_T@; }
html.ps5-ingame .ps5-amb { display: none !important; }

/* pages : leur fond devient transparent quand l'ambiance est affichée */
html[data-ps5-dust] .{{BasicHome}},
html[data-ps5-amb] .{{#g6lu19dQygE-}},
html[data-ps5-amb] .{{#kBw3oxuz7a0-}},
html[data-ps5-amb] .{{#qydqUDB15Ng-}},
html[data-ps5-amb] .{{#_19TfI4I6l-k-}},
html[data-ps5-amb] .{{#zzZHPq5ySQ8-}},
html[data-ps5-amb] .{{PagedSettingsDialog@ScaledChildren}} { background: transparent !important; }

/* accueil : l'illustration passe SOUS les particules ; elle s'efface quand aucun jeu n'est sélectionné, et revient, en fondu */
.{{BasicHome}} .{{#DaA-L7ruhkI-}} .{{#Ii-H-52Dzjw-}} { z-index: -2 !important; will-change: opacity; transition: opacity .55s cubic-bezier(.4,0,.2,1); }
html:is([data-ps5-amb], [data-ps5-home]) .{{BasicHome}} .{{#DaA-L7ruhkI-}} .{{#Ii-H-52Dzjw-}} { opacity: 0 !important; }
/* logo, accroche et boutons du jeu : fondu aussi */
.{{BasicHome}}::before { transition: opacity .28s; }
.{{BasicHome}} .{{BasicGameCarousel}}::before, .{{BasicHome}} .{{BasicGameCarousel}}::after { transition: opacity .28s; }
html:is([data-ps5-amb], [data-ps5-home]) .{{BasicHome}}::before,
html:is([data-ps5-amb], [data-ps5-home]) .{{BasicHome}}::after,
html:is([data-ps5-amb], [data-ps5-home]) .{{BasicHome}} .{{BasicGameCarousel}}::before,
html:is([data-ps5-amb], [data-ps5-home]) .{{BasicHome}} .{{BasicGameCarousel}}::after { opacity: 0 !important; }

/* vidéo de démarrage : calque de PS5 Nav, fondu vers l'accueil */
.ps5-bootfade { position: fixed; inset: 0; width: 100vw; height: 100vh; z-index: 2147483000; pointer-events: none; background: #000; }
"""
for k, v in {"@FOND@": FOND, "@FAISCEAU@": FAISCEAU, "@FOND_T@": teinte(FOND), "@FAISCEAU_T@": teinte(FAISCEAU)}.items(): bg = bg.replace(k, v)
open(os.path.join(SRC, "ambient.css"), "w").write(bg)
css = ["/* GÉNÉRÉ par ps5-ambient.py : particules dorées (option CSS Loader « Particules »). */", """.ps5-dust { position: fixed; inset: 0; z-index: -1; overflow: hidden; pointer-events: none; contain: strict; opacity: 0; transition: opacity .4s; }
html[data-ps5-dust] .ps5-dust { opacity: 1; }
.ps5-dust > i { position: absolute; top: 0; background-repeat: repeat; will-change: transform, translate, opacity; }"""]
eco = ["/* GÉNÉRÉ par ps5-ambient.py : option « Particules : Éco » (6 im/s). */"]
for i, (size, n, r0, r1, a0, a1, dur, sway, tw, px) in enumerate(LAYERS):
    m = size // 2 + px + sway
    css.append(f""".ps5-dust > i:nth-child({i+1}) {{
  left: -{m}px; width: calc(100% + {2*m}px); height: calc(100% + {size}px);
  background-size: {size}px {size}px;
  background-image: {(","+chr(10)+"    ").join(dots(size, n, r0, r1, a0, a1))};
  animation: ps5dust{i} {dur}s linear infinite, ps5dusttw{i} {tw}s ease-in-out infinite alternate;
}}
@keyframes ps5dust{i} {{
  0% {{ transform: translate3d(0,0,0); }} 25% {{ transform: translate3d({sway}px,-{size/4:.0f}px,0); }}
  50% {{ transform: translate3d(0,-{size/2:.0f}px,0); }} 75% {{ transform: translate3d(-{sway}px,-{3*size/4:.0f}px,0); }}
  100% {{ transform: translate3d(0,-{size}px,0); }}
}}
@keyframes ps5dusttw{i} {{ from {{ opacity: 1; }} to {{ opacity: .55; }} }}""")
    eco.append(f".ps5-dust > i:nth-child({i+1}) {{ animation-timing-function: steps({round(dur/4*6)}, end), steps({tw*6}, end); }}")
css.append("""html.ps5-idle .ps5-dust > i, html:not([data-ps5-dust]) .ps5-dust > i { animation-play-state: paused; }
html.ps5-ingame .ps5-dust { display: none !important; }
""")
open(os.path.join(SRC, "particles.css"), "w").write("\n".join(css))
open(os.path.join(SRC, "particles-eco.css"), "w").write("\n".join(eco) + "\n")
print("écrit : ambient.css, particles.css, particles-eco.css")
