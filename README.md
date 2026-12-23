# PS5 Home — Steam Big Picture façon PS5 (CSS Loader + plugin Decky)

Thème [CSS Loader](https://github.com/DeckThemes/SDH-CssLoader) et petit plugin [Decky](https://github.com/SteamDeckHomebrew/decky-loader)
qui donnent au mode Big Picture / Mode Jeu de SteamOS l'allure de l'accueil PS5 :

- **Accueil épuré** : rangée d'icônes carrées en haut, la sélectionnée agrandie avec son nom à droite,
  illustration du jeu en plein écran, logo + accroche du jeu, boutons « Jouer » (ou « Installer ») et « … »,
  onglets / soldes / nouveautés de Steam masqués (option du thème).
- **Icônes et sélection calées sur la PS5** : tailles, écarts, arrondis, vitesse, contour à reflet tournant, lueur diagonale et
  fondu du nom, mesurés image par image sur la vidéo officielle « First Look at the PlayStation 5 User Experience »
  (valeurs en tête de `src/focusfx.css` ; le contour animé et la lueur demandent le plugin).
- **Page d'un jeu** : les infos Steam (Activité, Contenu perso, Communauté, Informations) habillées façon PS5 :
  illustration fixe qui se floute en descendant, cartes en verre sombre, onglets texte, boutons pilule.
- **Particules** (façon PS4 / PS3) : points lumineux et taches floues qui dérivent lentement sur le fond de l'accueil.
  Option CSS Loader « Particules » : Fluides (60 im/s, défaut) / Éco (6 im/s) / Désactivées. Communes à l'accueil, aux jeux et aux autres pages. Masquées pendant une partie
  et après 5 min sans manette (avec le plugin). Coût mesuré : ~170 % d'un cœur pour l'interface Steam en Fluides
  (~35 % en Éco, ~3 % figé) ; à régénérer avec `ps5-ambient.py [graine]` (densité, tailles, vitesses en tête du script).
  Option « Couleur des particules » : dorées (défaut), sept autres couleurs, ou la vôtre avec « Personnalisée » ; la lumière du fond prend
  la même teinte, à clarté égale (plugin).
  Dans Médias, sur une appli sans affiche, elles prennent, avec le fond, la couleur de l'appli, ou celle de son icône si le thème ne la connaît pas (plugin).
- **Tuile « Accueil »** : sélectionnée au démarrage, aucun jeu mis en avant ; fond sombre à particules dorées quand
  aucun jeu n'est sélectionné (`src/ambient.css`, généré par `ps5-ambient.py`).
- **Accueil, façon hub de bienvenue** (plugin) : sous la rangée, des cartes. Sur Accueil : reprendre le dernier jeu,
  téléchargement en cours, amis en ligne et, avec une source de mesures locale (voir « Cartes de mesures »), BC-250 (CPU, GPU,
  mémoire), stockage et manette. Sur Succès : trophées, derniers débloqués, bientôt débloqués. Discrètes (47 %) tant qu'on reste sur la rangée, pleines dès qu'on descend dessus
  avec Bas ; ✕ ouvre ce que montre la carte (la carte BC-250 se survole mais n'ouvre rien).
- **Succès** (plugin) : tuile à côté d'Accueil et page `/ps5-succes` : succès des jeux Steam et trophées des jeux
  [KytyPS5-Native](https://github.com/superkeka/KytyPS5-Native), avec une page par jeu et une carte d'avancement sous chaque jeu.
  Steam n'a pas de grades : ils sont déduits de la part de joueurs qui ont débloqué le succès (moins de 5 % platine,
  moins de 15 % or, moins de 30 % argent, sinon bronze ; seuils dans `gradeOf`, `plugin-src/ps5nav.js`).
- **Barre du haut** : titre à gauche, icônes et heure à droite, aux dimensions de la PS5.
- **Amis et chat** : panneau latéral (`src/quickaccess.css`) et conversations en bulles (`src/pages.css`). Les bulles sont une
  interprétation, pas une copie de la PS5.
- **Notifications** en haut à droite : `src/toasts.css`, `src/toasts-sp.css`.
- **Paramètres, compte et petites pages** : `src/settings.css` et `src/pages.css` (médias, succès, manette, à propos,
  accessibilité, couleurs, contacts, chat, notes, console, workshop, boutiques CSS Loader et Decky), avec leur titre en haut.
- **Vidéo de démarrage** (plugin) : fondu de la vidéo vers l'accueil, commencé avant sa fin. La vidéo n'est pas fournie
  (voir « Vidéo de démarrage »).
- **Aides des touches** du bas masquées (option CSS Loader).
- **Sons d'interface** (plugin) : sons de la PS5, extraits de captures de console, à leur volume relatif d'origine
  (`sounds-pack/PS5_reel/`, 14 sons nommés par action). Chaque action a le sien : déplacement, validation, retour, dialogue
  ouvert / validé, menu Options, menu PS et accès rapide, clavier (ouverture, touches, fermeture), notification, trophée,
  arrivée sur l'accueil au démarrage. Bout de liste silencieux. Interrupteurs et curseurs : par déduction, pas relevés.
  Ces sons (et ceux de `sounds-pack/PS5_2.0/`) appartiennent à Sony Interactive Entertainment : ils ne sont pas couverts par la
  licence MIT du dépôt.
  Vos propres sons : mêmes noms (`nav`, `enter`, `back`, `prompt`, `promptok`, `options`, `ccon`, `ccoff`, `kbdopen`, `kbdnav`,
  `kbdclose`, `notif`, `trophy`, `home` ; .flac, .wav, .ogg ou .mp3) dans un dossier, puis
  `python3 -I ps5-sounds.py --reel <dossier>` et réinstaller le plugin.
- **Plugin « PS5 Nav »** : rend « Jouer » et « … » réellement utilisables à la manette
  (Bas sur un jeu = Jouer, Droite = « … », ✕ = lancer / ouvrir la page, Haut ou ○ = revenir à la rangée). À la souris : un clic suffit, y compris sur les
  tuiles Accueil et Succès (un second clic sur Succès ouvre la page).
- **Réactivité** : le thème n'utilise plus de sélecteurs `:has()` (leur seule présence ralentissait chaque déplacement
  d'environ 100 ms dans Big Picture). Le plugin PS5 Nav pose à la place des attributs (`data-ps5-app`, `data-ps5-idx`…)
  lus par `src/focus-fast.css` et `src/logos.css`. Option CSS Loader « Moteur de l'accueil » : Rapide (plugin PS5 Nav, défaut)
  / Sans plugin (lent, ancienne version en `:has()` : `focus-has.css`, `logos-has.css`). `focus-fast.css` est généré
  par `ps5-focus-css.py` depuis `focus-has.css`. Sons : décodés une seule fois, au chargement du plugin.
  Le plugin supprime aussi l'animation de défilement du carrousel de l'accueil : Steam ne déplaçait la sélection
  qu'à la fin de cette animation (~150 ms). Mesuré (Event Timing, appui -> image affichée) : ~270 ms -> ~80 ms.
- **Fond calé sur la PS5** (plugin, `src/bg.css`), mesuré image par image sur la même vidéo officielle : au changement de jeu,
  le logo, le texte et les boutons disparaissent d'un coup, l'image change en fondu (~0,45 s, un côté un peu avant l'autre,
  glissement de 8 px), puis reste fixe ; voile sombre à gauche, en haut et en bas, zone claire à droite du centre. En défilement
  rapide, un seul fondu, à l'arrêt. Écarts assumés : le contenu remonte pendant le fondu (~0,26 s après l'appui, contre ~0,95 s
  sur PS5) et les particules restent visibles sur les jeux. Estimés, faute de mesure : le voile du tiers gauche et du bas, et le
  sens du fondu vers la droite (symétrique de celui vers la gauche). Délais : `BG_WAIT` et `INFO_WAIT` dans `plugin-src/ps5nav.js`.
  Illustrations : version haute définition du CDN de Steam (1240 px de haut) si elle existe, sinon celle de Steam.
- **Choix de l'arrière-plan de chaque jeu** (plugin) : dans la page du jeu (« … »), bouton « Arrière-plan » ; ✕ ouvre une rangée
  de vignettes avec aperçu en direct ; ✕ garde, ○ annule, « D'origine » remet l'illustration de base. Images proposées : les vôtres,
  `<appid>_bg1.jpg` … `_bg12.jpg` (ou `.png`, numéros qui se suivent, 1920x1080 conseillé) dans le dossier des illustrations perso de Steam
  (`~/.local/share/Steam/userdata/<id>/config/grid/`), puis les captures du Magasin pour les jeux Steam. Rien n'est stocké dans ce dépôt.
- **Musique** (plugin) : musique d'ambiance sur l'accueil ; sur un jeu, extrait de 30 s de sa bande originale, trouvé par la recherche
  publique d'Apple, environ une demi-seconde après l'arrivée sur la tuile (rien ne se lance en défilement rapide ; sans résultat sûr, l'ambiance
  continue). Bouton « Musique » dans la page du jeu : ambiance ou un autre morceau, avec écoute ; □ « Recadrer » choisit le début et la fin (4 s au moins)
  dans l'extrait, et un second extrait du même morceau quand Deezer en propose un différent. Extraits de 30 s : pas le morceau entier. Coupée au lancement d'un jeu. Réglage dans
  le centre de contrôle : ambiance et jeux / ambiance seule / coupée.
- **Spotify en fond, comme sur PS5** (plugin + `android/musique.py`, demande les applis Android TV) : l'appli Spotify de Médias continue sur l'accueil et
  dans les jeux. Menu Musique du centre de contrôle : pochette, avance, précédent / pause / suivant, volume, aléatoire, répéter, listes récentes ;
  □ met en pause partout dans le centre de contrôle, L1 / R1 changent de titre ; notification à chaque titre (réglable). Voir « Spotify ».
- **Centre de contrôle** (plugin, `src/centre.css`) : le bouton PS ouvre des cartes (jeu en cours, trophées, téléchargement, contacts,
  musique) et une rangée d'icônes en bas : accueil, jeux récents, bibliothèque, magasin, contacts, notifications, téléchargements,
  captures, musique, son, manette, accès rapide, paramètres, marche/arrêt. Fermer un jeu, éteindre et redémarrer demandent un 2e appui.
  « Mettre en veille » n'y est pas : la BC-250 ne se réveille pas.
- **Onglet Médias** (plugin, `src/media.css`) : Haut depuis la rangée, puis Droite. Une affiche, les services, les titres populaires et
  récents en France, et une page par service. Même fondu de fond que les jeux ; l'écran de lancement reste devant jusqu'à ce que l'appli soit dessinée.
  Voir « Médias ».
- **Lumière de la manette** (plugin + `ps5-led.py`, DualSense et DualShock 4) : 2 à 4 couleurs dominantes de l'illustration du jeu
  sélectionné, en fondu ; couleur du service dans Médias ; bleu ailleurs. Une fois le jeu lancé : 14 s, puis la barre est laissée au jeu.
- **Écran de lancement** (plugin, `src/launch.css`) : illustration et logo du jeu à la place du logo Steam.
- **L1 / R1** (plugin) : jeu précédent / suivant sans remonter à la rangée, depuis « Jouer », « … » ou la carte trophées ; on reste
  sur le même bouton. Maintenus : défilement rapide.
- **○** (plugin) : ramène à la tuile Accueil.
- **Carte trophées cliquable** (plugin) : Droite après « … » la sélectionne, ✕ (ou un clic) ouvre les trophées du jeu,
  ○ revient au même jeu.
- **Cartes d'Accueil et Succès** : dégradé mesuré sur l'image officielle du menu principal PS5, ici à 50 % d'opacité (`src/hub.css`).
- **Menu du bouton PS** : menu principal de Steam en carte PS5 (pseudo + pastille en ligne, rangées hautes, séparateurs,
  contour blanc sur la sélection, icônes dessinées pour le thème). `src/mainmenu.css` (fenêtre « MainMenu ») ;
  `src/mainmenu-sp.css` élargit la vue du menu (Steam la cale sur un élément de Big Picture) et éclaircit le fond derrière.
- **Mode veille (BC-250 seulement)** : la partie Python du plugin tourne en root et ne sait faire qu'une chose : quand on
  navigue (manette ou clavier sur Big Picture), CPU en `performance` + GPU plancher 1000 MHz (appui -> image ~40-48 ms au
  lieu de ~80) ; après 150 s sans action ou dès qu'un jeu tourne, retour aux réglages normaux (CPU `schedutil`, GPU
  350 MHz -> réglage enregistré par `bc250-gpu-freq-restore`). Ne fait rien sans l'outillage `/var/lib/bc250-control`.

Aucune image ni police de Sony : seulement la mise en page (police libre Noto Sans). Les sons et la musique d'ambiance, eux, sont de Sony
(voir la licence en bas).

## Prérequis
- SteamOS (ou Linux) en Mode Jeu / Big Picture, avec Decky Loader et CSS Loader installés.
- Python 3. Les scripts parlent au Steam local par son port de débogage CEF (127.0.0.1:8080, ouvert par Decky).

## Installation du thème
```sh
git clone <ce dépôt> ps5-home && cd ps5-home
python3 -I ps5-logos.py          # logos + accroches de VOS jeux (src/logos.css), puis construit le thème
# ou seulement : python3 -I ps5-theme-build.py
```
Le thème est écrit dans `~/homebrew/themes/PS5 Home` et CSS Loader est rechargé ; l'activer dans CSS Loader si besoin.

**Pourquoi un script ?** Steam change les noms de ses classes CSS à chaque mise à jour. Les sources `src/*.css`
utilisent des jetons (`{{NomDeClasse}}`) résolus au moment de la construction sur les classes actuelles de Steam.
**Après une mise à jour de Steam : relancer `ps5-theme-build.py`.** Les rares classes « brutes » (`{{#hash}}`)
sont vérifiées et listées si elles ont disparu (à corriger à la main).

Logos : `overrides.json` (à la main, prioritaire) > logo perso Steam (`userdata/*/config/grid/<appid>_logo.png`) >
logo officiel Steam. Les jeux hors Steam n'ont un logo que via les deux premiers.
Relancer `ps5-logos.py` après l'ajout de jeux.

## Installation du plugin PS5 Nav
```sh
sudo bash install-ps5nav.sh            # installe dans ~/homebrew/plugins/PS5-Nav et relance Decky
sudo bash install-ps5nav.sh --revert   # retire (BC-250 : remet aussi CPU schedutil + GPU enregistré)
```
Le dossier du plugin appartient à root (sa partie Python tourne en root), seul `dist/` reste à l'utilisateur.
`dist/index.js` est au format IIFE (chargé par eval par Decky, `package.json` sans `"type": "module"`).
Source lisible : `plugin-src/ps5nav.js` (le plugin n'a pas d'étape de build : `plugin/PS5-Nav/dist/index.js`).

## Médias, lumière de la manette (facultatif, sans sudo)
```sh
bash extras/install-extras.sh            # services + icônes, modèles de manette, lumière ; reconstruit le thème
bash extras/install-extras.sh --revert
```
- **Services** : la liste est en tête de `ps5-medias.py` (une ligne par service), pensée pour la France. Le script télécharge leurs icônes ;
  elles appartiennent aux éditeurs et ne sont pas dans ce dépôt (`medias/` est ignoré par git). Facultatif : `ps5-tuiles.py` dessine des tuiles plates et
  des logos détourés comme sur la console, à partir de logos à réunir soi-même (liste en tête du script).
- **Ouverture** : dans Google Chrome (Flatpak `com.google.Chrome`, à installer), en plein écran, avec un profil par service. Chaque service
  devient un raccourci Steam masqué, créé au premier lancement : le bouton PS et la fermeture marchent comme pour un jeu.
- **Manette** : modèles Steam Input pour DualSense seulement (`ps5-manette.py`). Une mise à jour de Steam peut les effacer : relancer le script.
- **Lumière** : service utilisateur `bc250-ps5led`, à l'écoute sur 127.0.0.1:8251 et réservé à l'interface de Steam. Il écrit dans
  `/sys/class/leds/*:rgb:indicator`, ce que SteamOS autorise sans root.

### Applis Android TV (facultatif, sudo)
Un site n'est pas fait pour une manette. Avec Waydroid et une image Android TV
([WayDroid-ATV](https://github.com/WayDroid-ATV/waydroid-androidtv-builds)), une tuile de Médias ouvre directement l'appli Android TV, sans
jamais montrer l'accueil d'Android.
```sh
bash android/install-androidtv.sh          # ~1,2 Go à télécharger, 9 Go libres dans /home ; « undo » retire tout
```
Ensuite, Médias > Play Store : se connecter et installer les applis. Leur tuile passe toute seule du site à l'appli ; une appli que le thème ne
connaît pas reçoit une tuile avec son icône.
- **« … »** à côté de « Ouvrir » (ou bouton Options) : désinstaller l'appli, avec confirmation ; elle reste dans « Toutes les applications » en version
  site. Jamais les applis système ni celle qui est ouverte. Pour un service ouvert par son site : le retirer de la rangée. Le
  numéro d'appel (`retire`, `android/android.py`) vaut pour Android 16 ; avec une autre version, c'est la fonction de Waydroid qui sert, et elle refuse
  les applis venues du Play Store.
- **Ouverture en ~1 s** : le service utilisateur `bc250-android` (`android/android.py`) démarre Android une fois, le cache et le fige dès qu'aucune appli n'est
  ouverte (~1,6 Go de mémoire, aucun processeur). Il s'arrête et rend sa mémoire dès qu'un jeu démarre, puis revient ~20 s après la fin. Mesuré sur
  BC-250, de l'appui à l'affichage : 0,6 à 1,9 s selon l'appli, 2,5 s pour YouTube ; ~15 s si Android était arrêté.
- **« Quitter »** (menu PS) laisse l'appli en pause, elle reprend où elle en était. La quitter deux fois de suite en moins de 15 s la referme vraiment.
- Pour passer l'assistant de départ d'Android, le mettre en français, couper ses animations et sa mise en veille, et choisir le nom de l'appareil
  (celui que montre Spotify) :
  ```sh
  cd ~/.local/share/bc250-androidtv; R="python3 -I client.py --avec python3 -I reglage.py"
  $R ecrire global device_provisioned 1; $R ecrire secure user_setup_complete 1; $R ecrire secure tv_user_setup_complete 1
  $R prop persist.sys.locale fr-FR
  $R ecrire global window_animation_scale 0; $R ecrire global transition_animation_scale 0
  $R ecrire secure screensaver_enabled 0; $R ecrire system screen_off_timeout 2147483647
  $R ecrire global device_name "Salon"
  systemctl --user restart bc250-android
  ```
- État et journal : `python3 -I client.py --etat`, `journalctl --user -u bc250-android`. Libérer la mémoire pour une heure : `client.py --arret`.
- « Appareil non certifié » dans le Play Store : `bash android/install-androidtv.sh id` (non testé).
- Essayé avec YouTube, Prime Video, CANAL+, Molotov, Spotify et france.tv. Widevine est en L3 : attendre
  une définition réduite (souvent 480p) sur les vidéos protégées.
- Affiches : elles ouvrent la fiche du titre dans Prime Video et CANAL+, seulement l'appli ailleurs.
- Écran prévu en 1920x1080 (`android/android.py`).

### Spotify
Rien à régler dans le thème : installer Spotify depuis Médias > Play Store et s'y connecter avec son compte. Le thème ne demande, ne lit et ne garde ni
identifiant ni mot de passe ; il lit seulement ce que l'appli annonce à Android (titre, pochette, position), comme le ferait une montre ou un casque.
- Quitter l'appli pendant la lecture : la musique continue. En pause, Android est figé. Un jeu démarre : Android reste si la musique joue ou est en
  pause depuis moins de 10 min, sinon il s'arrête.
- **Jeux Kyty (GTA VI)** : tout est arrêté, le service lui-même est remplacé par une boucle de moins de 1 Mo (`android/veille.sh`).
- Pas de liste « À suivre » : l'appli TV ne donne que le titre en cours. En fond : 12 à 14 % d'un cœur (BC-250).
- Les listes récentes restent sur la machine (`~/.local/share/bc250-androidtv/recents.json`). « À écouter en jouant » : playlists publiques de Spotify,
  identifiants en tête de `android/musique.py`.
- Les numéros d'appel à Android en tête de `android/musique.py` valent pour l'image installée ici (Android 16) ; à revoir avec une autre.
- Arrêt et retour vérifiés avec une vraie partie de GTA VI ; musique pendant un jeu : essayée avec des jeux simulés seulement.

### Logo de démarrage (facultatif, sudo)
`bash extras/bootlogo.sh` cache le logo SteamOS (paramètres noyau ajoutés par GRUB) ; `undo` le remet. Actif au redémarrage suivant.

## Ce qui sort de la machine
- Apple (`itunes.apple.com`) : le nom du jeu sélectionné et de ses voisins, pour trouver leur musique. Musique sur « Ambiance seule » ou coupée pour l'éviter.
- Deezer (`api.deezer.com`), sans compte : le titre et l'artiste du morceau, seulement quand on ouvre « Recadrer » ou qu'un second extrait a été choisi.
- JustWatch (`apis.justwatch.com`) : le code des services, toutes les 6 h, pour les titres populaires en France et leurs images. Rien de personnel.
- Spotify (`open.spotify.com`, `i.scdn.co`), avec les applis Android TV : l'adresse des listes écoutées et des playlists proposées, pour leur nom et leur
  image, sans compte ni identifiant. L'appli Spotify, elle, communique avec Spotify comme partout ailleurs.
- Steam : l'identifiant du jeu, pour les pourcentages de succès et les captures du Magasin.

## Succès et trophées
- **Jeux Steam** : rien à régler. Les pourcentages viennent de l'API publique de Steam
  (`GetGlobalAchievementPercentagesForApp`) : seul l'identifiant du jeu est envoyé, la réponse est gardée 7 jours.
- **Jeux KytyPS5** (facultatif) : créer `succes/index.json` sur le modèle de `succes.exemple.json`, puis relancer
  `ps5-theme-build.py`. `id` : identifiant du jeu (PPSA…) ; `appid` : identifiant du raccourci dans Steam ; `also` : autres
  raccourcis du même jeu ; `file` : fichier écrit par l'émulateur, lu sous `~/.local/share/KytyPS5-Native/data/_Trophies`
  (jamais modifié).
- **Noms et icônes des trophées** (facultatif) : `ps5-trophees.py` les lit dans votre propre copie du jeu. Ils appartiennent à
  l'éditeur : le dossier `succes/` est ignoré par git et aucun n'est fourni ici.

## Cartes de mesures
Les cartes « BC-250 », « Stockage » et « Manette » interrogent `http://127.0.0.1:8250/api` toutes les 2 s quand la tuile Accueil est sélectionnée
(`HUB_API` dans `plugin-src/ps5nav.js`). Aucun serveur n'est fourni ; sans réponse, ces cartes sont masquées.
Pour en faire un, répondre en JSON avec l'en-tête `Access-Control-Allow-Origin: https://steamloopback.host` :

| Champs | Contenu |
|---|---|
| `cpu_c`, `gpu_c` | températures (°C) |
| `cpu_mhz`, `cpu_oc`, `cpu_usage` | fréquence, fréquence maximale (MHz), charge (%) |
| `gpu_mhz`, `gpu_limit`, `gpu_target`, `gpu_busy`, `gpu_mv` | fréquence, limite, cible (MHz), charge (%), tension (mV) |
| `gpu_w`, `ppt_peak` | puissance CPU + GPU et son pic (W) |
| `ram_avail_mb`, `ram_total_mb`, `gtt_mb` | mémoire (Mio) ; la GTT est affichée sur 14 Go |
| `alerts` | liste, vide si tout va bien |
| `disks` | `[{"name", "total", "free"}]` en octets (`Interne` = disque système) |
| `pads` | `[{"pct", "status"}]`, `status` : `Charging`, `Full` ou `Discharging` |

## Vidéo de démarrage
L'animation de la PS5 appartient à Sony : elle n'est pas dans ce dépôt. Pour utiliser la vidéo de votre choix, convertissez-la
en WebM (VP9 + Opus) et placez-la ici, sans sudo, puis relancez Steam :
`~/.steam/root/config/uioverrides/movies/steam_os_startup.webm`
(`deck_startup.webm` sur Steam Deck, non testé). Exemple :
`ffmpeg -i video.mp4 -c:v libvpx-vp9 -b:v 0 -crf 30 -c:a libopus steam_os_startup.webm`

## Désinstaller
Supprimer `~/homebrew/themes/PS5 Home` (ou désactiver le thème dans CSS Loader), et `sudo bash install-ps5nav.sh --revert`.

## Notes
- Mis au point en 1920x1080 sur une carte AMD BC-250 sous SteamOS (Steam client de décembre 2026).
- `src/home.css` / `src/gamepage.css` contiennent quelques règles propres à GTA VI (raccourcis non-Steam de l'auteur,
  repérés par leur identifiant) : sans effet chez vous, à adapter comme exemple.
- `tools/cef-eval.py` : petit client CDP (évaluer du JS dans Steam, captures `--shot=fichier.png`, touches `--key=Down`).
- `DESIGN.md` : la cible visuelle.

Licence : MIT (voir `LICENSE`, sauf le logo GTA VI et les sons de `sounds-pack/`, de `sons/` et ceux intégrés au plugin, qui appartiennent à leurs propriétaires).
