#!/usr/bin/env bash
# Démarre Araknemu au premier plan. --debug : logs réseau (Recv/Send) en DEBUG.
set -euo pipefail
source "$(dirname "$0")/env.sh"

LOG_CONF=""
if [[ "${1:-}" == "--debug" ]]; then
    LOG_CONF="-Dlog4j2.configurationFile=$ROOT/scripts/log4j2-debug.xml"
    echo "Mode debug : paquets réseau loggés dans server/logs/network-debug.log"
fi

JAR="$(ls -1t "$SERVER"/target/araknemu-*-jar-with-dependencies.jar 2>/dev/null | head -1 || true)"
[[ -n "$JAR" ]] || { echo "JAR absent : lance ./scripts/build.sh" >&2; exit 1; }
[[ -f "$SERVER/config.ini" ]] || { echo "server/config.ini absent : cp server/config.ini.example server/config.ini" >&2; exit 1; }

"$ROOT/scripts/sync-config.sh" "$SERVER/config.ini" "$SERVER/config.ini.example"

if lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1 || lsof -nP -iTCP:4444 -sTCP:LISTEN >/dev/null 2>&1; then
    echo "Ports 4444/5555 déjà occupés : un serveur tourne déjà (pkill -f jar-with-dependencies pour l'arrêter)" >&2
    exit 1
fi

"$ROOT/scripts/migrate-db.sh"

# Rates et options moteur : flavors/$FLAVOR/flavor.env + mods/server/mods.env (chargés par env.sh)
export_server_options
echo "Flavor : $FLAVOR ($FLAVOR_TITLE) | base $DB_NAME"
echo "Rates :$SERVER_OPTIONS"

cd "$SERVER"   # config.ini, scripts/ai et logs/ sont résolus depuis ce dossier
exec java ${JAVA_MEMORY:--Xms512m -Xmx1g} $LOG_CONF -jar "$JAR"
