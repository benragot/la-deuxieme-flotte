#!/usr/bin/env bash
# Prouve que scripts/restore-player.sh ne remet que le personnage visé (base de TEST seulement, personnages hors ligne) :
# sauvegarde, puis les deux personnages changent (kamas, niveau, objets, sorts) ; restaurer <perso> le remet à l'identique
# et <autre> garde ses changements ; idem après suppression complète de <perso>.
#   FLAVOR=temporix DB_NAME=araknemu_temporix_test ./scripts/test-restore-player.sh <perso> <autre perso>
set -euo pipefail
source "$(dirname "$0")/env.sh"
[[ "$DB_NAME" == *_test* ]] || { echo "REFUS : $DB_NAME n'est pas une base de test" >&2; exit 1; }
P="$1"; O="$2"; DIR="$(mktemp -d)"; FILE="$DIR/sauvegarde.sql.gz"; trap 'rm -rf "$DIR"' EXIT
q() { mariadb -N "$DB_NAME" -e "$1"; }
id() { q "SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = '$1'"; }
state() {   # tout ce qui compte d'un personnage, sur une ligne
    q "SELECT CONCAT_WS(' ', PLAYER_KAMAS, PLAYER_LEVEL, PLAYER_EXPERIENCE, MAP_ID,
        (SELECT GROUP_CONCAT(ITEM_TEMPLATE_ID, 'x', QUANTITY ORDER BY ITEM_ENTRY_ID) FROM PLAYER_ITEM I WHERE I.PLAYER_ID = P.PLAYER_ID),
        (SELECT GROUP_CONCAT(SPELL_ID ORDER BY SPELL_ID) FROM PLAYER_SPELL S WHERE S.PLAYER_ID = P.PLAYER_ID))
        FROM PLAYER P WHERE PLAYER_NAME = '$1'"
}
fail() { echo "ÉCHEC : $*" >&2; exit 1; }
[[ -n "$(id "$P")" && -n "$(id "$O")" ]] || fail "personnages $P et $O attendus dans $DB_NAME"

# Un objet à chacun pour que la restauration ait des lignes d'inventaire à remettre
for n in "$P" "$O"; do
    q "INSERT INTO PLAYER_ITEM (PLAYER_ID, ITEM_ENTRY_ID, ITEM_TEMPLATE_ID, ITEM_EFFECTS, QUANTITY, POSITION)
        SELECT $(id "$n"), IFNULL(MAX(ITEM_ENTRY_ID), 0) + 1, 39, '', 3, -1 FROM PLAYER_ITEM WHERE PLAYER_ID = $(id "$n")"
done
before="$(state "$P")"; others_before="$(q "SELECT COUNT(*) FROM PLAYER")"
mariadb-dump --single-transaction "$DB_NAME" | gzip > "$FILE"
q "UPDATE PLAYER SET PLAYER_KAMAS = PLAYER_KAMAS + 777, PLAYER_LEVEL = PLAYER_LEVEL + 1, MAP_ID = 7411 WHERE PLAYER_NAME IN ('$P', '$O');
   UPDATE PLAYER_ITEM SET QUANTITY = 99 WHERE PLAYER_ID IN ($(id "$P"), $(id "$O"));
   DELETE FROM PLAYER_SPELL WHERE PLAYER_ID = $(id "$P") LIMIT 2"
changed="$(state "$O")"
[[ "$(state "$P")" != "$before" ]] || fail "la modification n'a rien changé"

"$ROOT/scripts/restore-player.sh" "$DB_NAME" "$FILE" "$P"
[[ "$(state "$P")" == "$before" ]] || fail "$P : « $(state "$P") » au lieu de « $before »"
[[ "$(state "$O")" == "$changed" ]] || fail "$O a bougé : « $(state "$O") » au lieu de « $changed »"

echo "=== Après suppression complète de $P"
pid="$(id "$P")"
q "DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = $pid; DELETE FROM PLAYER_SPELL WHERE PLAYER_ID = $pid; DELETE FROM PLAYER WHERE PLAYER_ID = $pid"
"$ROOT/scripts/restore-player.sh" "$DB_NAME" "$FILE" "$P"
[[ "$(state "$P")" == "$before" && "$(state "$O")" == "$changed" && "$(q "SELECT COUNT(*) FROM PLAYER")" == "$others_before" ]] \
    || fail "après suppression : $(state "$P") / $(state "$O")"
[[ -z "$(q "SHOW DATABASES LIKE '${DB_NAME}_restore'" 2>/dev/null)" ]] || fail "base temporaire restée"
q "DELETE FROM PLAYER_ITEM WHERE ITEM_TEMPLATE_ID = 39 AND PLAYER_ID IN ($(id "$P"), $(id "$O"))"
echo "OK : $P restauré seul ($before), $O inchangé ($changed)"
