#!/bin/bash
# Installe le plugin Decky « PS5 Nav » (navigation PS5 sur l'accueil Big Picture).
#   sudo bash install-ps5nav.sh            -> installe / met à jour
#   sudo bash install-ps5nav.sh --revert   -> retire
# Le dossier des plugins Decky appartient à root, d'où le sudo. La partie Python tourne en root (mode veille BC-250,
# inactif ailleurs). Decky est relancé (l'interface Steam se recharge).
set -euo pipefail
[ "$(id -u)" = 0 ] || { echo "À lancer avec sudo"; exit 1; }
U="${SUDO_USER:-deck}"; H="$(getent passwd "$U" | cut -d: -f6)"
SRC="$(cd "$(dirname "$0")" && pwd)/plugin/PS5-Nav"
DST="$H/homebrew/plugins/PS5-Nav"
[ -d "$H/homebrew/plugins" ] || { echo "Decky introuvable ($H/homebrew/plugins)"; exit 1; }
if [ "${1:-}" = "--revert" ]; then
  rm -rf "$DST"; echo "PS5 Nav retiré"
  R=/var/lib/bc250-control/bin/bc250-gpu-freq-restore
  if [ -x "$R" ]; then   # BC-250 : remet CPU schedutil + réglage GPU enregistré (mode veille)
    echo schedutil | tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor >/dev/null; "$R" || true
    echo "CPU schedutil + GPU réglage enregistré rétablis"
  fi
else
  [ -f "$SRC/dist/index.js" ] || { echo "source absente : $SRC"; exit 1; }
  rm -rf "$DST"; cp -r "$SRC" "$DST"
  sed -i "s#^const HOME = '[^']*'#const HOME = '$H'#" "$DST/dist/index.js"
  # main.py tourne en root (mode veille CPU/GPU de la BC-250) : il doit appartenir à root, sinon l'utilisateur
  # pourrait le modifier et exécuter n'importe quoi en root. Seule l'interface (dist/) reste à l'utilisateur.
  chown -R root:root "$DST"; chmod 755 "$DST"; chmod 644 "$DST/main.py" "$DST/plugin.json" "$DST/package.json"
  chown -R "$U:$U" "$DST/dist"
  echo "PS5 Nav installé dans $DST"
fi
systemctl restart plugin_loader && echo "Decky relancé"
