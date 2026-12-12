#!/usr/bin/env bash
# Instance de test isolée du serveur (agents) : ne touche ni au serveur de l'humain (4444/5555) ni à sa config.
#   FLAVOR=temporix DB_NAME=araknemu_temporix_test ./scripts/test-server.sh start 14444   # jeu sur 15555 (realm + 1111)
#   FLAVOR=temporix DB_NAME=araknemu_temporix_test ./scripts/test-server.sh stop 14444
# Lancer d'abord ./scripts/build.sh ; base : SEED=<checkout principal>/build/seed-araknemu.sql ./scripts/reset-db.sh --no-convert
# Puis les scripts protocole avec REALM_PORT=14444 GAME_PORT=15555 DB_NAME=… FLAVOR=…
# Logs : logs/test-<port>/server.log, logs/test-<port>/logs/ (paquets : network-debug.log).
set -euo pipefail
source "$(dirname "$0")/env.sh"
CMD="${1:-}"; PORT="${2:-14444}"; GAME=$((PORT + 1111)); DIR="$ROOT/logs/test-$PORT"; PIDFILE="$DIR/pid"
case "$DB_NAME" in araknemu_clean|araknemu_flotte|araknemu_temporix|araknemu) echo "REFUS : $DB_NAME est une base de jeu (définir DB_NAME=…_test)" >&2; exit 1;; esac
[[ "$PORT" != 4444 && "$PORT" != 5555 && "$GAME" != 5555 ]] || { echo "REFUS : ports du serveur de l'humain" >&2; exit 1; }
case "$CMD" in
start)
    JAR="$(ls -1t "$SERVER"/target/araknemu-*-jar-with-dependencies.jar | head -1)"
    ! lsof -nP -iTCP:"$PORT" -sTCP:LISTEN >/dev/null 2>&1 || { echo "Port $PORT déjà occupé" >&2; exit 1; }
    mkdir -p "$DIR/logs"
    # Variables lues par config.ini (${VAR:-défaut}) : toutes celles de flavor.env
    # (déjà définies par env.sh mais pas exportées : `set -a` ne suffit pas)
    for var in $(sed -n -E 's/^: "\$\{([A-Z_]+):=.*/\1/p' "$FLAVOR_DIR/flavor.env"); do export "$var"; done
    sed -E "s/^(server\.port = )4444/\1$PORT/; s/^(server\.port = )5555/\1$GAME/; s#^(fight\.ai\.scripts\.path = ).*#\1$SERVER/scripts/ai#; s#(= )scripts/commands#\1$SERVER/scripts/commands#" \
        "$SERVER/config.ini.example" > "$DIR/config.ini"
    "$ROOT/scripts/migrate-db.sh"
    cd "$DIR"
    nohup java -Xms256m -Xmx1g -Dlog4j2.configurationFile="$ROOT/scripts/log4j2-debug.xml" -jar "$JAR" > server.log 2>&1 &
    echo $! > "$PIDFILE"
    for i in $(seq 1 120); do
        if lsof -nP -iTCP:"$GAME" -sTCP:LISTEN >/dev/null 2>&1 && grep -q "Araknemu started" server.log; then
            echo "Serveur de test prêt (${i}s) : REALM_PORT=$PORT GAME_PORT=$GAME base $DB_NAME, PID $(cat "$PIDFILE"), logs $DIR"; exit 0; fi
        kill -0 "$(cat "$PIDFILE")" 2>/dev/null || { echo "ÉCHEC du démarrage" >&2; grep -v "^\s*at " server.log | tail -20 >&2; exit 1; }
        sleep 1
    done
    echo "ÉCHEC : délai dépassé" >&2; exit 1 ;;
stop)
    [[ -f "$PIDFILE" ]] && kill "$(cat "$PIDFILE")" 2>/dev/null && echo "Arrêté" || echo "Aucune instance sur $PORT"
    rm -f "$PIDFILE" ;;
*) echo "usage : $0 start|stop [port realm]" >&2; exit 2 ;;
esac
