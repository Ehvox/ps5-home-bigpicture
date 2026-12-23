#!/usr/bin/env bash
# Ouvre un service de Médias dans Chrome : fenêtre invisible (écran de lancement PS5 derrière) jusqu'à ce que la page soit dessinée.
exec python3 "$(dirname "$(readlink -f "$0")")/fenetre.py" /usr/bin/flatpak "$@"
