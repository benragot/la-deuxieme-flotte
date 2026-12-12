-- Parchemins de sort, communs à tous les jeux (confort) : tout sort spécial s'achète 10 000 kamas.
-- Textes et prix affichés dans le client : mods/client/as2/63-spell-scrolls.as (MOD_SPELL_SCROLLS).
-- Même liste que STORES["spell_scrolls"] de scripts/build_flavor.py (contrôlé par scripts/check-confort.py).
-- Chaque jeu place ensuite son marchand : flavors/dofus/sql/100-spell-merchant.sql, îles de la flotte, marché de TemporiX.

-- Sorts connus du client sans parchemin 1.29.1 : Boomerang perfide (364 = 16c) et Marteau de Moon (366 = 16e)
DELETE FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID IN (50043,50044);
INSERT INTO ITEM_TEMPLATE (ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, ITEM_EFFECTS, WEIGHT, ITEM_SET_ID, PRICE, CONDITIONS, WEAPON_INFO) VALUES
    (50043, 75, 'Parchemin de Sort Boomerang perfide', 1, '25c#0#0#16c#0d0+0', 1, 0, 10000, '', NULL),
    (50044, 75, 'Parchemin de Sort Marteau de Moon', 1, '25c#0#0#16e#0d0+0', 1, 0, 10000, '', NULL);

-- Quatre parchemins étaient à 1 kama (720, 728, 730, 8087)
UPDATE ITEM_TEMPLATE SET PRICE = 10000 WHERE ITEM_TEMPLATE_ID IN (718,719,720,721,724,725,726,727,728,729,730,731,6664,6966,8087,9200,9201,9916,10506,10507,10508,10509,10510,10511,10512,10513,50043,50044);

-- « Vendeur de parchemins » d'origine (modèle 952, connu du client), jamais posé sur une carte par Dofus
UPDATE NPC_TEMPLATE SET STORE_ITEMS = '718,719,720,721,724,725,726,727,728,729,730,731,6664,6966,8087,9200,9201,9916,10506,10507,10508,10509,10510,10511,10512,10513,50043,50044' WHERE NPC_TEMPLATE_ID = 952;
-- Sa question d'origine (4225) propose des oublis de caractéristiques non gérés : aucune réponse
UPDATE NPC_QUESTION SET RESPONSE_IDS = '' WHERE QUESTION_ID = 4225;
