#!/usr/bin/env bash
# Vérifie qu'une sauvegarde du serveur en ligne (rapatriée par `deploy-server.sh rapatrier`) se recharge : chargée dans une base
# de TEST jetable de ce Mac, comptes et personnages comptés, base supprimée. Ne touche à aucune base de jeu.
#   ./scripts/check-backup.sh backups/online/araknemu_temporix-20261215-050000.sql.gz
set -euo pipefail
FILE="${1:-}"; DB=araknemu_backupcheck_test
[[ -f "$FILE" ]] || { sed -n '2,4p' "$0"; exit 2; }
trap 'mariadb -e "DROP DATABASE IF EXISTS $DB"' EXIT
mariadb -e "DROP DATABASE IF EXISTS $DB; CREATE DATABASE $DB"
gzip -dc "$FILE" | mariadb "$DB"
mariadb -t "$DB" -e "SELECT (SELECT COUNT(*) FROM ACCOUNT WHERE USERNAME <> 'maitre-du-jeu') comptes,
    (SELECT COUNT(*) FROM PLAYER P JOIN ACCOUNT A USING (ACCOUNT_ID) WHERE USERNAME <> 'maitre-du-jeu') personnages,
    (SELECT IFNULL(MAX(PLAYER_LEVEL), 0) FROM PLAYER) niveau_max, (SELECT COUNT(*) FROM PLAYER_ITEM) objets,
    (SELECT COUNT(*) FROM ITEM_TEMPLATE) modeles_objets"
[[ "$(mariadb -N "$DB" -e "SELECT COUNT(*) FROM ITEM_TEMPLATE")" -gt 0 ]] || { echo "ÉCHEC : sauvegarde sans données de jeu" >&2; exit 1; }
echo "OK : $(basename "$FILE") se recharge"
