#!/usr/bin/env python3
# Onglet « Médias » : écrit medias/index.json (lu par PS5 Nav) et télécharge l'icône officielle de chaque service depuis la
# recherche publique de l'App Store (pas de compte, pas de clé). Ajouter un service = une ligne dans SERVICES, puis relancer
# ce script et ps5-theme-build.py (tuiles plates et logos, facultatifs : ps5-tuiles.py). Les icônes appartiennent à leurs éditeurs :
# dossier medias/ non publié.
import json
import os
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TV = "Mozilla/5.0 (PS4; Leanback Shell) Cobalt/26.lts.0-qa; compatible"      # interface télé de YouTube, faite pour la manette
SERVICES = [   # id, nom, adresse, couleur, phrase, nom exact dans l'App Store, commandes (tv = télé, web = site), navigateur annoncé, code JustWatch, dans la rangée d'office
    ("youtube", "YouTube", "https://www.youtube.com/tv", "#ff0033", "Vidéos, chaînes et directs", "YouTube", "tv", TV, "", 1),
    ("prime", "Prime Video", "https://www.primevideo.com/", "#1a98ff", "Films et séries Amazon", "Amazon Prime Video", "web", "", "prv", 1),
    ("canal", "CANAL+", "https://www.canalplus.com/", "#e8e8e8", "Chaînes, films, séries et sport", "CANAL+", "web", "", "cpd", 1),
    ("molotov", "Molotov", "https://app.molotov.tv/", "#ffc800", "La télé en direct et en replay", "Molotov", "web", "", "mlt", 1),
    ("twitch", "Twitch", "https://www.twitch.tv/", "#9146ff", "Directs de jeux", "Twitch", "web", "", "", 0),
    ("spotify", "Spotify", "https://open.spotify.com/", "#1ed760", "Musique et podcasts", "Spotify", "web", "", "", 0),
    ("francetv", "france.tv", "https://www.france.tv/", "#4f6bff", "Direct et replay", "france.tv", "web", "", "", 0),
    # prêts à l'emploi : retirer le « # » pour les afficher
    # ("netflix", "Netflix", "https://www.netflix.com/browse", "#e50914", "Films et séries", "Netflix", "web", "", "nfx", 0),
    # ("hbo", "HBO Max", "https://play.hbomax.com/", "#7b2cff", "Films et séries HBO", "HBO Max", "web", "", "mxx", 0),
    # ("crunchyroll", "Crunchyroll", "https://www.crunchyroll.com/fr/", "#ff6400", "Animes", "Crunchyroll", "web", "", "cru", 0),
    # ("arte", "ARTE", "https://www.arte.tv/fr/", "#fa481c", "Films, séries, documentaires", "ARTE", "web", "", "art", 0),
    # ("tf1", "TF1+", "https://www.tf1.fr/", "#2b4bff", "Direct, séries et films", "TF1+", "web", "", "tf1", 0),
    # ("m6", "M6+", "https://www.m6.fr/", "#ff5b2e", "Direct, séries et films", "M6+", "web", "", "sxp", 0),
]

out = os.path.join(HERE, "medias")
os.makedirs(out, exist_ok=True)
lst = []
for i, name, url, color, sub, store, pad, ua, pkg, row in SERVICES:
    png = os.path.join(out, i + ".png")
    if not os.path.exists(png):
        q = urllib.parse.urlencode({"term": store, "entity": "software", "limit": 5, "country": "FR"})
        with urllib.request.urlopen("https://itunes.apple.com/search?" + q, timeout=15) as r:
            res = json.load(r)["results"]
        hit = next((x for x in res if x["trackName"].lower().startswith(store.lower())), None)
        if hit:
            u = hit["artworkUrl512"].rsplit("/", 1)[0] + "/512x512bb.png"
            with urllib.request.urlopen(u, timeout=15) as r, open(png, "wb") as f:
                f.write(r.read())
        print(name, "->", hit["trackName"] if hit else "ICÔNE INTROUVABLE")
    lst.append({"id": i, "name": name, "url": url, "color": color, "sub": sub, "pad": pad, "ua": ua, "pkg": pkg, "row": row,
                "icon": i + ".png" if os.path.exists(png) else "",
                "logo": i + "-logo.png" if os.path.exists(png[:-4] + "-logo.png") else ""})
with open(os.path.join(out, "index.json"), "w", encoding="utf-8") as f:
    json.dump(lst, f, ensure_ascii=False, indent=1)
print(len(lst), "services écrits dans", out)

# profils Chrome (un par service) : pas de bulle de traduction, pages en français. Chrome doit être fermé.
for i, *_ in SERVICES:
    d = os.path.expanduser(f"~/.var/app/com.google.Chrome/ps5-medias/{i}/Default")
    f = os.path.join(d, "Preferences")
    os.makedirs(d, exist_ok=True)
    try:
        with open(f, encoding="utf-8") as h:
            pref = json.load(h)
    except (OSError, ValueError):
        pref = {}
    pref.setdefault("translate", {})["enabled"] = False
    pref.setdefault("settings", {}).setdefault("a11y", {})["focus_highlight"] = True      # entoure l'élément sélectionné aux flèches
    pref.setdefault("intl", {}).update(accept_languages="fr-FR,fr", selected_languages="fr-FR,fr")
    with open(f, "w", encoding="utf-8") as h:
        json.dump(pref, h)
