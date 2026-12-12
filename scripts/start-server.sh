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

# Rates et options moteur : déjà chargés par env.sh depuis flavors/$FLAVOR/flavor.env
export RATE_XP="${RATE_XP:-1.0}" RATE_DROP="${RATE_DROP:-1.0}" RATE_PODS="${RATE_PODS:-1.0}"
export RATE_QUEST_XP="${RATE_QUEST_XP:-1.0}"
export DB_NAME CRITICAL_FAILURE="${CRITICAL_FAILURE:-true}" RESTORE_LIFE="${RESTORE_LIFE:-false}"
export RESTORE_LIFE_DEAD="${RESTORE_LIFE_DEAD:-false}" WEAPON_AREA_ATTENUATION="${WEAPON_AREA_ATTENUATION:-true}"
export DIALOG_CONDITIONS="${DIALOG_CONDITIONS:-false}"
export FRUIT_ITEM_TYPE="${FRUIT_ITEM_TYPE:-0}" SPELL_DOWNGRADE="${SPELL_DOWNGRADE:-false}"
export ITEM_USE_CONDITIONS="${ITEM_USE_CONDITIONS:-false}" RESOURCE_SELL_RATE="${RESOURCE_SELL_RATE:--1}"
export RESPAWN_SPEED="${RESPAWN_SPEED:-1}" MAX_RESISTANCE="${MAX_RESISTANCE:-0}" ZAAPS="${ZAAPS:-false}"
export EQUIPMENT_DROP="${EQUIPMENT_DROP:-0}" DOFUS_DROP="${DOFUS_DROP:-0}" DOFUS_DROP_MIN_LEVEL="${DOFUS_DROP_MIN_LEVEL:-30}"
export RADIANT_CHANCE="${RADIANT_CHANCE:-0}" DOFUS_LINKED="${DOFUS_LINKED:-false}" CRUSHER="${CRUSHER:-false}"
export INFINITY_SHIELD_ITEM="${INFINITY_SHIELD_ITEM:-0}"
echo "Flavor : $FLAVOR ($FLAVOR_TITLE) | base $DB_NAME"
echo "Rates : XP x$RATE_XP | drop x$RATE_DROP | pods x$RATE_PODS | échecs critiques : $CRITICAL_FAILURE | vie restaurée : $RESTORE_LIFE (morts : $RESTORE_LIFE_DEAD) | conditions PNJ : $DIALOG_CONDITIONS | armes dégressives : $WEAPON_AREA_ATTENUATION"

cd "$SERVER"   # config.ini, scripts/ai et logs/ sont résolus depuis ce dossier
exec java ${JAVA_MEMORY:--Xms512m -Xmx1g} $LOG_CONF -jar "$JAR"
