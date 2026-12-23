---
name: mod-gameplay
description: Ajouter ou modifier un mod de gameplay dans Araknemu (taux XP/drop/pods/kamas, multiplicateurs, règles de combat, nouvelles options) sous forme de paramètre configurable au défaut neutre, testé en JUnit et vérifié par protocole. À utiliser dès qu'on change une règle de jeu côté serveur Java. Exige le feu vert de l'humain.
---

# Ajouter un mod de gameplay

**Préalable** : feu vert explicite de l'humain pour ce mod (garde-fou « jalons »). Sinon, proposer et s'arrêter.
Lire `.claude/rules/serveur-java.md`. Exemple de référence : commit `59f805a` (XP, drop, pods ×20).

## 1. Vérifier si c'est déjà natif
`grep -rn "rate\." server/src/main/java/fr/quatrevieux/araknemu/game/GameConfiguration.java` et
`server/config.ini.dist`. Un réglage natif (ex. `fight.rate.xp`, `fight.rate.drop`) se configure, ne se recode pas.

## 2. Trouver le point d'application
Lire le code réel : où la valeur est calculée et où elle est consommée (grep du getter, des usages, des
paquets sortants qui l'envoient au client). Appliquer le mod **à un seul endroit**, au plus près du calcul.

## 3. Implémenter
1. Getter dans `GameConfiguration` (section adaptée), défaut neutre, valeur invalide → défaut.
2. Injection jusqu'au point d'application ; conserver les anciennes signatures en délégation avec la valeur neutre.
3. `server/config.ini.example` (+ copie locale `server/config.ini`) : `cle = ${VAR:-1.0}`, sans guillemets.
4. Valeur du mod, selon sa nature (`.claude/rules/confort-partage.md`) :
   - **confort, ou règle demandée sans la limiter à un jeu** (vaut pour tous les jeux) → `mods/server/mods.env`, une seule fois ;
   - **règle, équilibrage ou contenu propre à un jeu** → `flavors/<jeu>/flavor.env`, avec l'étiquette `[jeu]` en commentaire.
   L'export vers le serveur est automatique (`export_server_options` de `scripts/env.sh`, ligne `Rates :` au démarrage).
5. `make check-confort` : échoue si un réglage d'un jeu n'est pas classé.

## 4. Tester
- JUnit : config (défaut, valeur, 0 / négatif → défaut) + comportement (neutre identique, ×N, décimal arrondi).
  `./scripts/test.sh 'GameConfigurationTest,MaClasseTest'`, puis tests existants des classes touchées.
- Serveur réel : `make restart` (recompile si sources plus récentes), vérifier la ligne `Rates :` dans
  `logs/server.log`, puis un script protocole (`python3 -I scripts/smoke-game.py` affiche les pods).
- Comparaison neutre vs mod : `RATE_X=1 make restart` puis `make restart` — la différence doit être exactement celle attendue.

## 5. Documenter et clore
- `docs/confort.md` (tous les jeux) ou `docs/flavors.md` (un jeu) : option, effet, classe. Piège durable : `.claude/rules/serveur-java.md`.
- Skill `jalon` ; la check-list humaine dit quoi faire en jeu et quel chiffre attendre
  (ex. « combat contre 1 Piou niveau 1 : XP ≈ 20 × la valeur sans mod »).
