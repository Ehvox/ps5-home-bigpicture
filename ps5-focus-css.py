#!/usr/bin/env python3
"""Génère src/focus-fast.css du thème « PS5 Home » : équivalents SANS :has() des règles de src/focus-has.css,
fondés sur les attributs que pose le plugin PS5 Nav (data-ps5-app, data-ps5-idx, data-ps5-uninst, data-ps5-hide).
Pourquoi : la seule présence de sélecteurs :has() dans la page ralentit chaque recalcul de style de Big Picture
(mesuré le 18/12/2026 : ~+100 ms entre l'appui et le changement de jeu). Usage : python3 -I ps5-focus-css.py
puis ps5-theme-build.py. Les blocs de style (badge STEAM LINK, logo GTA VI) sont repris de focus-has.css."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
has = open(os.path.join(HERE, 'src', 'focus-has.css')).read()

def body(marker, nth=0):
    i = -1
    for _ in range(nth + 1):
        i = has.index(marker, i + 1)
    a = has.index(' {\n', i) + 1
    return has[a:has.index('\n}', a) + 2]

badge = body('.{{LibraryItemBox}}:has(img')
badge_sel = body('.{{LibraryItemBox}}:has(img', 1)
gta_logo = body('.{{TopCapsule}}:has(img[src*="customimages/3721296903"]) .{{SVGTitle@TopCapsule}},')
G = '.{{BasicHome}} .{{BasicGameCarousel}} > .ReactVirtualized__Grid__innerScrollContainer'
L = ['/* Variante RAPIDE (défaut) : le plugin PS5 Nav pose des attributs, plus aucun :has() (mesuré le 18/12/2026 :',
     '   recalcul de style ~40 ms -> ~2 ms par déplacement). Attributs posés par le plugin :',
     '     html[data-ps5-app]      identifiant (appid ou image perso) du jeu sélectionné dans le carrousel',
     '     html[data-ps5-uninst]   le jeu sélectionné n\'est pas installé',
     '     carrousel[data-ps5-idx] rang (1, 2, …) de la tuile sélectionnée, et sa variable --ps5-shift (décalage en tuiles)',
     '     tuile[data-ps5-past]    tuile passée au-delà de la précédente (masquée) ; tuile[data-ps5-tile] / TopCapsule[data-ps5-cap]',
     '     [data-ps5-hide]         parent du bloc des offres spéciales (onglet Nouveautés)',
     '   GÉNÉRÉ par ps5-focus-css.py depuis focus-has.css : ne pas modifier à la main. */', '',
     '/* la tuile sélectionnée reste en 2e position (la précédente visible à gauche, comme sur PS5) ; tuiles passées masquées */']
# variable NON héritée : héritée, chaque changement ferait recalculer les ~600 éléments de la rangée (mesuré 16-25 ms)
L.append("@property --ps5-shift { syntax: '<number>'; inherits: false; initial-value: 0; }")
# une règle chacune (et non une par rang) : des règles finissant par « div:nth-child(…) » sont testées sur chaque <div>
L.append(f'{G}[data-ps5-idx] {{ transform: translateX(calc(-1 * var(--ps5-shift, 0) * (var(--ps5-tile) + var(--ps5-gap)))); }}')
L.append(f'{G} > div[data-ps5-past] {{ opacity: 0; }}')
L += ['', '/* GTA VI : badge « STEAM LINK » sur la version streaming */',
      f'{G} > div[data-ps5-tile~="3630216619"] .{{{{LibraryItemBox}}}}::after ' + badge,
      f'{G} > div[data-ps5-tile~="3630216619"]:is(.gpfocuswithin, :focus-within) .{{{{LibraryItemBox}}}}::after ' + badge_sel, '',
      '/* GTA VI via Steam Link : même illustration nette que le jeu principal */',
      'html[data-ps5-app="3630216619"] .{{BasicHome}} .{{#UEe4OXX8XVo-}} img {\n  content: url("https://steamloopback.host/customimages/3721296903_hero.png");\n}', '',
      '/* jeu non installé : « Installer » au lieu de « Jouer » */',
      'html[data-ps5-uninst] .{{BasicHome}} .{{BasicGameCarousel}}::before { content: "Installer"; }', '',
      '/* onglet Nouveautés : bloc des offres spéciales */',
      '.{{BasicHome}} .{{#DaA-L7ruhkI-}} [data-ps5-hide] { display: none !important; }', '',
      '/* page du jeu : logo GTA VI à la place du titre texte */',
      '.{{TopCapsule}}:is([data-ps5-cap~="3721296903"], [data-ps5-cap~="3630216619"]) .{{SVGTitle@TopCapsule}} ' + gta_logo,
      '.{{TopCapsule}}:is([data-ps5-cap~="3721296903"], [data-ps5-cap~="3630216619"]) .{{SVGTitle@TopCapsule}} * { visibility: hidden !important; }']
out = os.path.join(HERE, 'src', 'focus-fast.css')
open(out, 'w').write('\n'.join(L) + '\n')
print(out, len(L), 'lignes')
