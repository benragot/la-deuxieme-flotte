-- [confort] Marchand de parchemins (PNJ 9113, scripts/build_temporix.py) : ajoute les deux parchemins communs à tous les
-- jeux que le client d'origine ne connaît pas (mods/sql/010-spell-scrolls.sql). Idempotent.
UPDATE NPC_TEMPLATE SET STORE_ITEMS = CONCAT(STORE_ITEMS, ',50043,50044') WHERE NPC_TEMPLATE_ID = 9113 AND NOT FIND_IN_SET('50043', STORE_ITEMS);
