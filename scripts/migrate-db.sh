#!/usr/bin/env bash
# Met à niveau la base de la flavor active, sans rien effacer d'autre que ce qui est converti. Idempotent, serveur ARRÊTÉ.
# Appelé par start-server.sh et reset-db.sh (une base créée avant une nouveauté n'est jamais recréée : les personnages restent).
#   1. tables des quêtes (PLAYER_QUEST = état par personnage, QUEST_TEMPLATE = définitions, remplies par build_flavor.py)
#   1b. PLAYER_FRUIT (dernier Fruit d'Écho mangé, 5/12) ; flotte : fruits devenus consommables (type 42), ceux
#       encore portés dans un emplacement de Dofus reviennent dans l'inventaire (sinon refusés au chargement)
#   2. flotte : anciens objets « Mission … » / « Mission accomplie … » (2/12) -> PLAYER_QUEST, puis objets supprimés ;
#      seulement une fois les nouvelles définitions chargées (make reload-data), sinon les anciens dialogues les cherchent
set -euo pipefail
source "$(dirname "$0")/env.sh"

mariadb "$DB_NAME" <<'SQL'
CREATE TABLE IF NOT EXISTS PLAYER_QUEST (PLAYER_ID INTEGER, QUEST_ID INTEGER, FINISHED BOOLEAN, PRIMARY KEY (PLAYER_ID, QUEST_ID));
CREATE TABLE IF NOT EXISTS PLAYER_FRUIT (PLAYER_ID INTEGER PRIMARY KEY, ITEM_TEMPLATE_ID INTEGER, ITEM_EFFECTS TEXT);
CREATE TABLE IF NOT EXISTS QUEST_TEMPLATE (QUEST_ID INTEGER PRIMARY KEY, STEP_ID INTEGER, DIALOG_ID INTEGER, OBJECTIVES VARCHAR(255));
SQL

if [[ "$FLAVOR" == flotte ]]; then
    # Le client à jour ne connaît plus les objets « Mission » : un personnage qui en a un serait déconnecté par le client.
    if [[ "$(mariadb -N "$DB_NAME" -e "SELECT COUNT(*) FROM QUEST_TEMPLATE")" == 0 ]]; then
        echo "ERREUR : données de jeu trop anciennes (quêtes absentes). Lance d'abord : FLAVOR=flotte make reload-data (personnages conservés)" >&2
        exit 1
    fi
    mariadb "$DB_NAME" <<'SQL'
UPDATE PLAYER_ITEM P JOIN ITEM_TEMPLATE T ON T.ITEM_TEMPLATE_ID = P.ITEM_TEMPLATE_ID
    SET P.POSITION = -1 WHERE T.ITEM_TYPE = 42 AND P.POSITION BETWEEN 0 AND 34;
SQL
    mariadb "$DB_NAME" <<'SQL'
START TRANSACTION;
CREATE TEMPORARY TABLE OLD_QUEST_ITEM (ITEM_ID INTEGER PRIMARY KEY, QUEST_ID INTEGER, FINISHED BOOLEAN);
INSERT INTO OLD_QUEST_ITEM VALUES (50043, 1001, 0), (50044, 1001, 1), (50045, 1002, 0), (50046, 1002, 1),
                                  (50143, 1101, 0), (50144, 1101, 1), (50145, 1102, 0), (50146, 1102, 1);
DELETE FROM OLD_QUEST_ITEM WHERE QUEST_ID NOT IN (SELECT QUEST_ID FROM QUEST_TEMPLATE);
INSERT INTO PLAYER_QUEST (PLAYER_ID, QUEST_ID, FINISHED)
    SELECT P.PLAYER_ID, O.QUEST_ID, MAX(O.FINISHED) FROM PLAYER_ITEM P JOIN OLD_QUEST_ITEM O ON O.ITEM_ID = P.ITEM_TEMPLATE_ID
    GROUP BY P.PLAYER_ID, O.QUEST_ID
    ON DUPLICATE KEY UPDATE FINISHED = GREATEST(PLAYER_QUEST.FINISHED, VALUES(FINISHED));
DELETE P FROM PLAYER_ITEM P JOIN OLD_QUEST_ITEM O ON O.ITEM_ID = P.ITEM_TEMPLATE_ID;
DELETE B FROM BANK_ITEM B JOIN OLD_QUEST_ITEM O ON O.ITEM_ID = B.ITEM_TEMPLATE_ID;
COMMIT;
SQL
fi
