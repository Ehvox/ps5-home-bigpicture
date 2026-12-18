#!/bin/bash
# Installe le plugin Decky « PS5 Nav » (navigation PS5 sur l'accueil Big Picture).
#   sudo bash install-ps5nav.sh            -> installe / met à jour
#   sudo bash install-ps5nav.sh --revert   -> retire
# Le dossier des plugins Decky appartient à root, d'où le sudo. Decky est relancé (l'interface Steam se recharge).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "À lancer avec sudo"; exit 1; }
U="${SUDO_USER:-deck}"; H="$(getent passwd "$U" | cut -d: -f6)"
SRC="$(cd "$(dirname "$0")" && pwd)/plugin/PS5-Nav"
DST="$H/homebrew/plugins/PS5-Nav"
[ -d "$H/homebrew/plugins" ] || { echo "Decky introuvable ($H/homebrew/plugins)"; exit 1; }
if [ "${1:-}" = "--revert" ]; then
  rm -rf "$DST"; echo "PS5 Nav retiré"
else
  [ -f "$SRC/dist/index.js" ] || { echo "source absente : $SRC"; exit 1; }
  rm -rf "$DST"; cp -r "$SRC" "$DST"
  chown root:root "$DST" "$DST/plugin.json"; chown -R "$U:$U" "$DST/dist" "$DST/main.py" "$DST/package.json"
  echo "PS5 Nav installé dans $DST"
fi
systemctl restart plugin_loader && echo "Decky relancé"
