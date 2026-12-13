#!/usr/bin/env bash
# Smoke-test de boot : démarre le serveur en arrière-plan, attend 4444+5555, vérifie l'absence d'erreur.
# Usage : ./scripts/smoke-boot.sh [--keep]   (--keep laisse le serveur tourner)
set -uo pipefail
source "$(dirname "$0")/env.sh"
LOG="$ROOT/logs/server-smoke.log"
mkdir -p "$ROOT/logs"
if lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1 || lsof -nP -iTCP:4444 -sTCP:LISTEN >/dev/null 2>&1; then
    echo "ÉCHEC : 4444 ou 5555 déjà occupé (serveur déjà lancé ?)"; exit 1
fi
"$ROOT/scripts/start-server.sh" > "$LOG" 2>&1 &
PID=$!
ready=0
for i in $(seq 1 300); do
    if lsof -nP -iTCP:4444 -sTCP:LISTEN >/dev/null 2>&1 && lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1 \
       && grep -q "Game server .* started\|Araknemu started\|started in" "$LOG"; then
        ready=1; break
    fi
    kill -0 $PID 2>/dev/null || { echo "ÉCHEC : le serveur s'est arrêté"; grep -v "^\s*at " "$LOG" | tail -20; exit 1; }
    if grep -qE "Exception in thread|FATAL" "$LOG"; then
        echo "ÉCHEC : erreur fatale au démarrage"; grep -v "^\s*at " "$LOG" | tail -20; pkill -P $PID; kill $PID; exit 1
    fi
    sleep 1
done
[[ $ready == 1 ]] || { echo "ÉCHEC : serveur pas prêt après 300 s"; grep -v "^\s*at " "$LOG" | tail -20; kill $PID; exit 1; }
sleep 8  # laisse le temps aux spawns de groupes (listeners post-boot)
echo "Boot en ${i}s"
grep -E "INFO .*(loaded|load |started|Starting)" "$LOG" | sed 's/^[0-9-]* [0-9:,]* //'
lsof -nP -iTCP -sTCP:LISTEN | awk '/:4444|:5555/{print "LISTEN", $9}'
if grep -E " (ERROR|FATAL) |Exception" "$LOG"; then echo "ÉCHEC : erreurs dans $LOG"; kill $PID; exit 1; fi
echo "OK : aucune erreur au démarrage"
if [[ "${1:-}" != "--keep" ]]; then kill $PID; wait $PID 2>/dev/null; echo "Serveur arrêté"; else echo "Serveur laissé actif (PID java : $(pgrep -f jar-with-dependencies))"; fi
