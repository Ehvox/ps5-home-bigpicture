#!/bin/sh
# Pendant GTA VI : android.py se remplace par cette boucle (~2 Mo au lieu de 30) et revient 20 à 30 s après la fin de Kyty.
n=0
while [ $n -lt 3 ]; do
  sleep 10
  if pgrep -x kyty_emulator >/dev/null || pgrep -if 'SteamLaunch.*kyty' >/dev/null; then n=0; else n=$((n+1)); fi
done
echo "$(date +%T) GTA VI terminé"
exec python3 "$(dirname "$0")/android.py"
