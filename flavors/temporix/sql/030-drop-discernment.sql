-- TemporiX : aucun butin ne demande plus de 100 de prospection (valeur de base de toutes les classes).
-- Les taux de drop ne changent pas.
UPDATE MONSTER_REWARD_ITEM SET DISCERNMENT = 100 WHERE DISCERNMENT > 100;
