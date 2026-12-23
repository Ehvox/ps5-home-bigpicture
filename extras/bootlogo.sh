#!/usr/bin/env bash
# Cache le logo SteamOS au démarrage (écran noir jusqu'à la vidéo), pour le thème PS5 Home.
#   bash extras/bootlogo.sh          -> cache le logo (demande le mot de passe sudo)
#   bash extras/bootlogo.sh undo     -> remet le logo
#   bash extras/bootlogo.sh status   -> état, sans rien changer
# Méthode : un petit fichier de réglages GRUB de plus, rien d'autre n'est modifié. Actif au prochain
# démarrage. Une mise à jour de SteamOS peut l'effacer : relancer le script. Dépannage : les messages d'erreur du noyau restent visibles.
set -u
F=/etc/default/grub.d/ps5-bootlogo.cfg
CFG=/efi/EFI/steamos/grub.cfg
SUDO=""; [ "$(id -u)" -eq 0 ] || SUDO="sudo"
status() {
    [ -e "$F" ] && echo "réglage         : logo caché (au prochain démarrage)" || echo "réglage         : logo affiché"
    # Android (Waydroid) réserve /proc/cmdline à root en démarrant : on lit le 2e réglage du script (curseur), visible par tous
    [ "$(cat /sys/module/vt/parameters/global_cursor_default 2>/dev/null)" = 0 ] && echo "démarrage actuel : logo caché" || echo "démarrage actuel : logo affiché"
}
# régénère la configuration de démarrage ; en cas d'échec, l'ancienne est remise
regen() {
    $SUDO test -s "$CFG" || { echo "ÉCHEC : $CFG introuvable, rien changé"; return 1; }
    $SUDO cp "$CFG" "$CFG.ps5bak" || return 1
    if $SUDO update-grub && $SUDO grep -q vmlinuz "$CFG"; then $SUDO rm -f "$CFG.ps5bak"; return 0; fi
    echo "ÉCHEC de update-grub : ancienne configuration remise"; $SUDO cp "$CFG.ps5bak" "$CFG"; return 1
}
case "${1:-on}" in
  on)
    printf '%s\n' '# Thème PS5 Home : pas de logo SteamOS au démarrage. Retirer avec : bash extras/bootlogo.sh undo' \
      'GRUB_CMDLINE_LINUX_DEFAULT="${GRUB_CMDLINE_LINUX_DEFAULT:-} plymouth.enable=0 vt.global_cursor_default=0"' | $SUDO tee "$F" >/dev/null || { echo "ÉCHEC : $F"; exit 1; }
    if regen && $SUDO grep -q 'plymouth.enable=0' "$CFG"; then echo "== Logo caché au prochain démarrage =="
    else $SUDO rm -f "$F"; echo "Réglage retiré, rien n'est changé."; exit 1; fi ;;
  undo) $SUDO rm -f "$F" && regen && echo "== Logo SteamOS remis au prochain démarrage ==" ;;
  status) ;;
  *) echo "usage : bash extras/bootlogo.sh [on|undo|status]"; exit 2 ;;
esac
status
