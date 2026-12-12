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

# Migration (temporix, 12/12) : réapparition en dur -> réglage du jeu actif. Même valeur par défaut.
if grep -qE '^activity\.monsters\.respawnSpeedFactor = 1[[:space:]]*$' "$CONF"; then
    sed -i '' -E 's/^(activity\.monsters\.respawnSpeedFactor) = 1[[:space:]]*$/\1 = ${RESPAWN_SPEED:-1}/' "$CONF"
    echo "config.ini : activity.monsters.respawnSpeedFactor -> \${RESPAWN_SPEED:-1}"
fi

# Clés manquantes : insérées à la fin de LEUR section ([realm], [game]…) ; une clé ajoutée par une ancienne
# version de ce script en fin de fichier (donc dans la mauvaise section, ignorée par Araknemu) y est déplacée.
python3 -I - "$CONF" "$EXAMPLE" <<'PY'
import re, sys
conf_path, example_path = sys.argv[1], sys.argv[2]
KEY = re.compile(r"^\s*([A-Za-z0-9_.]+)\s*=")

def sections(lines):
    cur, out = "", {}
    for i, line in enumerate(lines):
        m = re.match(r"^\s*\[([^]]+)\]", line)
        if m:
            cur = m.group(1)
            continue
        k = KEY.match(line)
        if k:
            out.setdefault(k.group(1), (cur, i))
    return out

example = open(example_path, encoding="utf-8").read().splitlines()
lines = open(conf_path, encoding="utf-8").read().splitlines()
wanted = {k: (sec, example[i]) for k, (sec, i) in sections(example).items()}
changed = False
for key, (sec, line) in wanted.items():
    have = sections(lines)
    if key in have and have[key][0] == sec:
        continue
    if key in have:
        line = lines.pop(have[key][1])  # garde la valeur locale
        print(f"config.ini : clé déplacée dans [{sec}] : {key}")
    else:
        print(f"config.ini : clé ajoutée dans [{sec}] : {key}")
    # fin de la section : avant l'en-tête suivant, après sa dernière ligne non vide
    start = next((i for i, l in enumerate(lines) if re.match(rf"^\s*\[{re.escape(sec)}\]", l)), None)
    if start is None:
        lines += ["", f"[{sec}]", line]
    else:
        end = next((i for i in range(start + 1, len(lines)) if re.match(r"^\s*\[", lines[i])), len(lines))
        while end > start + 1 and not lines[end - 1].strip():
            end -= 1
        lines.insert(end, line)
    changed = True
if changed:
    open(conf_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
PY
