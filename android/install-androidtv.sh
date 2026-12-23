#!/usr/bin/env bash
# Applis Android TV pour l'onglet Médias (SteamOS, processeur x86-64) : Waydroid (dépôts de SteamOS) + image Android TV 16 avec Play Store (projet WayDroid-ATV).
#   bash android/install-androidtv.sh          -> installe (demande le mot de passe sudo après le téléchargement, ~1,2 Go)
#   bash android/install-androidtv.sh prepare  -> télécharge et vérifie seulement (sans sudo)
#   bash android/install-androidtv.sh undo     -> retire tout, applis et comptes Android compris
#   bash android/install-androidtv.sh id       -> numéro à enregistrer chez Google si le Play Store dit « appareil non certifié » (sudo, lecture seule)
#   bash android/install-androidtv.sh status   -> état, sans rien changer
# Android tourne dans un conteneur, à côté de SteamOS. Ajouts au système : 9 petits paquets, un service, une règle de pare-feu,
# /etc/waydroid-extra et /var/lib/waydroid. L'image et les applis restent dans /home. Rien au noyau.
# Au démarrage du Mode Jeu, le service utilisateur bc250-android prépare Android puis le fige (~1,6 Go de mémoire, aucun processeur) : voir android.py.
set -u
HERE=$(cd "$(dirname "$0")" && pwd); D=$HOME/.local/share/bc250-androidtv; IMG=$D/images
B=https://github.com/WayDroid-ATV/waydroid-androidtv-builds/releases/download/20260403
S=lineage-23.0-20260403-GAPPS-waydroid_tv_x86_64-system.zip;    SH=ddf5995f9104fe7164ad326def8bbed5cbf6340b55da5012e240b5855c44953b
V=lineage-23.0-20260403-MAINLINE-waydroid_tv_x86_64-vendor.zip; VH=8b8b176c7d3b34719889f3c891d86b98af8dbbb2f737a970e89302fa3d0cf077
NEW=$D/paquets-ajoutes; U=$HOME/.config/systemd/user; N=bc250-android.service
die() { echo "ÉCHEC : $*"; exit 1; }
[ "$(id -u)" -ne 0 ] || die "à lancer sans sudo devant (il le demande au bon moment)"
get() {   # fichier, empreinte, image attendue
    [ -s "$IMG/$3" ] && return 0
    curl -fL --retry 3 -C - -o "$D/$1" "$B/$1" || die "téléchargement de $1"
    echo "$2  $D/$1" | sha256sum -c --quiet || { rm -f "$D/$1"; die "empreinte de $1 incorrecte, fichier supprimé"; }
    unzip -o -q "$D/$1" "$3" -d "$IMG" && rm -f "$D/$1" || die "extraction de $3"
}
case "${1:-on}" in
  status)
    for p in waydroid cage; do pacman -Q $p 2>/dev/null || echo "$p : pas installé"; done
    echo "services : $(systemctl is-active waydroid-container 2>/dev/null) (Waydroid), $(systemctl --user is-active $N 2>/dev/null) ($N)"; ls -lh "$IMG" 2>/dev/null; df -h / /var /home | cut -c1-70
    command -v waydroid >/dev/null && waydroid status ;;
  on|prepare)
    [ "$(df --output=avail -BG /home | tail -1 | tr -dc 0-9)" -ge 9 ] || die "il faut 9 Go libres dans /home"
    [ "$(df --output=avail -BM / | tail -1 | tr -dc 0-9)" -ge 200 ] || die "il faut 200 Mo libres sur le système"
    grep -qw binder /proc/filesystems || die "ce noyau n'a pas binder"
    mkdir -p "$IMG"; get "$S" "$SH" system.img; get "$V" "$VH" vendor.img
    [ "${1:-on}" = prepare ] && { echo "== Image prête, système inchangé =="; exit 0; }
    echo "== Image vérifiée. Mot de passe sudo pour la partie système =="; sudo -v || die "sudo"
    RO=$(steamos-readonly status 2>/dev/null); [ "$RO" = enabled ] && { sudo steamos-readonly disable || die "système en lecture seule"; }
    [ -s "$NEW" ] || pacman -Sp --print-format '%n' waydroid cage 2>/dev/null | while read -r p; do pacman -Qq "$p" >/dev/null 2>&1 || echo "$p"; done > "$NEW"
    sudo pacman -S --needed --noconfirm waydroid cage; R=$?
    [ "$RO" = enabled ] && sudo steamos-readonly enable
    [ $R -eq 0 ] || die "pacman (rien d'autre n'a été changé)"
    sudo mkdir -p /etc/waydroid-extra && sudo ln -sfn "$IMG" /etc/waydroid-extra/images || die "lien vers l'image"
    sudo waydroid init -f || die "waydroid init"
    P=/var/lib/waydroid/waydroid_base.prop
    sudo grep -q bt_remote_pairing "$P" || echo 'atv.setup.bt_remote_pairing=false' | sudo tee -a "$P" >/dev/null     # pas de télécommande Bluetooth à associer
    if systemctl is-active -q firewalld; then sudo firewall-cmd -q --permanent --zone=trusted --add-interface=waydroid0; sudo firewall-cmd -q --zone=trusted --add-interface=waydroid0; fi
    sudo systemctl enable --now waydroid-container || die "service waydroid-container"
    cp "$HERE"/*.py "$HERE"/{lancer,site,veille}.sh "$D/" && chmod +x "$D"/{lancer,site,veille}.sh || die "copie des scripts"
    rm -f "$D/retour.py"      # version 2.14
    dirname "$HERE" > "$D/depot"; mkdir -p "$(dirname "$HERE")/medias"; python3 "$D/applis.py"
    mkdir -p "$U" && cp "$HERE/$N" "$U/$N" && systemctl --user daemon-reload && systemctl --user enable "$N" && systemctl --user restart "$N" || die "service $N"
    echo "== Android TV installé. Ouvrir Médias > Play Store pour se connecter et installer des applis (voir README). ==" ;;
  id)
    sudo -v || die "sudo"
    N=$(sudo python3 -I -c "
import glob, sqlite3
for f in glob.glob('$HOME/.local/share/waydroid/data/data/com.google.android.gsf/databases/gservices.db'):
    for r in sqlite3.connect('file:' + f + '?mode=ro', uri=True).execute(\"select value from main where name='android_id'\"): print(r[0])")
    [ -n "$N" ] || die "pas encore de numéro : ouvre le Play Store une fois, attends une minute, puis recommence"
    echo "Numéro : $N"; echo "À coller sur https://www.google.com/android/uncertified (connecté à ton compte Google), puis attendre quelques minutes." ;;
  undo)
    echo "Ceci efface Android TV, ses applis et ses comptes."; read -rp "Continuer ? (oui/non) " r; [ "$r" = oui ] || exit 0
    sudo -v || die "sudo"
    systemctl --user disable --now "$N" 2>/dev/null; rm -f "$U/$N"; systemctl --user daemon-reload
    command -v waydroid >/dev/null && waydroid session stop 2>/dev/null
    sudo systemctl disable --now waydroid-container 2>/dev/null
    if findmnt -rno TARGET | grep -E '/waydroid(/|$)'; then die "Android est encore monté (ci-dessus) : redémarrer la machine puis relancer undo"; fi
    if systemctl is-active -q firewalld; then sudo firewall-cmd -q --permanent --zone=trusted --remove-interface=waydroid0; sudo firewall-cmd -q --zone=trusted --remove-interface=waydroid0; fi
    RO=$(steamos-readonly status 2>/dev/null); [ "$RO" = enabled ] && sudo steamos-readonly disable
    [ -s "$NEW" ] && mapfile -t L < "$NEW" && sudo pacman -R --noconfirm "${L[@]}"
    [ "$RO" = enabled ] && sudo steamos-readonly enable
    sudo rm -f /etc/waydroid-extra/images; sudo rmdir /etc/waydroid-extra 2>/dev/null
    sudo rm -rf --one-file-system /var/lib/waydroid "$HOME/.local/share/waydroid" "$D"
    mkdir -p "$D" && cp "$HERE"/{site.sh,fenetre.py,xfen.py} "$D/" && chmod +x "$D/site.sh"      # les sites de Médias s'en servent
    rm -f "$(dirname "$HERE")"/medias/{android,prise,spotify}.json "$HOME/homebrew/themes/PS5 Home"/medias/{android,prise,spotify}.json
    echo "== Android TV retiré. Relancer ps5-theme-build.py. ==" ;;
  *) echo "usage : bash android/install-androidtv.sh [prepare|id|undo|status]"; exit 1 ;;
esac
