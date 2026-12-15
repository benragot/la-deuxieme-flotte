#!/usr/bin/env bash
# Remet UN personnage tel qu'il était dans une sauvegarde (mariadb-dump gzippé), sans toucher aux autres : la sauvegarde est
# chargée dans la base temporaire <base>_restore, les lignes du personnage (toute table avec PLAYER_ID, sauf l'historique des
# connexions) remplacent les siennes en une transaction, puis la base temporaire est supprimée. Banque (par compte) : non restaurée.
#   ./scripts/restore-player.sh <base> <sauvegarde.sql.gz> <personnage>
# Appelé par server-linux.sh restaurer-perso (personnage hors ligne, sauvegarde de l'état actuel faite avant) ; testé par
# scripts/test-restore-player.sh. Le serveur garde en mémoire un personnage connecté : il doit être hors ligne.
set -euo pipefail
die() { echo "ERREUR : $*" >&2; exit 1; }
DB="$1"; FILE="$2"; NAME="$3"; TMP="${DB}_restore"
[[ "$DB" =~ ^[a-z0-9_]+$ && -f "$FILE" && "$NAME" =~ ^[A-Za-z-]+$ ]] || die "usage : $0 <base> <sauvegarde.sql.gz> <personnage>"
sql() { mariadb -N "$1" -e "$2"; }
trap 'mariadb -e "DROP DATABASE IF EXISTS \`$TMP\`"' EXIT
mariadb -e "DROP DATABASE IF EXISTS \`$TMP\`; CREATE DATABASE \`$TMP\`"
gzip -dc "$FILE" | mariadb "$TMP"

read -r id account <<<"$(sql "$TMP" "SELECT PLAYER_ID, ACCOUNT_ID FROM PLAYER WHERE PLAYER_NAME = '$NAME'")" || true
[[ -n "${id:-}" ]] || die "$NAME absent de cette sauvegarde"
[[ -n "$(sql "$DB" "SELECT 1 FROM ACCOUNT WHERE ACCOUNT_ID = $account")" ]] || die "le compte de $NAME n'existe plus"
other="$(sql "$DB" "SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = '$NAME' AND PLAYER_ID <> $id")"
[[ -z "$other" ]] || die "le nom $NAME est pris par un autre personnage"

script="START TRANSACTION;"
for t in $(sql "$DB" "SELECT TABLE_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = '$DB' AND COLUMN_NAME = 'PLAYER_ID'
        AND TABLE_NAME <> 'CONNECTION_LOG' ORDER BY TABLE_NAME = 'PLAYER' DESC"); do
    script+=" DELETE FROM \`$DB\`.\`$t\` WHERE PLAYER_ID = $id;"
    # Table absente d'une sauvegarde plus ancienne (ajoutée par migrate-db.sh) : le personnage n'y avait rien
    if [[ -n "$(sql "$TMP" "SHOW TABLES LIKE '$t'")" ]]; then
        script+=" INSERT INTO \`$DB\`.\`$t\` SELECT * FROM \`$TMP\`.\`$t\` WHERE PLAYER_ID = $id;"
    fi
done
mariadb "$DB" -e "$script COMMIT;"
echo "$NAME remis comme dans $(basename "$FILE") : niveau $(sql "$DB" "SELECT PLAYER_LEVEL FROM PLAYER WHERE PLAYER_ID = $id"), $(sql "$DB" "SELECT COUNT(*) FROM PLAYER_ITEM WHERE PLAYER_ID = $id") objet(s)"
