-- Les actions de réponse de PNJ INFINITY_SHIELD_GIVE / INFINITY_SHIELD_FEED (20 caractères) dépassent VARCHAR(12).
-- Idempotent : MODIFY rejoué ne change rien. Données de jeu seulement.
ALTER TABLE NPC_RESPONSE_ACTION MODIFY ACTION VARCHAR(32) NOT NULL;
