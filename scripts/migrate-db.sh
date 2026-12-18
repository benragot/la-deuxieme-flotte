#!/usr/bin/env bash
# Met à niveau la base de la flavor active, sans rien effacer d'autre que ce qui est converti. Idempotent, serveur ARRÊTÉ.
# Appelé par start-server.sh et reset-db.sh (une base créée avant une nouveauté n'est jamais recréée : les personnages restent).
#   1. tables des quêtes (PLAYER_QUEST = état par personnage, QUEST_TEMPLATE = étapes, remplies par build_flavor.py et
#      mods/sql/050-starloco-quests.sql)
#   1b. PLAYER_FRUIT (dernier Fruit d'Écho mangé, 5/12) ; flotte : fruits devenus consommables (type 42), ceux
#       encore portés dans un emplacement de Dofus reviennent dans l'inventaire (sinon refusés au chargement)
#   1b'. PLAYER_WAYPOINT (zaaps découverts par personnage, TemporiX)
#   1b''. PA / PM en trop venus de StarLoco (Minotot, Sulik, Cape du Petit Chapon Rouge, 14/12) retirés du modèle et des exemplaires
#   1c. flotte : +1 PA ajouté aux amulettes (îles 2-8) et +1 PM aux bottes (îles 3-8) déjà possédées ; dégâts
#       des armes possédées alignés sur le modèle (armes feu renforcées le 5/12) ; fruits élémentaires déjà possédés :
#       effet d'élément (700) ajouté, sinon le client n'affiche aucun effet
#   2. flotte : anciens objets « Mission … » / « Mission accomplie … » (2/12) -> PLAYER_QUEST, puis objets supprimés ;
#      seulement une fois les nouvelles définitions chargées (make reload-data), sinon les anciens dialogues les cherchent
set -euo pipefail
source "$(dirname "$0")/env.sh"

mariadb "$DB_NAME" <<'SQL'
CREATE TABLE IF NOT EXISTS PLAYER_QUEST (PLAYER_ID INTEGER, QUEST_ID INTEGER, FINISHED BOOLEAN, PRIMARY KEY (PLAYER_ID, QUEST_ID));
CREATE TABLE IF NOT EXISTS PLAYER_FRUIT (PLAYER_ID INTEGER PRIMARY KEY, ITEM_TEMPLATE_ID INTEGER, ITEM_EFFECTS TEXT);
CREATE TABLE IF NOT EXISTS PLAYER_WAYPOINT (PLAYER_ID INTEGER, MAP_ID INTEGER, PRIMARY KEY (PLAYER_ID, MAP_ID));
-- Quêtes à étapes (18/12) : une ligne par étape et ses récompenses ; étape en cours et objectifs faits par personnage.
-- Même mise à niveau dans mods/sql/050-starloco-quests.sql (appliqué avant ce script par reset-db.sh).
CREATE TABLE IF NOT EXISTS QUEST_TEMPLATE (QUEST_ID INTEGER, STEP_ID INTEGER, DIALOG_ID INTEGER, OBJECTIVES TEXT,
    STEP_ORDER INTEGER NOT NULL DEFAULT 0, REWARD_XP INTEGER NOT NULL DEFAULT 0, REWARD_KAMAS INTEGER NOT NULL DEFAULT 0,
    REWARD_ITEMS VARCHAR(255) NOT NULL DEFAULT '', PRIMARY KEY (QUEST_ID, STEP_ID));
ALTER TABLE QUEST_TEMPLATE MODIFY OBJECTIVES TEXT, ADD COLUMN IF NOT EXISTS STEP_ORDER INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS REWARD_XP INTEGER NOT NULL DEFAULT 0, ADD COLUMN IF NOT EXISTS REWARD_KAMAS INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS REWARD_ITEMS VARCHAR(255) NOT NULL DEFAULT '', DROP PRIMARY KEY, ADD PRIMARY KEY (QUEST_ID, STEP_ID);
ALTER TABLE PLAYER_QUEST ADD COLUMN IF NOT EXISTS STEP_ID INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS OBJECTIVES VARCHAR(255) NOT NULL DEFAULT '';
SQL

# PA / PM en trop (même liste que FAKE_ITEM_EFFECTS de convert_starloco.py). Une seule fois : le modèle encore faux sert de
# témoin et est corrigé dans la même transaction. Un exemplaire perd 1, un rayonnant (effet 7d0) perd les 2 (1 x 1,5 arrondi) ;
# les objets de test (create-character.py) gardent donc leur +1 ajouté.
mariadb "$DB_NAME" <<'SQL'
-- Collation des tables : sinon celle de la connexion suit la langue du terminal (UTF-8 -> uca1400, « Illegal mix of collations »).
SET NAMES utf8mb4 COLLATE utf8mb4_general_ci;
START TRANSACTION;
CREATE TEMPORARY TABLE FAKE_EFFECT AS
    SELECT ITEM_TEMPLATE_ID, CONCAT(',', F.EFFECT, '#1#0#0#0d0+1,') ONE, CONCAT(',', F.EFFECT, '#2#0#0#0d0+2,') TWO
    FROM ITEM_TEMPLATE T JOIN (
        SELECT 6988 ID, '6f' EFFECT UNION SELECT 8270, '6f' UNION SELECT 8272, '80' UNION SELECT 8277, '6f'
        UNION SELECT 8280, '6f' UNION SELECT 8283, '6f' UNION SELECT 8284, '6f' UNION SELECT 8366, '6f'
    ) F ON F.ID = T.ITEM_TEMPLATE_ID
    WHERE CONCAT(',', T.ITEM_EFFECTS, ',') LIKE CONCAT('%,', F.EFFECT, '#1#0#0#0d0+1,%');
UPDATE PLAYER_ITEM P JOIN FAKE_EFFECT F USING (ITEM_TEMPLATE_ID)
    SET P.ITEM_EFFECTS = TRIM(BOTH ',' FROM IF(P.ITEM_EFFECTS NOT LIKE '%7d0#%' AND LOCATE(TWO, CONCAT(',', P.ITEM_EFFECTS, ',')),
        REPLACE(CONCAT(',', P.ITEM_EFFECTS, ','), TWO, ONE),
        REPLACE(REPLACE(CONCAT(',', P.ITEM_EFFECTS, ','), TWO, ','), ONE, ',')));
UPDATE BANK_ITEM P JOIN FAKE_EFFECT F USING (ITEM_TEMPLATE_ID)
    SET P.ITEM_EFFECTS = TRIM(BOTH ',' FROM IF(P.ITEM_EFFECTS NOT LIKE '%7d0#%' AND LOCATE(TWO, CONCAT(',', P.ITEM_EFFECTS, ',')),
        REPLACE(CONCAT(',', P.ITEM_EFFECTS, ','), TWO, ONE),
        REPLACE(REPLACE(CONCAT(',', P.ITEM_EFFECTS, ','), TWO, ','), ONE, ',')));
UPDATE ITEM_TEMPLATE T JOIN FAKE_EFFECT F USING (ITEM_TEMPLATE_ID)
    SET T.ITEM_EFFECTS = TRIM(BOTH ',' FROM REPLACE(CONCAT(',', T.ITEM_EFFECTS, ','), ONE, ','));
COMMIT;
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
    for table in PLAYER_ITEM BANK_ITEM; do mariadb "$DB_NAME" <<SQL
-- +1 PA des amulettes des îles 2 à 8 (5/12) : les exemplaires déjà possédés le reçoivent aussi (le modèle seul ne
-- change que les nouveaux drops). Idempotent : seulement si l'objet n'a encore aucun effet PA (6f).
UPDATE $table P JOIN ITEM_TEMPLATE T ON T.ITEM_TEMPLATE_ID = P.ITEM_TEMPLATE_ID
    SET P.ITEM_EFFECTS = CONCAT('6f#1#0#0#0d0+1,', P.ITEM_EFFECTS)
    WHERE T.ITEM_TYPE = 1 AND T.ITEM_TEMPLATE_ID >= 50000 AND T.ITEM_EFFECTS LIKE '6f#1#0#0#%'
      AND P.ITEM_EFFECTS NOT LIKE '6f#%' AND P.ITEM_EFFECTS NOT LIKE '%,6f#%';
-- +1 PM des bottes des îles 3 à 8 (5/12), même principe (effet PM = 80, en tête des effets du modèle)
UPDATE $table P JOIN ITEM_TEMPLATE T ON T.ITEM_TEMPLATE_ID = P.ITEM_TEMPLATE_ID
    SET P.ITEM_EFFECTS = CONCAT_WS(',', '80#1#0#0#0d0+1', NULLIF(P.ITEM_EFFECTS, ''))
    WHERE T.ITEM_TYPE = 11 AND T.ITEM_TEMPLATE_ID >= 50200 AND T.ITEM_EFFECTS LIKE '80#1#0#0#%'
      AND P.ITEM_EFFECTS NOT LIKE '80#%' AND P.ITEM_EFFECTS NOT LIKE '%,80#%';
-- Dégâts d'arme (5/12, armes feu renforcées) : la 1re ligne de dégâts (effets 91-100, hex 5b-64) est copiée telle
-- quelle du modèle dans chaque exemplaire ; on la réaligne sur le modèle si elle diffère (même effet). Idempotent.
UPDATE $table P JOIN ITEM_TEMPLATE T ON T.ITEM_TEMPLATE_ID = P.ITEM_TEMPLATE_ID
    SET P.ITEM_EFFECTS = CONCAT(SUBSTRING_INDEX(T.ITEM_EFFECTS, ',', 1),
        SUBSTRING(P.ITEM_EFFECTS, CHAR_LENGTH(SUBSTRING_INDEX(P.ITEM_EFFECTS, ',', 1)) + 1))
    WHERE T.ITEM_TEMPLATE_ID >= 50000 AND T.ITEM_EFFECTS REGEXP '^(5[b-f]|6[0-4])#'
      AND SUBSTRING_INDEX(P.ITEM_EFFECTS, '#', 1) = SUBSTRING_INDEX(T.ITEM_EFFECTS, '#', 1)
      AND SUBSTRING_INDEX(P.ITEM_EFFECTS, ',', 1) <> SUBSTRING_INDEX(T.ITEM_EFFECTS, ',', 1);
-- Fruits élémentaires (5/12) : l'effet 700 (élément des sorts, texte = nom de l'élément) est maintenant envoyé au
-- client ; les exemplaires créés avant ne l'avaient pas. Copié du modèle, seulement s'il manque (idempotent).
UPDATE $table P JOIN ITEM_TEMPLATE T ON T.ITEM_TEMPLATE_ID = P.ITEM_TEMPLATE_ID
    SET P.ITEM_EFFECTS = CONCAT_WS(',', NULLIF(P.ITEM_EFFECTS, ''),
        SUBSTRING_INDEX(SUBSTRING(T.ITEM_EFFECTS, LOCATE('2bc#', T.ITEM_EFFECTS)), ',', 1))
    WHERE T.ITEM_TYPE = 42 AND T.ITEM_EFFECTS LIKE '%2bc#%' AND P.ITEM_EFFECTS NOT LIKE '%2bc#%';
SQL
    done
    mariadb "$DB_NAME" <<'SQL'
START TRANSACTION;
CREATE TEMPORARY TABLE OLD_QUEST_ITEM (ITEM_ID INTEGER PRIMARY KEY, QUEST_ID INTEGER, FINISHED BOOLEAN);
INSERT INTO OLD_QUEST_ITEM VALUES (50043, 1001, 0), (50044, 1001, 1), (50045, 1002, 0), (50046, 1002, 1),
                                  (50143, 1101, 0), (50144, 1101, 1), (50145, 1102, 0), (50146, 1102, 1);
DELETE FROM OLD_QUEST_ITEM WHERE QUEST_ID NOT IN (SELECT QUEST_ID FROM QUEST_TEMPLATE);
-- Un de ces numéros réutilisé depuis par un vrai objet (50043/50044 = parchemins de sort, 8/12) n'est plus un marqueur de quête
DELETE FROM OLD_QUEST_ITEM WHERE ITEM_ID IN (SELECT ITEM_TEMPLATE_ID FROM ITEM_TEMPLATE);
INSERT INTO PLAYER_QUEST (PLAYER_ID, QUEST_ID, FINISHED)
    SELECT P.PLAYER_ID, O.QUEST_ID, MAX(O.FINISHED) FROM PLAYER_ITEM P JOIN OLD_QUEST_ITEM O ON O.ITEM_ID = P.ITEM_TEMPLATE_ID
    GROUP BY P.PLAYER_ID, O.QUEST_ID
    ON DUPLICATE KEY UPDATE FINISHED = GREATEST(PLAYER_QUEST.FINISHED, VALUES(FINISHED));
DELETE P FROM PLAYER_ITEM P JOIN OLD_QUEST_ITEM O ON O.ITEM_ID = P.ITEM_TEMPLATE_ID;
DELETE B FROM BANK_ITEM B JOIN OLD_QUEST_ITEM O ON O.ITEM_ID = B.ITEM_TEMPLATE_ID;
COMMIT;
SQL
fi
