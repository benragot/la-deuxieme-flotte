---
paths:
  - "server/**"
  - "flavors/*/flavor.env"
---

# Serveur Araknemu (Java)

## Build et tests
- JDK 17 (`JAVA_HOME=/opt/homebrew/opt/openjdk@17`, posé par `scripts/env.sh`) ; Maven **toujours** avec
  `-P!checkerframework`. Passer par `./scripts/build.sh` et `./scripts/test.sh NomDuTest` (ou `make test T=…`).
- Lancer les tests **ciblés** des classes touchées, pas toute la suite (très longue). Plusieurs classes :
  `./scripts/test.sh 'ClasseA,ClasseB'`.
- `make start` recompile seulement si une source de `server/src/main` ou `pom.xml` est plus récente que le
  JAR. Après une modif Java avec le serveur lancé : `make restart`, puis vérifier par protocole.
- Les tests utilisent `GameDataSet` / `GameBaseCase` (base SQLite de test) : réutiliser les fixtures existantes
  (`pushMonsterTemplates()`, `pushItemTemplates()`, …) plutôt que d'en créer.

## Conventions pour un mod
- Une valeur de gameplay modifiée = **clé de configuration** avec défaut neutre (`1.0`, `false`) qui
  reproduit exactement le comportement d'origine. Valeur invalide (<= 0) → défaut.
- Lecture via `GameConfiguration` (`pool.decimal("player.rate.pods", 1.0)`) ; exposée dans
  `server/config.ini.example` sous la forme `cle = ${VAR_ENV:-1.0}` ; valeur : `mods/server/mods.env` si c'est du confort (tous les jeux), `flavors/<jeu>/flavor.env` + étiquette `[jeu]` sinon (voir `confort-partage.md` ; défaut neutre dans config.ini)
  (`: "${VAR:=20}"`), sourcé par `scripts/start-server.sh`.
- Compatibilité : garder les anciens constructeurs/signatures en les faisant déléguer avec la valeur neutre
  (cf. `PlayerCharacteristics`, `PlayerData`, `GamePlayer`) pour ne pas casser les tests amont.
- Raccourci explicite si la valeur est neutre (`if (rate == 1.0) return base;`) et arrondi documenté
  (`Math.floor`, borne `Integer.MAX_VALUE`).
- Tests obligatoires : config (défaut, valeur, valeurs invalides) + comportement (neutre inchangé, ×N,
  décimal arrondi). Les tests qui touchent la base déclarent `throws SQLException`.
- Garder l'en-tête de licence LGPL des fichiers Araknemu et le style existant (checkstyle.xml).

## config.ini
- Le parseur INI garde les guillemets littéralement : **jamais de guillemets** (`password.defaultHash = argon2, plain`).
- `server/config.ini` n'est pas versionné ; toute nouvelle clé va dans `server/config.ini.example`
  (le fichier local est une copie, à mettre à jour aussi).
- Taux natifs : `fight.rate.xp`, `fight.rate.drop`. Ajouté par le mod : `player.rate.pods`.

## Où chercher dans le code
- Paquets entrants : `network/game/in/**` (parseurs) ; traitement : `game/handler/**` ; sortants :
  `network/game/out/**`. Paquet non géré → `UndefinedPacketException` (voir la liste des paquets bénins
  dans `CLAUDE.md`, ne pas masquer globalement).
- Combat : `game/fight/**` (modules enregistrés via `.register(N, …)` dans `game/fight/module`).
- Récompenses : `PvmXpProvider`, `PvmItemDropProvider`. Personnage : `PlayerCharacteristics`, `PlayerService`.
