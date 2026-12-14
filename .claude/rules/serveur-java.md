---
paths:
  - "server/**"
  - "flavors/*/flavor.env"
  - "mods/server/**"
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
  `server/config.ini.example` sous la forme `cle = ${VAR_ENV:-1.0}` ; valeur : `mods/server/mods.env` si c'est du confort (tous les jeux), `flavors/<jeu>/flavor.env` + étiquette `[jeu]` sinon (voir `confort-partage.md` ; défaut neutre dans config.ini),
  au format `: "${VAR:=20}"`.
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
- Taux natifs : `fight.rate.xp`, `fight.rate.drop`. Ajoutés : `player.rate.pods` (`PlayerConfiguration#podsRate`, appliqué au
  total dans `PlayerCharacteristics#pods`), `quest.rate.xp`. Valeurs par jeu : `flavors/<jeu>/flavor.env` ; essai ponctuel :
  `RATE_PODS=1 make start`.
- Base : `realm/game.dbname = ${DB_NAME:-araknemu_clean}`.
- `export_server_options` (`scripts/env.sh`) exporte toute variable lue par `config.ini.example`. Ne pas revenir à une liste à la
  main : `TURN_READY_TIMEOUT`, oublié de l'ancienne, n'a jamais été actif chez l'humain du 4/12 au 12/12.

## Où chercher dans le code
- Paquets entrants : `network/game/in/**` (parseurs) ; traitement : `game/handler/**` ; sortants :
  `network/game/out/**`. Paquet non géré → `UndefinedPacketException` (voir la liste des paquets bénins
  dans `CLAUDE.md`, ne pas masquer globalement).
- Combat : `game/fight/**` (modules enregistrés via `.register(N, …)` dans `game/fight/module`).
- Récompenses : `PvmXpProvider`, `PvmItemDropProvider`. Personnage : `PlayerCharacteristics`, `PlayerService`.

## Pièges : écouteurs et threads
- **Un seul écouteur par classe** (`DefaultListenerAggregate`) : jamais `dispatcher().add(Evt.class, lambda)` sur un joueur. Un 2e
  `SimpleListener` **remplace** le 1er sans erreur ; le 6/12 il remplaçait la déconnexion → « The player is already loaded »,
  chargement infini. Toujours une classe nommée.
- Limites connues du protocole (non corrigées) : `GKK` sans identifiant d'action (`TerminateTurnAction`) ; effets de fin de tour
  envoyés après `GTF` ; pool de 4 threads au verrou non équitable, donc paquets d'un même joueur traitables dans le désordre.
- `TokenService` : ticket = 30 lettres + `[g-z]0`. Ne pas revenir à des lettres aléatoires : le client calcule l'id du personnage à
  partir du ticket (`ASNaN` ou mauvais personnage, voir `client-flash.md`).
- `OpenBank#apply` ferme d'abord le dialogue en cours (`DV` puis `ECK5`), sinon « Player is busy » (`OpenBankTest`).

## Pièges : combat
- **Tours de combat** (`fight.turn.clientReadyTimeout`, `TURN_READY_TIMEOUT` dans `mods/server/mods.env`, `ClientTurnReadyModule`) : après
  `GTF`, `GTR<id>` puis attente du `GT` de chaque joueur, sinon le `GTM` vide les files d'actions du client (dégâts perdus,
  glissades). Un `GT` tardif est ignoré. La durée serveur d'un `Move` (300 ms × (cases + 1)) est plus courte que l'animation du
  client ×0,75 (~660 ms/case) : ne pas s'y fier.
- Une exception pendant un tour fige le combat : `EffectsHandler` ignore et journalise (`Unsupported effect`) un effet non géré.
  Glyphes et pièges : parcourir une **copie** de la liste (un mort retire les siens).
- IA scriptées (`GeneratorBuilder`, `AbstractScriptingAiBuilderFactory`) : `clone()` ne doit pas partager la liste d'actions entre
  monstres (pipeline qui grossit à chaque combat), et un `whether` imbriqué ne doit pas remonter au niveau supérieur.
- Un handler d'effet sans `buff` (`RemoveStateHandler#buff`, `TeleportHandler#buff`, sorts 11 et 954) levait une exception qui **figeait**
  le combat contre plusieurs boss (Bulbes, Kimbo, Tynril…) : implémenter les deux chemins.
- Défis (`PvmChallenge`, `PvmChallengeFacts`, `PvmChallengesModule`) : les classes `Challenge*` d'Araknemu = duels entre joueurs, rien à
  voir. Le tour du coup final est contrôlé aussi : `TurnStopped` arrive alors que `fight.active()` est déjà faux. Effets lancés,
  pièges et glyphes passent par `EffectsHandler#apply` -> `PvmChallengesModule#onCast`. Paquets `Gd…`, `GdOK`/`GdKO`, `Gdi`. Règles : `docs/confort.md`.
- Armes : `EffectsUtils#applyDistanceAttenuation` (via `AbstractAttenuableAreaEffectHandler` : `DamageHandler`, `StealLifeHandler`,
  `HealHandler`) est neutralisé pour une `CastableWeapon` si `fight.weapon.areaAttenuation` = `false` (`CommonEffectsModule(fight, bool)`, `WeaponAreaAttenuationTest`).
- `GA;100` porte l'élément en 3e champ (`cible,valeur,élément` : 0 neutre, 1 terre, 2 eau, 3 air, 4 feu ; `DamageApplier`,
  `StealLifeHandler`) : `MOD_CHAT` en dépend (`ActionEffectTest`, `SendFighterLifeChangedTest`).
- Vie rendue après combat : `StopFightSession` (`fight.restoreLife.enabled`, `fight.restoreLife.dead`) ; pas de soin en quittant le
  placement (`StopFightSessionTest`).
- Placement : une case de placement manquante = case libre la plus proche, jamais au hasard.

## Pièges : personnage, objets, PNJ
- Objet d'un type sans fabrique = `NoSuchElementException` au chargement de l'inventaire. Ajoutées : familiers (`PetSlot`, emplacement 8 +
  `WearableFactory(SuperType.PET)` ; ni nourriture, ni perte de vie, ni évolution), objets de quête (type 24), `FruitItem`,
  `ShieldSlot` (15). Tests : `PetSlotTest`, `InventorySlotsTest`.
- Montures et pierres d'âme : non gérées par Araknemu.
- `DialogCondition` distingue la casse : `PG` = classe, `Pg` = don d'alignement (ignoré). Évaluée dans les dialogues seulement si
  `npc.dialog.conditions`, à l'usage d'un objet si `player.item.useConditions`. Syntaxe : `docs/flavors.md`.
- Actions d'une réponse PNJ appliquées dans l'ordre **alphabétique** de la clé primaire (`ADD_*` < `LEAVE` < `REM_OBJECT` < `TELEPORT`), une
  seule de chaque type. `TELEPORT` accepte `carte du PNJ>carte,case;…` (réponse partagée, cachée ailleurs).
- Tous les sorts de classe sont dans le grimoire dès le niveau 1 (`SpellBookService#load`).
- Sort baissé d'un niveau : paquet ajouté `SD<sort>` → `DowngradeSpell` / `SpellBookEntry#downgrade` (`player.spell.downgrade`), qui réutilise
  l'évènement `SpellUpgraded` (`SUK` + stats, sauvegarde). Tests : `DowngradeSpellTest`, `SpellBookEntryTest`.
