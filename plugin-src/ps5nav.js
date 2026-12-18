// PS5 Nav : plugin Decky sans étape de build ; source lisible : plugin-src/ps5nav.js
const definePlugin = (fn) => (...args) => fn(...args);

// Navigation PS5 sur l'accueil de Big Picture : Bas sur une tuile -> boutons « Jouer/Installer » et « … ».
// Le focus de Steam reste sur la tuile ; on éclaire les boutons du thème via des classes sur <html>.
// Retourne une fonction qui retire tout.
function ps5navInstall(win, log) {
  const doc = win.document;
  const carouselCls = (DFL.classMap.find(m => m && m.BasicGameCarousel) || {}).BasicGameCarousel;
  const uninstCls = (DFL.classMap.find(m => m && m.UninstalledIcon) || {}).UninstalledIcon;
  const tabsCls = (DFL.classMap.find(m => m && m.GamepadTabbedPage && m.TabHeaderRowWrapper) || DFL.classMap.find(m => m && m.GamepadTabbedPage) || {}).GamepadTabbedPage;
  const homeCls = (DFL.classMap.find(m => m && m.BasicHome) || {}).BasicHome;
  let lastTileFocusable = null;
  const UP = 9, DOWN = 10, LEFT = 11, RIGHT = 12;
  let state = 0, tile = null;
  const set = (s, t) => {
    state = s; tile = s ? t : null;
    doc.documentElement.classList.toggle('ps5nav-play', s === 1);
    doc.documentElement.classList.toggle('ps5nav-more', s === 2);
  };
  const homeTile = el => {
    const t = el && el.closest && el.closest('.ReactVirtualized__Grid__innerScrollContainer > div');
    return t && carouselCls && t.parentElement.parentElement.classList.contains(carouselCls) ? t : null;
  };
  const appOf = t => {
    const img = t.querySelector('img'); const m = img && img.src.match(/assets\/(\d+)\/|customimages\/(\d+)/);
    const appid = m ? +(m[1] || m[2]) : 0;
    return { appid, ov: appid ? appStore.GetAppOverviewByAppID(appid) : null,
             installed: !(uninstCls && t.querySelector('.' + uninstCls)) };
  };
  const block = e => { e.preventDefault(); e.stopPropagation(); e.stopImmediatePropagation(); };
  const openPage = a => DFL.Navigation.Navigate('/library/app/' + a.appid);
  const onDir = e => {
    const t = homeTile(e.target); if (!t) { if (state) set(0); return; }
    const b = e.detail && e.detail.button;
    if (state === 0) { if (b === DOWN) { block(e); set(1, t); } return; }
    block(e);
    if (b === UP) set(0);
    else if (state === 1 && b === RIGHT) set(2, t);
    else if (state === 2 && b === LEFT) set(1, t);
  };
  const onOk = e => {
    if (!state || !homeTile(e.target)) return;
    block(e);
    const a = appOf(tile || homeTile(e.target)); const s = state; set(0);
    if (!a.appid) return;
    log && log('ok', s, a.appid, a.installed);
    if (s === 2 || !a.installed) openPage(a);           // « … » ou jeu non installé : page du jeu
    else SteamClient.Apps.RunGame(String(a.ov && a.ov.m_gameid || a.appid), '', -1, 100);  // « Jouer »
  };
  const onCancel = e => { if (state && homeTile(e.target)) { block(e); set(0); } };
  // nœud de navigation Steam d'un élément (pour lui rendre le focus manette)
  const navNode = el => {
    try {
      for (const t of FocusNavController.m_ActiveContext.m_rgGamepadNavigationTrees) {
        const st = [t.m_Root]; let n = 0;
        while (st.length && n++ < 50000) { const x = st.pop(); if (!x) continue; if (x.m_element === el) return x; (x.m_rgChildren || []).forEach(c => st.push(c)); }
      }
    } catch (e) {}
    return null;
  };
  const hiddenHomeContent = el => {
    if (!tabsCls || !el.closest) return false;
    const page = el.closest('.' + tabsCls);
    if (!page || !homeCls || !page.closest('.' + homeCls)) return false;
    const r = page.getBoundingClientRect();
    return r.width === 0 && r.height === 0;   // onglets masqués par le thème
  };
  const onFocus = e => { if (state && homeTile(e.target) !== tile) set(0); };
  // la sélection manette (.gpfocus) tombe dans le contenu masqué de l'accueil -> rendue au dernier jeu.
  // (le focus du navigateur, lui, reste sur la tuile : pas d'événement focusin, d'où la surveillance)
  const guard = setInterval(() => {
    const g = doc.querySelector('.gpfocus'); if (!g) return;
    if (homeTile(g)) { lastTileFocusable = g; return; }
    if (lastTileFocusable && lastTileFocusable.isConnected && hiddenHomeContent(g)) {
      const node = navNode(lastTileFocusable);
      if (node) { try { node.BTakeFocus(); log && log('focus rendu au jeu'); } catch (err) {} }
    }
  }, 200);
  const touch = () => { lastInput = Date.now(); if (doc.documentElement.classList.contains('ps5-idle')) doc.documentElement.classList.remove('ps5-idle'); };
  const L = [['vgp_onbuttondown', touch], ['keydown', touch], ['pointermove', touch], ['wheel', touch],
             ['vgp_ondirection', onDir], ['vgp_onok', onOk], ['vgp_oncancel', onCancel], ['focusin', onFocus]];
  L.forEach(([n, f]) => doc.addEventListener(n, f, true));
  return () => { clearInterval(guard); L.forEach(([n, f]) => doc.removeEventListener(n, f, true)); set(0); };
}

// s'accroche à la fenêtre Big Picture (elle peut arriver après le plugin, ou être recréée)
let current = null, off = null, timer = null;
let lastInput = Date.now();
const IDLE_MS = 5 * 60 * 1000;   // 5 min sans manette/clavier -> ps5-idle (le thème arrête ses particules)
function attach() {
  try {
    const inst = window.SteamUIStore && SteamUIStore.WindowStore && SteamUIStore.WindowStore.GamepadUIMainWindowInstance;
    const win = inst && inst.BrowserWindow;
    if (!win || !win.document || !window.DFL || !DFL.classMap) return;
    // jeu en cours -> classe ps5-ingame : le thème arrête ses animations (particules) pendant la partie
    try {
      const ingame = !!(SteamUIStore.MainRunningAppID || (SteamUIStore.RunningApps && SteamUIStore.RunningApps.length));
      win.document.documentElement.classList.toggle('ps5-ingame', ingame);
      win.document.documentElement.classList.toggle('ps5-idle', Date.now() - lastInput > IDLE_MS);
    } catch (e) {}
    if (current === win.document) return;
    if (off) { try { off(); } catch (e) {} }
    off = ps5navInstall(win, (...a) => console.log('[PS5 Nav]', ...a));
    current = win.document;
    console.log('[PS5 Nav] accroché à Big Picture');
  } catch (e) { console.warn('[PS5 Nav]', e); }
}

// Tout en texte simple (des chaînes sont des nœuds React valides) : aucune dépendance à window.SP_REACT,
// qui peut manquer au tout début du chargement de Decky (cause de l'échec du 18/12 14:17).
var index = definePlugin(() => {
  try { attach(); } catch (e) { console.warn('[PS5 Nav]', e); }
  if (timer) clearInterval(timer);
  timer = setInterval(attach, 2000);
  return {
    name: 'PS5 Nav',
    title: 'PS5 Nav',
    content: 'Accueil façon PS5 : Bas sur un jeu éclaire Jouer, Droite « … », Haut ou Retour revient au jeu. Entrée : Jouer lance le jeu, Installer et « … » ouvrent sa page.',
    icon: '▶',
    onDismount() {
      clearInterval(timer); timer = null;
      if (off) { try { off(); } catch (e) {} }
      off = null; current = null;
    },
  };
});

export { index as default };
