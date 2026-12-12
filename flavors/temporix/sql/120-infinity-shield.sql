-- GÉNÉRÉ par scripts/build_temporix.py : ne pas modifier à la main. Idempotent (rejoué par reset-db.sh).
-- Bouclier de l'Infini (type 82, niveau 1, prix 0) : ni dans EQUIPMENT_DROP ni chez un marchand.

DELETE FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID = 50001;
INSERT INTO ITEM_TEMPLATE (ITEM_TEMPLATE_ID, ITEM_TYPE, ITEM_NAME, ITEM_LEVEL, ITEM_EFFECTS, WEIGHT, ITEM_SET_ID, PRICE, CONDITIONS, WEAPON_INFO) VALUES (50001, 82, 'Bouclier de l\'Infini', 1, '7d1#1#0#0#0d0+1,7d#8#0#0#0d0+8,8a#2#0#0#0d0+2', 1, 0, 0, '', '');
