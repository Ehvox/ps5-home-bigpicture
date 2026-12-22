#!/usr/bin/env bash
# Ouvre UNE appli Android TV en plein écran (tuiles de Médias) : lancer.sh PAQUET [ADRESSE]. Android démarre caché dessous et s'arrête avec elle.
# Quand on sort de l'appli (○), tout se ferme et on revient à l'accueil PS5 : l'accueil d'Android n'est jamais montré.
D=$(dirname "$(readlink -f "$0")")
R="timeout 10 python3 -I $D/reglage.py"
if [ "${1:-}" = dedans ]; then
    P=$2; U=${3:-}; ACCUEILS='org.lineageos.tv.launcher com.google.android.tungsten.setupwraith'      # 2e : assistant Google pas terminé, il sert alors d'accueil
    for _ in $(seq 30); do [ -e "$D/.taille" ] && break; sleep .1; done   # l'image doit être en 1080p avant qu'Android ne démarre
    waydroid session start & S=$!
    for _ in $(seq 180); do [ "$($R prop sys.boot_completed 2>/dev/null)" = 'sys.boot_completed = 1' ] && break; kill -0 $S 2>/dev/null || exit 1; sleep .5; done
    $R ouvrir "$P" ${U:+"$U"}; echo "appli lancée : $P $(date +%T)"
    # premier plan = oom_score_adj 0. Accueil Android au premier plan après l'appli = on en est sorti, même si l'appli garde un service (Spotify reste à 100).
    plan() { local p; p=$(pgrep -f "^$1( |\$)" | head -1); [ -n "$p" ] && cat /proc/$p/oom_score_adj 2>/dev/null || echo 999; }
    devant() { local h; for h in $ACCUEILS; do [ "$(plan "$h")" = 0 ] && return 0; done; return 1; }
    vu=0; n=0; i=0
    while kill -0 $S 2>/dev/null; do
        a=$(plan "$P"); [ "$a" = 0 ] && vu=1
        if [ $vu = 1 ] && [ "$a" != 0 ] && devant; then n=$((n+1)); else n=0; fi
        [ $n -ge 2 ] && { echo "sortie de l'appli $(date +%T)"; kill $PPID; exit; }
        i=$((i+1)); [ $((i%30)) = 0 ] && python3 "$D/applis.py" >/dev/null      # appli installée ou retirée : sa tuile suit (Steam peut nous tuer sans prévenir)
        sleep .15
    done
    exit
fi
exec > "$D/journal.txt" 2>&1
echo "début $(date +%T)"
unset LD_PRELOAD LD_LIBRARY_PATH WAYLAND_DISPLAY
fin() { trap - EXIT TERM INT; kill $C $B 2>/dev/null; timeout 20 waydroid session stop; python3 "$D/applis.py"; echo "fin $(date +%T)"; }
trap fin EXIT TERM INT
rm -f "$D/.taille"
python3 "$D/retour.py" & B=$!
cage -- "$0" dedans "$@" & C=$!
for _ in $(seq 30); do W=$(xwininfo -root -tree 2>/dev/null | awk '/1024x768/ { print $1; exit }'); [ -n "$W" ] && break; sleep .1; done
[ -n "$W" ] && xdotool windowsize "$W" 1920 1080; sleep .2; touch "$D/.taille"
wait $C
