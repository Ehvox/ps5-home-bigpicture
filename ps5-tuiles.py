#!/usr/bin/env python3
# Tuiles et logos de l'onglet Médias, dessinés à plat comme sur la console (référence : image officielle « TV et vidéo » de
# playstation.com). Remplace les icônes de l'App Store, qui portent le relief et le reflet blanc de l'iPhone.
#   medias/<id>.png = tuile carrée 512 px ; medias/<id>-logo.png = logo seul, fond transparent.
# FACULTATIF : sans lui, Médias garde les icônes de l'App Store et le nom écrit des services.
# Sources à réunir soi-même dans logos-src/ (marques de leurs propriétaires : non fournies), un fichier absent = service laissé tel quel :
#   logo complet, Wikimedia Commons : youtube prime canal molotov twitch francetv playstore spotify netflix hbo crunchyroll arte tf1 (.svg)
#   symbole seul, Simple Icons : si-spotify.svg      icône de l'App Store : prime-store molotov-store tf1-store m6-store (.png)
# Les cadrages plus bas sont réglés pour ces fichiers-là. Puis relancer ps5-medias.py et ps5-theme-build.py.
# Dessin fait par Steam (canvas, port CEF 8080) : Steam doit tourner.
import base64, json, os, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); CEF = os.path.join(H, "tools", "cef-eval.py")
def js(code):
    with tempfile.TemporaryDirectory() as t:
        open(t + "/a.js", "w").write(code)
        subprocess.run([sys.executable, "-I", CEF, "SharedJSContext", "@" + t + "/a.js"], env=dict(os.environ, CEF_OUT=t + "/o"), check=True, stdout=subprocess.DEVNULL, timeout=120)
        r = json.load(open(t + "/o"))
    if "value" not in r.get("result", {}): raise SystemExit(str(r)[:800])
    return r["result"]["value"]
src = {}
if not os.path.isdir(H + "/logos-src"): raise SystemExit("logos-src/ absent : voir l'en-tête de ce script")
for f in sorted(os.listdir(H + "/logos-src")):
    m = "image/svg+xml" if f.endswith(".svg") else "image/png"
    src[f.rsplit(".", 1)[0]] = f"data:{m};base64," + base64.b64encode(open(H + "/logos-src/" + f, "rb").read()).decode()
CODE = r"""(async()=>{const S=__S__,out={};
const load=async k=>{if(!S[k])throw new Error(k);const i=new Image();await new Promise((a,b)=>{i.onload=a;i.onerror=()=>b(new Error(k));i.src=S[k]});return i};
const cv=(w,h)=>{const c=document.createElement('canvas');c.width=Math.round(w);c.height=Math.round(h);return c};
// dessine la source en grand (1400 px), zone [x0,y0,x1,y1], puis transforme chaque point et rogne le vide
const get=async(k,f,z=[0,0,1,1])=>{const i=await load(k),s=1400/Math.max(i.naturalWidth,i.naturalHeight),w=i.naturalWidth*s,h=i.naturalHeight*s,c=cv(w*(z[2]-z[0]),h*(z[3]-z[1])),x=c.getContext('2d');
 x.drawImage(i,-w*z[0],-h*z[1],w,h);const d=x.getImageData(0,0,c.width,c.height),p=d.data;let a=c.width,b=c.height,e=0,g=0;
 for(let n=0;n<p.length;n+=4){if(f){const r=f(p[n],p[n+1],p[n+2],p[n+3]);p[n]=r[0];p[n+1]=r[1];p[n+2]=r[2];p[n+3]=r[3]}if(p[n+3]>24){const X=n/4%c.width,Y=n/4/c.width|0;if(X<a)a=X;if(X>e)e=X;if(Y<b)b=Y;if(Y>g)g=Y}}
 x.putImageData(d,0,0);const o=cv(e-a+1,g-b+1);o.getContext('2d').drawImage(c,-a,-b);return o};
const tint=(r,g,b)=>(R,G,B,A)=>[r,g,b,A], W=tint(255,255,255), K=tint(12,12,14);
const clair=(r,g,b,a)=>Math.max(r,g,b)-Math.min(r,g,b)<40&&Math.max(r,g,b)<150?[255,255,255,a]:[r,g,b,a];
const gris=(r,g,b,a)=>[255,255,255,Math.max(0,Math.min(255,(r-150)*255/105))*a/255];                       // blanc sur fond gris
const noir=(r,g,b)=>{const m=Math.max(r,g,b),q=Math.max(0,Math.min(1,(m-60)/150));return[r*255/(m||1),g*255/(m||1),b*255/(m||1),q*255]}; // logo clair sur fond sombre
const encre=(r,g,b)=>[0,0,0,Math.max(0,Math.min(255,(165-(r*.3+g*.59+b*.11))*2.2))];                         // logo noir sur fond jaune
const ombre=(r,g,b,a)=>{const t=Math.min(1,(255-g)/185);return[255-t*231,255-t*231,255-t*228,a]};            // violet de Twitch -> ombre sombre
const rot=c=>{const o=cv(c.height,c.width),x=o.getContext('2d');x.translate(o.width,0);x.rotate(Math.PI/2);x.drawImage(c,0,0);return o};
const cote=(a,b,h,esp)=>{const wa=a.width*h/a.height,hb=h*.62,wb=b.width*hb/b.height,o=cv(wa+esp+wb,h),x=o.getContext('2d');x.drawImage(a,0,0,wa,h);x.drawImage(b,wa+esp,h*.24,wb,hb);return o};
const tuile=(id,bg,c,larg,haut=.7)=>{const o=cv(512,512),x=o.getContext('2d');if(bg.length>1){const g=x.createLinearGradient(0,0,0,512);bg.forEach((q,i)=>g.addColorStop(i/(bg.length-1),q));x.fillStyle=g}else x.fillStyle=bg[0];x.fillRect(0,0,512,512);
 x.imageSmoothingQuality='high';if(c){const s=Math.min(512*larg/c.width,512*haut/c.height),w=c.width*s,h=c.height*s;x.drawImage(c,256-w/2,256-h/2,w,h)}out[id+'.png']=o.toDataURL('image/png')};
const logo=(id,c)=>{const s=Math.min(1,900/c.width,300/c.height),o=cv(c.width*s,c.height*s),x=o.getContext('2d');x.imageSmoothingQuality='high';x.drawImage(c,0,0,o.width,o.height);out[id+'-logo.png']=o.toDataURL('image/png')};
let a,b;
try{a=await get('si-spotify',tint(30,215,96)); tuile('spotify',['#1c1818','#121010'],a,.8,.8); logo('spotify',await get('spotify',W,[0,0,.965,1]));}catch(e){}
try{logo('youtube',await get('youtube',clair)); tuile('youtube',['#ffffff','#f1f1f3'],await get('youtube'),.72);}catch(e){}
try{a=await get('netflix',tint(229,9,20)); logo('netflix',a); tuile('netflix',['#ffffff','#ededf0'],a,.8);}catch(e){}
try{logo('prime',await get('prime',W)); a=await load('prime-store'); tuile('prime',['#0779ff'],a,1,1);}catch(e){}
try{a=await get('canal',gris,[.02,.08,.98,.92]); logo('canal',a); tuile('canal',['#141416','#000000'],a,.8);}catch(e){}
try{logo('molotov',await get('molotov',null,[0,0,1,.735])); tuile('molotov',['#ffc61a','#ffbb00'],await get('molotov-store',encre,[.12,.12,.88,.88]),.62,.62);}catch(e){}
try{logo('hbo',await get('hbo',W)); tuile('hbo',['#1b1b20','#050507'],await get('hbo',W),.62,.6);}catch(e){}
try{logo('twitch',await get('twitch')); tuile('twitch',['#9a52ff','#8b3dff'],await get('twitch',ombre),.8);}catch(e){}
try{a=await get('crunchyroll',tint(255,94,0),[0,0,1,.8]); b=await get('crunchyroll',W,[0,.8,1,1]); logo('crunchyroll',cote(a,b,280,60)); tuile('crunchyroll',['#ff6b0f','#fb5b00'],await get('crunchyroll',W),.6,.64);}catch(e){}
try{logo('arte',rot(await get('arte',tint(250,72,28)))); tuile('arte',['#ff5226','#f43f12'],rot(await get('arte',W)),.76);}catch(e){}
try{logo('francetv',await get('francetv',clair)); tuile('francetv',['#17171c','#060608'],await get('francetv',null,[.69,0,1,1]),.76);}catch(e){}
try{logo('tf1',await get('tf1',W)); a=await load('tf1-store'); tuile('tf1',['#0000ff'],a,1,1);}catch(e){}
try{logo('m6',await get('m6-store',noir,[.03,.2,.99,.8])); a=await load('m6-store'); tuile('m6',['#222222'],a,1,1);}catch(e){}
try{logo('playstore',await get('playstore',clair)); tuile('playstore',['#ffffff','#ededf0'],await get('playstore',null,[0,0,.185,1]),.56,.56);}catch(e){}
return JSON.stringify(out)})()"""
r = json.loads(js(CODE.replace("__S__", json.dumps(src))))
os.makedirs(H + "/medias", exist_ok=True)
for n, u in r.items(): open(f"{H}/medias/{n}", "wb").write(base64.b64decode(u.split(",")[1]))
print(len(r), "images écrites dans medias/")
