#!/usr/bin/env python3
"""Construit le thème CSS Loader « PS5 Home » (interface Big Picture façon PS5 : accueil + page d'un jeu).

Les sources (src/*.css) n'écrivent pas les noms de classes de Steam (ils changent à chaque mise à jour du
client) mais des jetons résolus au moment de la construction à partir des classes ACTUELLES de Steam
(DFL.classMap, via le port CEF 8080 : Steam doit tourner en Mode Jeu avec Decky) :
  {{Prop}}         la classe « Prop » du seul module Steam qui l'a (erreur si plusieurs valeurs)
  {{Prop@Indice}}  la classe « Prop » du module qui a AUSSI la propriété « Indice » (pour lever l'ambiguïté)
  {{#hash}}        une classe brute d'un module que Steam ne publie pas : vérifiée dans les feuilles de style
                   chargées ; après une mise à jour de Steam, à remplacer à la main (le script les liste).
Chaque construction sauvegarde aussi la carte des classes (classmap-<date>.json) pour travailler hors ligne.

  ps5-theme-build.py [--offline classmap.json] [--no-reload] [--inject | --uninject]
  --inject : n'écrit rien dans CSS Loader, injecte le CSS construit dans la fenêtre Big Picture (<style id=ps5-dev>)
             pour essayer ; --uninject le retire.
Sortie : ~/homebrew/themes/PS5 Home/ (theme.json + CSS). À relancer après une mise à jour de Steam.
Revert : supprimer ~/homebrew/themes/PS5 Home puis recharger CSS Loader (ou désactiver le thème).
"""
import datetime, glob, json, os, re, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CEF = os.path.join(HERE, "tools", "cef-eval.py")
SRC = os.path.join(HERE, "src")
OUT = os.path.expanduser("~/homebrew/themes/PS5 Home")
TOKEN = re.compile(r"\{\{([A-Za-z0-9_-]+)(?:@([A-Za-z0-9_-]+))?\}\}")
RAW = re.compile(r"\{\{#([A-Za-z0-9_-]+)\}\}")   # {{#hash}} : classe brute (module non publié par Steam), vérifiée
DOC = "SteamUIStore.WindowStore.GamepadUIMainWindowInstance.BrowserWindow.document"


def cef(expr):
    with tempfile.NamedTemporaryFile("r", suffix=".json") as out:
        env = dict(os.environ, CEF_OUT=out.name)
        subprocess.run([sys.executable, "-I", CEF, "SharedJSContext", expr], env=env, check=True,
                       stdout=subprocess.DEVNULL, timeout=60)
        r = json.load(open(out.name))
    if "value" not in r.get("result", {}):
        raise SystemExit(f"CEF : réponse inattendue : {str(r)[:300]}")
    return r["result"]["value"]


def classmap(offline):
    if offline:
        return json.load(open(offline))
    mods = json.loads(cef('JSON.stringify(DFL.classMap.map(m=>Object.fromEntries('
                          'Object.entries(m).filter(([k,v])=>typeof v==="string"))))'))
    seen, uniq = set(), []
    for m in mods:
        k = json.dumps(m, sort_keys=True)
        if k not in seen and len(m) >= 2:
            seen.add(k); uniq.append(m)
    path = os.path.join(HERE, f"classmap-{datetime.datetime.now():%Y%m%d-%H%M}.json")
    json.dump(uniq, open(path, "w"))
    print("carte des classes :", path, f"({len(uniq)} modules)")
    return uniq


def resolve(mods, prop, hint):
    vals = {m[prop] for m in mods if prop in m and (hint is None or hint in m)}
    if len(vals) != 1:
        cands = [sorted(m)[:6] for m in mods if prop in m][:6]
        raise LookupError(f"{{{{{prop}{'@' + hint if hint else ''}}}}} : {len(vals)} valeur(s) ; modules : {cands}")
    return vals.pop()


def main():
    offline = sys.argv[sys.argv.index("--offline") + 1] if "--offline" in sys.argv else None
    mods = classmap(offline)
    if "--uninject" in sys.argv:
        print(cef(f'(()=>{{const e={DOC}.getElementById("ps5-dev");if(e)e.remove();return "retiré"}})()')); return
    errors, files = [], {}
    raws = sorted({h for path in glob.glob(os.path.join(SRC, "*.css"))
                   for h in RAW.findall(re.sub(r"/\*.*?\*/", "", open(path).read(), flags=re.S))})
    if raws and not offline:
        missing = json.loads(cef("JSON.stringify((()=>{const want=%s;const seen=new Set();for(const sh of %s.styleSheets){let r;try{r=sh.cssRules}catch(e){continue}"
                                 "for(const x of r){const t=x.cssText||'';for(const w of want)if(t.includes('.'+w))seen.add(w)}}return want.filter(w=>!seen.has(w))})())" % (json.dumps(raws), DOC)))
        for h in missing:
            errors.append(f"classe brute {h} absente des feuilles de style de Steam (mise à jour ?)")
    for path in sorted(glob.glob(os.path.join(SRC, "*.css"))):
        text = re.sub(r"/\*.*?\*/", "", open(path, encoding="utf-8").read(), flags=re.S)   # commentaires retirés
        def sub(mt):
            try:
                return resolve(mods, mt.group(1), mt.group(2))
            except LookupError as e:
                errors.append(f"{os.path.basename(path)} : {e}"); return "PS5-UNRESOLVED"
        files[os.path.basename(path)] = TOKEN.sub(sub, RAW.sub(lambda mt: mt.group(1), text))
    if errors:
        print("\n".join(errors)); raise SystemExit(f"{len(errors)} jeton(s) non résolu(s) : rien écrit")
    if "--inject" in sys.argv:
        css = "\n".join(files[k] for k in sorted(files))
        print(cef(f'(()=>{{const D={DOC};let e=D.getElementById("ps5-dev");if(!e){{e=D.createElement("style");e.id="ps5-dev";D.head.appendChild(e)}}e.textContent={json.dumps(css)};return "injecté "+e.textContent.length}})()'))
        return
    tmp = OUT + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for name, text in files.items():
        open(os.path.join(tmp, name), "w", encoding="utf-8").write(text)
    shutil.copy(os.path.join(HERE, "theme.json"), tmp)
    keep = os.path.join(OUT, "config_USER.json")          # réglages du thème choisis dans CSS Loader
    if os.path.exists(keep):
        shutil.copy(keep, tmp)
    # page « Succès » : liste des jeux Kyty + lien vers les trophées enregistrés (lus par PS5 Nav, jamais modifiés)
    if os.path.exists(os.path.join(HERE, "succes", "index.json")):
        shutil.copytree(os.path.join(HERE, "succes"), os.path.join(tmp, "succes"))   # index.json + noms et icônes (ps5-trophees.py)
    if os.path.isdir(os.path.join(HERE, "medias")):
        shutil.copytree(os.path.join(HERE, "medias"), os.path.join(tmp, "medias"))   # onglet Médias (ps5-medias.py)
    if os.path.isdir(os.path.join(HERE, "sons")):
        shutil.copytree(os.path.join(HERE, "sons"), os.path.join(tmp, "sons"))   # musique d'ambiance de l'accueil
        os.symlink(os.path.expanduser("~/.local/share/KytyPS5-Native/data/_Trophies"), os.path.join(tmp, "succes", "kyty"))
    shutil.rmtree(OUT, ignore_errors=True); os.rename(tmp, OUT)
    print("écrit :", OUT, sorted(os.listdir(OUT)))
    if "--no-reload" not in sys.argv and not offline:
        # « reset » de CSS Loader relit les thèmes et les réinjecte (reload_plugin ne réinjecte pas)
        print("CSS Loader relu :", cef('DeckyBackend.call("loader/call_legacy_plugin_method","CSS Loader","reset",{}).then(r=>JSON.stringify(r))'))


if __name__ == "__main__":
    main()
