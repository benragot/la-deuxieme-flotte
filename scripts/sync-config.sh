#!/usr/bin/env bash
# Ajoute à server/config.ini les clés de server/config.ini.example qui y manquent (jamais d'écrasement).
# Appelé par start-server.sh : une nouvelle clé de mod arrive chez l'humain sans édition manuelle.
# Usage : sync-config.sh [config.ini [config.ini.example]]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CONF="${1:-$ROOT/server/config.ini}"
EXAMPLE="${2:-$ROOT/server/config.ini.example}"
[[ -f "$CONF" && -f "$EXAMPLE" ]] || exit 0

# Migration (flavors, 29/11) : nom de base en dur -> base de la flavor active. Même valeur par défaut.
if grep -qE '^(realm|game)\.dbname = araknemu_clean[[:space:]]*$' "$CONF"; then
    sed -i '' -E 's/^(realm|game)\.dbname = araknemu_clean[[:space:]]*$/\1.dbname = ${DB_NAME:-araknemu_clean}/' "$CONF"
    echo "config.ini : realm/game.dbname -> \${DB_NAME:-araknemu_clean} (base de la flavor active)"
fi

while IFS= read -r line; do
    key="${line%%=*}"; key="${key%"${key##*[![:space:]]}"}"
    grep -qE "^[[:space:]]*${key//./\\.}[[:space:]]*=" "$CONF" && continue
    [[ -n "$(tail -c1 "$CONF")" ]] && printf '\n' >> "$CONF"
    printf '%s\n' "$line" >> "$CONF"
    echo "config.ini : clé ajoutée : $key"
done < <(grep -E '^[A-Za-z0-9_.]+[[:space:]]*=' "$EXAMPLE")
