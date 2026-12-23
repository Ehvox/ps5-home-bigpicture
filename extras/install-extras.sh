#!/usr/bin/env bash
# Onglet Médias (liste des services, icônes, modèles de manette) et barre lumineuse de la manette. Sans sudo.
#   bash extras/install-extras.sh            -> installe / met à jour, puis reconstruit le thème (fermer Chrome avant)
#   bash extras/install-extras.sh --revert   -> retire la lumière, les modèles de manette et le dossier medias/
set -euo pipefail
H="$(cd "$(dirname "$0")/.." && pwd)"; U="$HOME/.config/systemd/user"; N=bc250-ps5led.service; A="$HOME/.local/share/bc250-androidtv"
if [ "${1:-}" = "--revert" ]; then
  systemctl --user disable --now "$N" 2>/dev/null || true; rm -f "$U/$N"; systemctl --user daemon-reload
  rm -f "$HOME"/.local/share/Steam/controller_base/templates/controller_ps5_medias_{tv,web,android}.vdf; rm -rf "$H/medias"
else
  python3 -I "$H/ps5-medias.py"; python3 -I "$H/ps5-manette.py"
  mkdir -p "$A"; cp "$H"/android/{site.sh,fenetre.py,xfen.py} "$A/"; chmod +x "$A/site.sh"      # ouverture des sites, fenêtre cachée tant que rien n'est dessiné
  mkdir -p "$U"
  printf '%s\n' '[Unit]' 'Description=Barre lumineuse de la manette (thème PS5 Home)' '' '[Service]' "ExecStart=/usr/bin/python3 -I \"$H/ps5-led.py\"" \
    'Restart=on-failure' 'RestartSec=5' 'MemoryMax=64M' '' '[Install]' 'WantedBy=default.target' > "$U/$N"
  systemctl --user daemon-reload; systemctl --user enable "$N"; systemctl --user restart "$N"
fi
python3 -I "$H/ps5-theme-build.py"
