#!/usr/bin/env python3
"""Génère src/logos.css du thème « PS5 Home » : logo + accroche de chaque jeu en bas à gauche de l'accueil.
logos.css (défaut) s'appuie sur l'attribut html[data-ps5-app] posé par le plugin PS5 Nav (rapide) ;
logos-has.css est la variante sans plugin, en :has() (lente : ~+100 ms par déplacement, mesuré le 18/12/2026).

Sources, dans l'ordre de priorité :
  1. overrides.json (à la main : GTA VI…) : {"<appid>": {"logo": url, "text": "..."}}
  2. logo perso Steam : ~/.local/share/Steam/userdata/<uid>/config/grid/<appid>_logo.png (PNG valide)
  3. logo officiel Steam (appDetailsStore.GetLogoImagesForAppId, après RequestAppDetails)
  Accroche : texte court officiel de Steam en français (GetDescriptions().strSnippet).

Tout passe par le Steam local (CEF, port 8080) : aucune clé, aucun service tiers.
Usage : python3 -I ps5-logos.py [--no-build]   (Big Picture ouvert)
Revert : supprimer src/logos.css et relancer ps5-theme-build.py.
"""
import glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
CEF = os.path.join(HERE, 'tools', 'cef-eval.py')
GRID = glob.glob(os.path.expanduser('~/.local/share/Steam/userdata/*/config/grid'))
OUT = os.path.join(HERE, 'src', 'logos.css')
OUT_HAS = os.path.join(HERE, 'src', 'logos-has.css')
DATA = os.path.join(HERE, 'logos-data.json')
SEL = ('.{{BasicGameCarousel}} > .ReactVirtualized__Grid__innerScrollContainer > '
       'div:is(.gpfocuswithin, :focus-within)')

JS = r'''(async()=>{
const want=new Set([1,2,8,1073741824]);
const apps=collectionStore.allAppsCollection.allApps.filter(a=>want.has(a.app_type));
await Promise.all(apps.filter(a=>a.app_type!=1073741824).map(a=>{try{
  return Promise.all([appDetailsStore.RequestAppDetails(a.appid), appDetailsStore.RequestDescriptionsData(a.appid)]).catch(()=>0);
}catch(e){return 0;}}));
await new Promise(r=>setTimeout(r,4000));
return apps.map(a=>{let logo=[],snip='',custom=[];
  try{logo=appDetailsStore.GetLogoImagesForAppId(a.appid).rgLogoImages||[]}catch(e){}
  try{snip=(appDetailsStore.GetDescriptions(a.appid)||{}).strSnippet||''}catch(e){}
  try{custom=appStore.GetCustomLogoImageURLs(a)||[]}catch(e){}
  return {appid:a.appid,name:a.display_name,type:a.app_type,logo,custom,snip};});
})()'''


def cef(expr):
    import tempfile
    with tempfile.NamedTemporaryFile(suffix='.json') as tmp:
        subprocess.run([sys.executable, '-I', CEF, 'SharedJSContext', expr], capture_output=True, text=True,
                       timeout=120, env=dict(os.environ, CEF_OUT=tmp.name), check=True)
        d = json.load(open(tmp.name))
    if 'exceptionDetails' in d:
        sys.exit('erreur JS : ' + json.dumps(d)[:400])
    return d['result']['value']


def png_ok(path):
    try:
        with open(path, 'rb') as f:
            return f.read(8) == b'\x89PNG\r\n\x1a\n' and os.path.getsize(path) > 1000
    except OSError:
        return False


def css_text(t):
    # pas d'antislash (CSS Loader les double), pas de guillemets droits, une seule ligne
    t = re.sub(r'\[/?[a-z0-9*]+[^\]]*\]', '', t)          # balises BBCode éventuelles
    t = t.replace('\\', '').replace('"', '”')
    return re.sub(r'\s+', ' ', t).strip()


def main():
    apps = cef(JS)
    over = {}
    op = os.path.join(HERE, 'overrides.json')
    if os.path.exists(op):
        over = json.load(open(op))
    rules, rules_has, report = [], [], []
    for a in sorted(apps, key=lambda x: x['name'].lower()):
        aid = str(a['appid'])
        o = over.get(aid, {})
        logo, src = o.get('logo'), 'overrides'
        if not logo:
            for g in GRID:
                if png_ok(os.path.join(g, f'{aid}_logo.png')):
                    logo, src = f'https://steamloopback.host/customimages/{aid}_logo.png', 'grid perso'
                    break
        if not logo and a['logo']:
            logo, src = a['logo'][0].replace('?t=0', ''), 'Steam'
        text = css_text(o.get('text') or a['snip'] or '')
        report.append({'appid': a['appid'], 'name': a['name'], 'logo': logo, 'source': src if logo else None,
                       'text': text})
        if not logo and not text:
            continue
        has = (f'.{{{{BasicHome}}}}:has({SEL} img:is([src*="/assets/{aid}/"], '
               f'[src*="customimages/{aid}."], [src*="customimages/{aid}p."]))')
        fast = f'html[data-ps5-app="{aid}"] .{{{{BasicHome}}}}'
        for out, sel in ((rules, fast), (rules_has, has)):
            out.append(f'/* {css_text(a["name"])} */')
            if logo:
                out.append(f'{sel}::after {{ background-image: url("{logo}"); opacity: 1; }}')
            if text:
                out.append(f'{sel}::before {{ content: "{text}"; }}')
    head = (f'/* GÉNÉRÉ par ps5-logos.py le {time.strftime("%Y-%m-%d %H:%M")} : ne pas modifier à la main '
            f'(modifier overrides.json puis relancer). {sum(1 for r in report if r["logo"])} logos, '
            f'{sum(1 for r in report if r["text"])} accroches. */\n')
    open(OUT, 'w').write(head + '\n'.join(rules) + '\n')
    open(OUT_HAS, 'w').write(head + '\n'.join(rules_has) + '\n')
    json.dump(report, open(DATA, 'w'), ensure_ascii=False, indent=1)
    for r in report:
        print(f"{'LOGO' if r['logo'] else '----'} {r['source'] or '':10} {'TXT' if r['text'] else '---'}  {r['name']}")
    print(f'écrit {OUT} ({len(rules)} lignes) ; détail : {DATA}')
    if '--no-build' not in sys.argv:
        subprocess.run([sys.executable, '-I', os.path.join(HERE, 'ps5-theme-build.py')], check=True)


if __name__ == '__main__':
    main()
