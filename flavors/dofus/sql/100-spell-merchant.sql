-- [confort] Vendeur de parchemins de sort à Astrub, carte du zaap (4,-19), au nord-est du zaap. Idempotent.
-- Catalogue, prix et textes : mods/sql/010-spell-scrolls.sql (commun à tous les jeux).
DELETE FROM NPC WHERE NPC_ID = 9201;
INSERT INTO NPC (NPC_ID, NPC_TEMPLATE_ID, MAP_ID, CELL_ID, ORIENTATION, QUESTIONS) VALUES (9201, 952, 7411, 182, 1, '4225');
