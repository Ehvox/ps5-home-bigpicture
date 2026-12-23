#!/usr/bin/env bash
# Tuile de Médias : lancer.sh PAQUET [ADRESSE]. Android est déjà prêt et figé (service bc250-android, voir android.py) : on lui demande juste l'appli.
exec env -u LD_PRELOAD -u LD_LIBRARY_PATH python3 -I -S "$(dirname "$(readlink -f "$0")")/client.py" "$@"
