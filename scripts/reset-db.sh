#!/usr/bin/env bash
# Recrée intégralement la base de la flavor active ($DB_NAME : araknemu_clean pour « dofus ») de façon reproductible :
#   1. conversion StarLoco -> build/seed-araknemu.sql (sauf --no-convert)
#   2. DROP/CREATE base + utilisateur dédié (n'affecte aucune autre base)
#   3. schéma officiel Araknemu (server/resources/db/000-init_mysql.sql)
#   4. seed converti
#   5. mods/sql/*.sql puis flavors/$FLAVOR/sql/*.sql (ordre lexical, idempotents, jamais ACCOUNT/PLAYER)
#   6. compte de test local
# --keep-players : recharge seulement les données de jeu (seed + mods/sql) dans la base existante, sans DROP :
#   comptes et personnages conservés (le seed ne fait que DELETE/INSERT sur ses propres tables de données).
set -euo pipefail
source "$(dirname "$0")/env.sh"
echo "==> Flavor $FLAVOR ($FLAVOR_TITLE) : base $DB_NAME"

SEED="${SEED:-$ROOT/build/seed-araknemu.sql}"
SCHEMA="$SERVER/resources/db/000-init_mysql.sql"
TEST_USER="${TEST_USER-test}"   # vide = aucun compte de test (serveur en ligne : scripts/server-linux.sh)
TEST_PASS="${TEST_PASS:-test}"
TEST_PERMISSIONS="${TEST_PERMISSIONS:-1}"   # 1 = ACCESS : maître de jeu (téléportation par la carte, console)

CONVERT=1; KEEP_PLAYERS=0
for arg in "$@"; do
    case "$arg" in
        --no-convert) CONVERT=0 ;;
        --keep-players) KEEP_PLAYERS=1 ;;
        *) echo "Option inconnue : $arg (--no-convert, --keep-players)" >&2; exit 2 ;;
    esac
done

if [[ $CONVERT == 1 ]]; then
    python3 -I "$ROOT/scripts/convert_starloco.py"
fi
[[ -f "$SEED" ]] || { echo "Seed absent : $SEED" >&2; exit 1; }

if [[ $KEEP_PLAYERS == 1 ]]; then
    mariadb -N "$DB_NAME" -e "SELECT 1 FROM PLAYER LIMIT 1" >/dev/null \
        || { echo "Base $DB_NAME absente : lancer sans --keep-players" >&2; exit 1; }
    if grep -qE '^(DROP|CREATE|ALTER|TRUNCATE)|^DELETE FROM `(ACCOUNT|PLAYER|PLAYER_ITEM|PLAYER_SPELL|PLAYER_QUEST|PLAYER_FRUIT|PLAYER_WAYPOINT|BANK|BANK_ITEM)`' "$SEED"; then
        echo "REFUS : le seed touche le schéma ou des données joueur" >&2; exit 1
    fi
fi

if [[ $KEEP_PLAYERS == 0 ]]; then

echo "==> (Re)création de la base $DB_NAME et de l'utilisateur $DB_USER"
mariadb <<SQL
DROP DATABASE IF EXISTS \`$DB_NAME\`;
CREATE DATABASE \`$DB_NAME\` CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci;
CREATE USER IF NOT EXISTS '$DB_USER'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD';
CREATE USER IF NOT EXISTS '$DB_USER'@'localhost' IDENTIFIED BY '$DB_PASSWORD';
ALTER USER '$DB_USER'@'127.0.0.1' IDENTIFIED BY '$DB_PASSWORD';
ALTER USER '$DB_USER'@'localhost' IDENTIFIED BY '$DB_PASSWORD';
GRANT ALL PRIVILEGES ON \`$DB_NAME\`.* TO '$DB_USER'@'127.0.0.1';
GRANT ALL PRIVILEGES ON \`$DB_NAME\`.* TO '$DB_USER'@'localhost';
FLUSH PRIVILEGES;
SQL

echo "==> Schéma Araknemu"
mariadb "$DB_NAME" < "$SCHEMA"
fi

echo "==> Seed StarLoco converti"
mariadb --default-character-set=utf8mb4 "$DB_NAME" < "$SEED"

shopt -s nullglob
# Calque commun (mods/sql) puis calque de la flavor active (flavors/$FLAVOR/sql), chacun en ordre lexical.
for mod in "$ROOT"/mods/sql/*.sql "$FLAVOR_DIR"/sql/*.sql; do
    # PLAYER_RACE = données de jeu des classes (départ, statue) : seule table PLAYER* permise.
    if sed 's/PLAYER_RACE//g' "$mod" | grep -qiE '\b(ACCOUNT|PLAYER[A-Z_]*)\b'; then
        echo "REFUS: $mod touche ACCOUNT/PLAYER*" >&2; exit 1
    fi
    echo "==> Mod SQL ${mod#"$ROOT/"}"
    mariadb --default-character-set=utf8mb4 "$DB_NAME" < "$mod"
done

echo "==> Mise à niveau (tables et état des quêtes)"
"$ROOT/scripts/migrate-db.sh"

mariadb "$DB_NAME" -e "ALTER TABLE maps COMMENT = '$(data_sources_id)'"   # lu par warn_old_data (env.sh) au lancement

if [[ $KEEP_PLAYERS == 0 && -n "$TEST_USER" ]]; then
echo "==> Compte de test '$TEST_USER'"
mariadb "$DB_NAME" <<SQL
INSERT INTO ACCOUNT (USERNAME, PASSWORD, PSEUDO, PERMISSIONS, QUESTION, ANSWER)
VALUES ('$TEST_USER', '$TEST_PASS', 'Testeur', $TEST_PERMISSIONS, 'DELETE?', 'DELETE');
SQL
fi

echo "==> Comptage exact"
for t in $(mariadb -N "$DB_NAME" -e "SHOW TABLES"); do
    printf '%-24s %s\n' "$t" "$(mariadb -N "$DB_NAME" -e "SELECT COUNT(*) FROM \`$t\`")"
done
if [[ $KEEP_PLAYERS == 1 ]]; then
    echo "OK : données de jeu rechargées dans $DB_NAME (comptes et personnages conservés)"
else
    echo "OK : base $DB_NAME prête${TEST_USER:+ (compte $TEST_USER / $TEST_PASS)}"
fi
