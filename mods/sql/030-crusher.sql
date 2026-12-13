-- Accès à pied au concasseur (carte 2051, case 257), commun à tous les jeux : le dump n'a pas la porte d'entrée de la
-- maison (carte 709), seulement sa sortie (2026:383 -> 709:314). Dans la flotte, cette maison est hors des îles :
-- le concasseur s'ouvre en parlant au marchand de l'île (action CRUSHER, flavors/flotte/content/*.json).
DELETE FROM MAP_TRIGGER WHERE MAP_ID = 709 AND CELL_ID = 314;
INSERT INTO MAP_TRIGGER (MAP_ID, CELL_ID, ACTION, ARGUMENTS, CONDITIONS) VALUES (709, 314, 0, '2026,383', '');
