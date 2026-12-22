#!/usr/bin/env python3
"""Noms, icônes et total des trophées d'un jeu PS5, pour la page « Succès » (PS5 Nav).
Usage : python3 -I ps5-trophees.py TITLE_ID CHEMIN_DU_JEU KYTY_EMULATOR PLUGIN_KYTY
  CHEMIN_DU_JEU : dossier du jeu ou archive .zar ; PLUGIN_KYTY : decky-plugin/main.py des sources de KytyPS5-Native
Lit UN SEUL fichier du jeu : sce_sys/trophy2/trophy00.ucp (kyty_emulator --zar-cat si .zar), en mémoire, sans rien modifier.
Sortie : succes/<TITLE_ID>/. Noms et images appartiennent à l'éditeur du jeu : usage local, à ne pas publier.
L'analyse du paquet est celle du plugin Kyty (decky-plugin/main.py), reprise telle quelle."""
import ast, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
if len(sys.argv) != 5: sys.exit(__doc__)
SRC = sys.argv[4]
WANT = {"_be", "_ucp_files", "_trophy_id", "_trophy_unsigned", "_ucp_parse", "TROPHY_PACKAGE_MAX", "TROPHY_GRADES"}
tree = ast.parse(open(SRC).read())
tree.body = [n for n in tree.body if getattr(n, "name", None) in WANT or
             (isinstance(n, ast.Assign) and getattr(n.targets[0], "id", None) in WANT)]
ns = {"json": json}; exec(compile(tree, SRC, "exec"), ns)

def main():
    tid, game, emu = sys.argv[1:4]
    if not tid.isalnum(): sys.exit("identifiant invalide")
    ucp = "sce_sys/trophy2/trophy00.ucp"
    if game.endswith(".zar"):
        p = subprocess.run([emu, "--zar-cat", game, ucp], capture_output=True, timeout=110)
        if p.returncode or not p.stdout: sys.exit(f"lecture impossible (code {p.returncode}) : {p.stderr[-400:]!r}")
        data = p.stdout
    else:
        data = open(os.path.join(game, ucp), "rb").read()
    read = lambda o, n: data[o:o + n]
    files = ns["_ucp_files"](read, len(data))
    if files is None: sys.exit(f"paquet de trophées non reconnu ({len(data)} octets, début {data[:16]!r})")
    info = ns["_ucp_parse"](read, files, "fr-FR")
    if info is None: sys.exit(f"liste illisible : {sorted(files)[:20]}")
    out = os.path.join(HERE, "succes", tid); os.makedirs(out, exist_ok=True)
    for t in info["trophies"]:
        if not t["icon"]: continue
        png = read(*files[f"trop{t['id']:04}.png"])
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "png_pipe", "-i", "-", "-vf", "scale=128:-1", os.path.join(out, f"{t['id']}.png")], input=png, check=True)
    json.dump(info, open(os.path.join(out, "liste.json"), "w"), ensure_ascii=False)
    n = {}
    for t in info["trophies"]: n[t["grade"]] = n.get(t["grade"], 0) + 1
    print(info["title"], len(info["trophies"]), "trophées", n, "| cachés", sum(t["hidden"] for t in info["trophies"]), "| icônes", sum(t["icon"] for t in info["trophies"]), "| groupes", len(info["groups"]))
main()
