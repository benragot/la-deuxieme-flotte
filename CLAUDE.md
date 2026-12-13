# La Deuxième Flotte — serveur Dofus 1.29.1 local & moddable (Araknemu)

## Architecture du dépôt

| Chemin | Rôle | Versionné ? |
|---|---|---|
| `server/` | Sources Araknemu (monorepo, `.git` supprimé) — source : `https://github.com/Arakne/Araknemu` @ `1fa31525f8976b81192a026390ac5b10cdcc8857` (2024-07-28) | oui |
| `server/config.ini.example` | Modèle de configuration locale | oui |
| `server/config.ini` | Config locale (identifiants DB) | **non** |
| `scripts/` | Build, reset DB, démarrage serveur, convertisseur StarLoco, config client, bot (`bot.py` + `dofusbot/`) | oui |
| `mods/sql/` | Scripts SQL de mods **idempotents**, appliqués après le seed. Ne touchent JAMAIS `ACCOUNT` ni `PLAYER*` | oui |
| `flavors/<jeu>/` | Jeux sur le même moteur (`dofus` par défaut, `flotte` = La Deuxième Flotte, `temporix` = Dofus TemporiX) : `flavor.env` (base, dossier client, rates (dofus ×20 ; flotte XP ×150, drop ×50) et options moteur), `client.env` (surcharges de `mods.env`), `sql/` (calque SQL du jeu). Voir `docs/flavors.md` | oui |
| `mods/server/mods.env` | Confort serveur commun à tous les jeux (chargé après `flavor.env`) ; pendant de `mods/client/mods.env`. Tableau : `docs/confort.md` | oui |
| `.flavor` | Jeu actif, écrit par `make use F=…` (absent = `dofus`) | **non** |
| `build/clients/<jeu>/` | Client d'un jeu autre que `dofus` : clone APFS de `client/` (`make flavor-client`) | **non** |
| `build/seed-araknemu.sql` | Seed généré par `scripts/convert_starloco.py` | **non** |
| `build/conversion-report.md` | Rapport chiffré de la dernière conversion | **non** |
| `docs/` | Rapports versionnés (conversion, écarts connus) | oui |
| `mods/client/` | Mods client Flash : `mods.env` (flags), `as2/*.as` (code AS2 injecté), `originals.sha256` (SWF d'origine) | oui |
| `build/client-orig/` | Sauvegarde intacte des 3 SWF patchés (créée une fois par `patch-client.sh`) | **non** |
| `tools/ffdec/` | JPEXS ffdec 26.5.0, compilateur AS2 CLI (`scripts/install-ffdec.sh`) | **non** |
| `client/` | Client Dofus 1.29.1.2 (fourni par l'humain) | **non** |
| `tools/Flash Player.app` | Flash Player Projector 32.0.0.403 | **non** |
| `reference/starloco-game/` | Dump StarLoco-Game (`https://github.com/StarLoco/StarLoco-Game` @ `038dd961`) | **non** |
| `logs/` | Logs serveur / build | **non** |

## Règles et skills Claude

- `.claude/rules/` : `00-methode.md` et `confort-partage.md` (toujours chargés : **tout confort va dans tous les jeux**) + règles ciblées par chemin (conversion de données,
  serveur Java, scripts protocole, scripts shell/Makefile, client Flash).
- `.claude/skills/` : `jalon` (vérifier + commiter + rendre la main), `reconstruire-donnees` (convertisseur,
  reset DB), `mod-gameplay` (paramètre configurable testé), `diagnostic-jeu` (bug vu en jeu → preuves),
  `client-protocole` (scripts/bots réseau headless).

## Makefile (raccourcis)

`make` affiche l'aide. Humain : `make dofus` / `make flotte` (choisit le jeu, (re)démarre le serveur si besoin, ouvre le client), `make run` (serveur en arrière-plan + client Flash), `make stop`, `make status`, `make logs`.
**Agents : ne jamais lancer `make dofus`, `make flotte`, `make temporix` (une cible par dossier de `flavors/`), `make run` ni `make client`** (ils ouvrent Flash). Autorisés : `make start|stop|restart|status|login|smoke|bot|bot-run|build|test T=…|convert`, `make reload-data` (serveur arrêté ; garde les personnages), `make reset-db` (serveur arrêté ; efface les personnages).

## Commandes exactes

```bash
make flotte / dofus / temporix         # HUMAIN : jouer à ce jeu en une commande (arrêt, choix, démarrage, client créé si absent, ouverture)
make use F=flotte                      # change de jeu (serveur arrêté) : base, client, rates de flavors/flotte ; make use F=dofus pour revenir
make flavor                            # jeu actif ; FLAVOR=flotte <commande> pour une commande ponctuelle sur un autre jeu
make flavor-client                     # ./scripts/make-flavor-client.sh : clone APFS de client/ si besoin + configure + patch (idempotent)
./scripts/build.sh                     # mvn package -DskipTests -P!checkerframework (JDK 17)
./scripts/test.sh NomDuTest            # mvn test -P!checkerframework -Dtest=NomDuTest
make check-confort                     # échoue si un réglage de confort reste isolé dans un jeu (règle confort-partage.md)
./scripts/test-server.sh start|stop 14444  # serveur de test isolé (DB_NAME=…_test FLAVOR=… ; jeu = port + 1111)
python3 -I scripts/gen-item-ranges-as.py [--check]  # plages de jets des objets Dofus (seed) -> mods/client/as2/58-item-ranges-data-NN.as
./scripts/reset-db.sh                  # convertit StarLoco -> seed, recrée araknemu_clean, applique schéma + seed + mods/sql + compte test
./scripts/reset-db.sh --keep-players   # recharge seulement les données de jeu (seed + mods/sql), comptes/persos conservés (make reload-data, serveur arrêté)
# start-server.sh appelle scripts/sync-config.sh : toute clé de config.ini.example absente de config.ini y est ajoutée (jamais écrasée)
./scripts/start-server.sh              # démarre Araknemu (premier plan) ; cwd = server/, logs dans server/logs/
./scripts/start-server.sh --debug      # idem + paquets Recv/Send dans server/logs/network-debug.log (scripts/log4j2-debug.xml)
./scripts/smoke-boot.sh [--keep]       # boot en arrière-plan, attend 4444+5555, échoue sur ERROR/FATAL (logs/server-smoke.log)
python3 scripts/smoke-login.py         # handshake realm + login test/test sans client (serveur lancé)
python3 scripts/smoke-game.py          # realm -> jeu -> 1er perso -> entrée en jeu, affiche les pods (Ow) (serveur lancé)
python3 -I scripts/bot.py walk [--moves 5]  # bot Cra headless : déplacements A* vérifiés + reconnexion (serveur lancé ; make bot MOVES=…)
python3 -I scripts/bot.py run [--fights 10] [--minutes 30] [--bank-ratio 0.9] [--expect-level N] [--expect-bank] [--maps 812,838] [-v]
                                       # bot autonome (compte bot/bot créé si absent, Cra « Bot-Cra » créé par AA) : ville d'Astrub
                                       # niv. 1-39 puis Tainéla (Berceau) dès 40, Flèche Enflammée sinon Magique, sorts montés, banque à 90 % pods
                                       # (make bot-run FIGHTS=… ; test banque : --bank-ratio 0.0005 --expect-bank, pods ×67 sinon jamais atteint)
python3 -I scripts/test-npc-response.py --response 2801   # testeur de réponse PNJ (serveur lancé) : Bug-Testeur marche jusqu'au PNJ,
                                       # choisit la réponse, vérifie TELEPORT (GDM) et REM_OBJECT (quantité) ; objet requis via give-items
python3 -I scripts/test-dialog.py --npc 9001 --path 90150:90150,90151:90151,90152:90153 --end 90153 --quest 1001:active
                                       # testeur de dialogue (quêtes, traversées, donjons) : suit « question:réponse »,
                                       # vérifie objets (--items id:+n), --xp, --kamas, --map, « Tes quêtes » (--quest id:active|finished|none,
                                       # --objectives 1,0,0) (serveur lancé)
python3 -I scripts/build_dungeons.py [--check]  # data/dungeons.json (salles, entrées, sorties) -> mods/sql/020-dungeons.sql + version sans clef de TemporiX
python3 -I scripts/test-dungeon.py --dead-ends | --prepare [--no-keys] | --only bouftous [-v]
                                       # testeur de donjons (base et serveur de TEST seulement) : un bot par donjon, de l'entrée à la
                                       # sortie, un vrai combat par salle ; --dead-ends = culs-de-sac, sans serveur
python3 -I scripts/test-suns.py        # testeur de soleils (serveur lancé) : Bug-Testeur marche sur chaque soleil des cartes accessibles à pied,
                                       # le serveur doit changer la carte (~5 min par île ; placer le perso sur l'île avec move-character.py)
python3 -I scripts/move-character.py --name Bug-Testeur --map M [--cell C | --near C] [--save]  # place un perso (serveur ARRÊTÉ ; --save = point de retour aussi)
python3 -I scripts/give-items.py --type 84 [--quantity 20] [--name "The Lynx"] [--items id,…] [--with-effects] [--dry-run]
                                       # ajoute des objets SANS effet (84 = 45 clefs de donjon) dans l'inventaire ; serveur ARRÊTÉ ;
                                       # rejouable (pile portée à au moins N, jamais réduite ni supprimée) ; --kamas N : kamas portés à au moins N
python3 -I scripts/perfect-items.py --name X [--dry-run]  # objets déjà portés par un perso -> jets parfaits (jamais de baisse ; serveur ARRÊTÉ ; rejouable)
python3 -I scripts/test-npc-store.py --npc 9004 --buy 10506 --sell 50001 --sell-rate 1.0 [--expect-refused] [-v]
                                       # testeur de boutique PNJ (serveur lancé) : Bug-Testeur achète (prix vérifié), utilise le
                                       # parchemin (sort appris, ou refusé si autre classe), revend une ressource (gain vérifié)
python3 -I scripts/test-spell.py [--spell 370] [--level N] [--far] [--errors-log …/server/logs/errors.log] [-v]
                                       # testeur de sort en combat (serveur lancé) : Cra « Bug-Testeur » (compte bot) reçoit le sort,
                                       # va à Astrub, engage un groupe et lance le sort ; vérifie l'invocation attendue (GA;181) et
                                       # l'absence de nouvelle exception serveur. Niveau de sort auto = max permis par le niveau du perso
python3 -I scripts/create-character.py # (re)crée « The Lynx » (Sacrieur 200, Dofus + items >100 jets parfaits +1 PA/PM, sorts niv. 6, au Kanojedo) ; serveur ARRÊTÉ ; --dry-run, --name, --map/--cell, --min-item-level, --delete
                                       # rejouable (supprime/recrée le perso du même nom) ; à relancer après make reset-db, qui efface les persos
./scripts/configure-client.sh          # patch client/config.xml (connserver local dans <conf>) + FlashPlayerTrust + versions.swf
python3 -I scripts/patch-client-lang-versions.py [--check]  # corrige le chargement des noms de monstres (idempotent)
python3 -I scripts/patch-client-chat-scroll.py [--check]    # chat qui remonte en haut à chaque message (loader.swf + core.swf)
# make patch-client rejoue AUSSI le 60 FPS (MOD_FPS60), les déplacements ×0,75 (MOD_FIGHT_SLOW_MOVE, incompatible avec
# MOD_FIGHT_FAST_MOVE) et /console (MOD_DEBUG_CONSOLE) : activés par défaut dans mods/client/mods.env, comme l'état actuel du client.
./scripts/patch-client.sh              # make patch-client : originaux (build/client-orig) -> correctifs FIX_* -> mods MOD_* (mods/client/mods.env) ; idempotent
./scripts/unpatch-client.sh            # make unpatch-client : remet les 3 SWF d'origine, SHA-256 vérifiés (retire aussi les correctifs)
python3 -I scripts/patch-client-mods.py [--check | --source-only]  # compile mods/client/as2 (ffdec) + injecte un DoAction dans loader.swf
python3 -I scripts/patch-client-stage.py [--left 246] [--check]  # MOD_WIDESCREEN : scène 742 -> 988 px (appelé par patch-client.sh)
./scripts/set-account-permissions.sh [compte] [masque]  # make gm : compte MJ (défaut test 1) -> téléportation par double-clic sur la carte (natif client + Araknemu BaM)
./scripts/install-ffdec.sh             # make install-ffdec : ffdec 26.5.0 dans tools/ffdec (SHA-256 du JAR vérifié)
python3 -I scripts/patch-client-framerate.py --fps 60 --retime --interpolate 10,11,…,120,121 [--mode curve|linear] [--points [--points-slowdown 1.5 --points-size 22]] [--check] [--restore]
                                       # 60 FPS (pas dans configure-client.sh ; validé en jeu le 29/11) : en-tête loader/core/soma + clips/sprites
                                       # re-timés ×3 (images répétées), interpolées pour les fichiers listés (patch-client.sh : les 24 sprites des 12 classes, gfx = classe×10 + sexe) ;
                                       # --points : chiffres de dégâts recalés (×1,5 plus lents, taille 22 ; sauvegarde *.points.orig)
                                       # originaux dans client/clips.fps-orig/ ; ~35 sprites à scripts de frames non re-timés ;
                                       # sorts : --spell-speed 0.85 (SPELL_ANIM_SPEED de mods.env, 29/11 : 15 % plus lents, images
                                       # interpolées, facteur non entier ; particules onEnterFrame et 32 sorts à scripts inchangés) ;
                                       # gfx/UI laissés tels quels à 60 FPS (plus rapides)
python3 -I scripts/patch-client-fight-move-speed.py [--factor 0.75] [--check] [--restore]  # déplacements en combat ×0,75 (Sprite#moveToCell)
python3 -I scripts/patch-client-debug-console.py [--check] [--restore]  # /console (puis /fps) pour tout compte ; diagnostic local, hors configure-client.sh
python3 -I scripts/as2-dis.py client/loader.swf [--find nom | Classe [méthode]]  # désassembleur AS2 (bugs client)
python3 -I scripts/create-character.py --spells-only         # ajoute/remonte les sorts de The Lynx sans le recréer (serveur ARRÊTÉ)
python3 scripts/build_flavor_worldmap.py [--flavor flotte] [--preview f.png] [--check]  # carte du monde du jeu
                                       # (Pillow : SANS -I) -> flavors/<jeu>/client/files/clips/maps/<super-zone>.swf
python3 -I scripts/flavor_maps.py --flavor flotte --client build/clients/flotte  # fichiers de carte en miroir
                                       # (appelé par patch-client.sh ; jamais sur client/)
python3 -I scripts/build_flavor.py [--flavor flotte] [--check]  # contenu d'un jeu (flavors/<jeu>/content/*.json) -> SQL
                                       # (flavors/<jeu>/sql/100-*.sql : départ, île isolée + liens générés, sorts, monstres,
                                       # groupes) + textes client (flavors/<jeu>/client/as2/70-flavor-texts.as) ; puis
                                       # FLAVOR=flotte make reload-data (serveur du jeu arrêté). Voir docs/flavors.md
python3 scripts/convert_starloco.py    # conversion seule -> build/seed-araknemu.sql + docs/conversion-report.md
python3 scripts/recover_map_keys.py    # (re)calcule data/map-keys-recovered.csv (numpy requis, sans -I ; ~15 min ; --benchmark N)
pkill -f jar-with-dependencies         # arrêter le serveur
```

Humain uniquement : `./scripts/install-flash.sh` (télécharge Flash Projector 32.0.0.403, retire la quarantaine) et
`./scripts/start-client.sh` (vide d'abord le cache de langue Flash `ANKLANGSO.sol`/`ANKXTRASO*.sol` si le client est
fermé ; `KEEP_FLASH_CACHE=1` pour le garder).

Note config : le parseur INI d'Araknemu garde les guillemets littéralement → valeurs **sans guillemets** dans `config.ini`.

## Base de données

- MariaDB Homebrew `127.0.0.1:3306`, admin via `unix_socket` (`mariadb -e "..."`, sans `-u root`).
- Base dédiée : `araknemu_clean`, utilisateur dédié `araknemu_clean@127.0.0.1` / `localhost`. Ne jamais toucher aux autres bases (une ancienne `araknemu` existe).
- Toute modification de la base passe par un script versionné (`scripts/reset-db.sh`, `mods/sql/*.sql`). Jamais de SQL manuel non rejouable.
- Compte de test local : `test` / `test` (hash `plain`, Araknemu le re-hash en argon2 à la première connexion).

## Garde-fous (non négociables)

1. **Aucune interface graphique** : ne jamais lancer `Flash Player.app`, `scripts/start-client.sh`, `open ...`, `osascript`, ni automatisation clavier/souris. L'humain lance et teste le client.
2. **Git** : rien de `client/`, `tools/`, `reference/`, `logs/`, `build/`, `server/target/`, `server/config.ini`, `*.db`, `*.zip`, `*.dmg` n'est commité. Un commit vérifié par jalon.
3. **Jalons** : s'arrêter pour validation humaine en jeu avant tout mod gameplay.
4. **Diagnostic par preuves** : lire le code Java et les logs réseau réels avant d'agir.

## Pièges connus

- **Donjons (12/12)** : StarLoco fait changer de salle par des règles de fin de combat (`endfight_action`, `dungeons/*.lua`)
  que le convertisseur ne reprend pas : aucun donjon n'avançait, et plusieurs entrées menaient au milieu. Référence :
  `data/dungeons.json` -> `scripts/build_dungeons.py` -> `mods/sql/020-dungeons.sql` (tous les jeux). Salle suivante =
  `MONSTER_GROUP.WIN_FIGHT_TELEPORT_*`. Réponse de PNJ partagée (« Sortir du donjon ») : `TELEPORT` accepte
  `carte du PNJ>carte,case;…` (réponse cachée ailleurs). Après un changement : `--dead-ends`, puis les bots.
  Choix assumés et salles manquantes : champ `note` du JSON. La Gelaxième Dimension n'a pas d'entrée dans les données.
  `RemoveStateHandler#buff` levait une exception qui figeait le combat contre plusieurs boss (Bulbes, Kimbo, Tynril…).
  Même correctif pour `TeleportHandler#buff` (sorts 11, 954). **Boss imbattables sans triche (constaté, non corrigé)** :
  Kimbo 1045, Kralamour 423 (mécanique codée en Java chez StarLoco : états pair/impair, `checkKrakenState`) et Gourlo
  1051 (n'invoque pas ses tonneaux 1080) ont 200 à 900 % de résistance partout ; le bot les tue par l'effet 141.
  Clé de carte abîmée dans le dump (carte brouillée, ex. 1789) : les clés de `data/map-keys-*.csv` passent d'abord.
  `recover_map_keys.py --only` réécrit tout le CSV : restaurer les autres lignes avec git.
- **Confort commun (12/12)** : valeurs dans `mods/server/mods.env` et `mods/client/mods.env`, jamais recopiées par jeu ;
  réglage d'un jeu = étiquette `[jeu]` ou `[écart]` (sinon `make check-confort` échoue). `export_server_options`
  (`scripts/env.sh`) exporte toute variable lue par `config.ini.example` : `TURN_READY_TIMEOUT`, absent de l'ancienne liste,
  n'a jamais été actif chez l'humain du 4/12 au 12/12. `DialogCondition` distingue la casse : `PG` = classe, `Pg` = don
  d'alignement (ignoré). Un numéro d'objet repris par un vrai objet n'est plus migré en quête (`migrate-db.sh` effaçait
  les parchemins 50043/50044 de la flotte à chaque démarrage).
- **Flavors (jeux sur le même moteur, 29/11)** : tout script qui source `scripts/env.sh` suit le jeu actif
  (`FLAVOR` > `.flavor` > `dofus`) ; les scripts Python lisent la base via `scripts/dofusbot/flavor.py#active_db`.
  `config.ini` : `realm/game.dbname = ${DB_NAME:-araknemu_clean}` (migré automatiquement par `sync-config.sh`).
  `make reset-db` n'efface **que** la base du jeu actif. Le code (Java, AS2, scripts) est commun : toute nouvelle
  mécanique = option au défaut neutre, activée par jeu dans `flavor.env`. Jamais de branche git par jeu.
  Le cache de langue Flash est commun aux clients : `start-client.sh` le vide quand le jeu change.
  Un agent teste un autre jeu sans couper le serveur de l'humain : JAR lancé depuis un dossier temporaire avec
  un `config.ini` aux ports 14444/15555 et `DB_NAME=araknemu_flotte` (puis `kill <PID>`, jamais `pkill`).

- **Dofus TemporiX (12/12)** : `flavors/temporix/`, Dofus 1.29 + règles Temporis (zaaps, tous les équipements et Dofus en
  drop, objets rayonnants, concasseur, Bouclier de l'Infini, marchands, donjons sans clef). Tableau règle -> option -> code :
  `docs/flavors.md` ; plan : `docs/temporix-plan.md`. Fichiers générés : `python3 -I scripts/build_temporix.py [--check]`
  (marchands, textes) et `build_temporix_drops.py` (réserve de drop). Serveur de test isolé : `DB_NAME=…_test
  ./scripts/test-server.sh start|stop <port>` (realm = port, jeu = port + 1111 ; exporte tout `flavor.env`).
  Écran de fin de combat : `modèle~quantité` seulement, donc jamais de nom doré là → message de chat (`AddItems`).
  Plafond de résistance : `PlayerFighterCharacteristics#get` est le seul point de vérité.
  Dofus : seulement sur les boss de donjon, dans leur salle (champ `boss` de `data/dungeons.json` -> table `DUNGEON_BOSS`,
  `build_dungeons.py`) ; équipements : `EQUIPMENT_DROP` % par objet possible et par monstre, x prospection/100 (13/12).

- **La Deuxième Flotte, île 1 (30/11)** : `flavors/flotte/content/ile-de-la-ferraille.json` (+ dossier de design `.md`).
  Les classes démarrent sur l'île (ex-île des Wabbits, carte 819 case 175) : `PLAYER_RACE` est la seule table `PLAYER*`
  que `reset-db.sh` accepte dans un calque SQL. Monstres/sorts 5001+, groupes 90001+, IA Groovy `server/scripts/ai/Fer*.groovy`
  (`fight.ai.scripts.path`, chargées au premier combat qui les utilise : modifier un `.groovy` exige `make restart`, erreurs seulement au combat → tester avec le bot :
  `FLAVOR=flotte REALM_PORT=14444 python3 -I scripts/bot.py run --max-group-ratio 3`, zone par jeu dans `dofusbot/bot.py#ZONES_BY_FLAVOR`).
  Le client ne connaît pas ces monstres/sorts : `MOD_FLAVOR_TEXTS` (calque `flavors/<jeu>/client/as2`, passé à
  `patch-client-mods.py --as2-extra`) fournit noms et niveaux. Liens entre cartes : beaucoup de bords n'ont pas de
  déclencheur dans StarLoco ; `build_flavor.py#island_links` les complète (case praticable la plus proche du bord).
  Instance de test sans couper le serveur de l'humain : JAR + `config.ini` (ports 14444/15555, `fight.ai.scripts.path`
  absolu) dans un dossier temporaire, `DB_NAME=araknemu_flotte` ; `GAME_PORT=15555` pour `move-character.py`.
  Base de test séparée quand le serveur de l'humain tourne : `FLAVOR=flotte DB_NAME=araknemu_flotte_test
  SEED=<checkout principal>/build/seed-araknemu.sql ./scripts/reset-db.sh --no-convert` (à supprimer ensuite).
- **Quêtes, traversées, donjons, île 2 (2/12)** : `npc.dialog.conditions` (`DIALOG_CONDITIONS=true` pour flotte) évalue
  `NPC_QUESTION.CONDITIONS` (`DialogCondition` : `PO=objet[,n]`, `PO!objet`, `QE=`/`QT=quête` en cours/finie, `PL>n`, `&`, `|`) ; actions PNJ ajoutées
  `ADD_OBJECTS`, `REM_OBJECTS`, `ADD_XP`, `ADD_KAMAS`, `SAVE_POS` ; fabrique d'objets de quête (type 24). Quêtes =
  `quests` du JSON (`build_flavor.py#expand_quests`), suivies par `QuestService` (`QUEST_TEMPLATE`, `PLAYER_QUEST`) et
  affichées dans « Tes quêtes » (`QL`/`QS`, actions `QUEST_START`/`QUEST_END`) ; **jamais** par des objets d'inventaire
  (refusé par l'humain le 2/12). `scripts/migrate-db.sh` (idempotent, appelé au démarrage) met la base à niveau ; donjons = `dungeon`
  (salles recyclées, `WIN_FIGHT_TELEPORT`) ; plusieurs îles = plusieurs JSON (`@arrival:<île>`, `@dungeon:<île>`).
  Île 2 : `content/terres-du-sel-a-vie.json`. Détails : `docs/flavors.md`. Test : `scripts/test-dialog.py`.
  **`sync-config.sh` (corrigé le 2/12)** ajoutait les clés en fin de fichier, donc dans `[admin]` : ignorées par le
  serveur (`fight.restoreLife.enabled`, `fight.criticalFailure.enabled` inactives chez l'humain). Il insère maintenant
  chaque clé dans sa section et déplace celles mal placées.
- **Îles 3 à 8 (3/12)** : une île = un JSON + un `.md` dans `flavors/flotte/content/` ; tableau, numérotation et options
  (`order`, `blocks`, `sun_links`, `label_side`, `give`) dans `docs/flavors.md`. Génération complète ~25 s ; une seule île :
  `python3 -I scripts/build_flavor.py --only <île>`. Aperçus : `render_map.py`, `render_gfx.py` (Pillow, **sans** `-I`).
  Test de tout le parcours (traversées, quêtes, entrée de donjon) : `scripts/test-islands.py`.
  IA : un monstre qui fuit doit cesser de fuir quand il est seul (`FerHealer`, combat sans fin le 3/12) ; le passeur parle
  d'abord de sa quête non finie, la traversée vient après.
  `PLAYER_STATS` est en base 32 (`b:2to` = 3000 de vitalité) : une valeur décimale donne des stats absurdes.
- **Îles en miroir et carte du monde (1/12)** : l'île est retournée gauche-droite (`mirror`, `origin` du JSON) et son
  décor Wabbit remplacé (`decor`) par `build_flavor.py` (bibliothèque `scripts/flavor_maps.py`) : `UPDATE maps`
  (mapData, places, clé vide, coordonnées) dans le SQL généré. Le client lit les cases dans ses fichiers de carte :
  `patch-client.sh` (client d'un autre jeu que dofus) appelle `flavor_maps.py`, qui écrit `<id>_<date>.swf` **en clair**
  (clé vide → `GDM|id|date|` → pas de « X ») avec l'en-tête du fichier d'origine. Le fond `backgroundNum` est retourné
  à l'affichage par `70-flavor-texts.as` (`MapHandler#build`, axe = (largeur - 1) x 53 / 2). Cases du JSON = cartes
  finales. Format d'une case : `flavor_maps.py#decode_cell` (aller-retour exact vérifié sur les 9135 cartes).
  Carte du monde : super-zone 10 (`getMapAreaInfos` détourné, `AREA.SUPERAREA_ID`), image `clips/maps/10.swf`
  dessinée par `python3 scripts/build_flavor_worldmap.py` (Pillow, **sans** `-I`) dans `flavors/<jeu>/client/files/`
  (copié tel quel dans le client du jeu).
  Sol **en pente** (slope ≠ 1) : le client affiche l'image n° slope sans rotation puis la retourne si gflip → en
  miroir, changer slope mais **pas** gflip (sinon double retournement : trous bleus dans l'herbe, vu en jeu le 1/12).
  **Garde-fous du décor remplacé** (`build_flavor.py`, échec de la génération sinon) : `check_decor` = le remplaçant
  tient dans la boîte de l'original + sa case + 12 px (tailles : `python3 -I scripts/gfx_bounds.py --client client <gfx…>`,
  lues dans `clips/gfx/o*.swf` sans ffdec) ; toute case qui reçoit un remplaçant devient non praticable (sinon le
  personnage s'y confond avec l'objet, vu le 1/12) ; `unblock_paths` retire l'objet (au lieu de bloquer) là où le
  blocage couperait un passage, une arrivée, le départ, un PNJ ou un placement de combat ; `check_layout` le vérifie.
  **PNJ visibles (2/12)** : `check_npcs_visible` refuse un PNJ dont plus de 25 % de la silhouette passe sous un décor
  (Portier de la Marmite caché par un pilier) et liste les cases dégagées proches.
  **Soleils (2/12)** : images 1030/4088 (jaune), 1029 (rouge), 745 (terrier à soleil) = `flavor_maps.py#SUNS`. Les
  anciennes sorties coupées laissaient 34 soleils morts. `tidy_suns` les retire (ou déplace sur un passage voisin sans
  soleil) ; `dead_suns` (dans `check_layout`) fait échouer la génération si un soleil n'a pas de passage, ramène sur
  la même carte ou est inatteignable (une case de passage ne se traverse pas) ; salles de donjon : aucun soleil.
  Toutes les îles ont `sun_links` (3/12, îles 1 et 2 : +49 soleils) : un soleil vers chaque voisine. Test réel : `test-suns.py`.
  **Soleils vers une voisine directe, du bon côté (5/12)** : liens d'origine non voisins (diagonale, `blocks`) ou posés
  sur un autre bord écartés ; `check_layout` échoue sinon (`far_links`, `facing` ; exception : `keep_links`).
  **Icônes d'objets** : `clips/items/<type>/<gfx>.swf` (`Item#iconFile`) → emprunter l'icône d'un objet d'un autre
  type ne s'affiche pas ; `build_flavor.py` génère `flavors/<jeu>/client/item-icons.txt` (copie vers
  `clips/items/<type>/<id>.swf`, faite par `patch-client.sh`) et donne `g = id` à ces objets seulement.
- **Maven JDK 17** : toujours `-P!checkerframework` (`mvn package -DskipTests=true` seul échoue sur Checker Framework). `JAVA_HOME=/opt/homebrew/opt/openjdk@17`.
- **Client `config.xml`** : `<connserver name="Local" ip="127.0.0.1" port="4444" />` **dans** `<conf>` ; `<server/>` racine ignoré ; garder `<dataserver url="data/" type="local" priority="3" />`.
- **FlashPlayerTrust** : `~/Library/Preferences/Macromedia/Flash Player/#Security/FlashPlayerTrust/dofus-local.cfg` doit contenir le chemin absolu de `client/`.
- **Paquets bénins** : `Ak0` (`UndefinedPacketException` après `ATK0`) et `Ag` (AskGift) sont normaux avec le client 1.29.1. Idem `CWJ`/`CWV` (carte du monde), `ScreenInfo` : non implémentés par Araknemu, sans impact. Ne pas masquer globalement `UndefinedPacketException`.
- **Noms de monstres « undefined » (cause réelle, 29/11)** : bug du client 1.29.1 (`DofusLoader#updateNextXtra`,
  `if (!(_aXtraList.length > 0 && cur[2])) continue;`) qui saute toujours le **dernier** fichier de la liste. En local,
  la liste vient de `for (k in VERSIONS.fr)` de `client/data/lang/versions.swf` (ordre inverse d'insertion) → `monsters`
  (déclaré en premier) n'est jamais chargé : ni `ANKXTRASO_M/MR/MSR.sol`, ni `monsters` dans les VERSIONS d'`ANKXTRASO.sol`.
  Corrigé par `scripts/patch-client-lang-versions.py` (appelé par `configure-client.sh`) : entrée factice
  `zzLastSkipped` énumérée en dernier ; sauvegarde `versions.swf.orig`. Vider le cache ne corrige pas ce bug.
- **Mods client (pipeline)** : `patch-client.sh` repart toujours des originaux de `build/client-orig/` (remplie depuis
  `*.orig` ou le fichier en place, seulement si le SHA-256 = `mods/client/originals.sha256`, jamais écrasée), applique
  les correctifs `FIX_*` puis `patch-client-mods.py`. Ce dernier compile `mods/client/as2/*.as` (1re ligne `// @always`
  ou `// @flag MOD_X`, prélude `_global.LDDF_CFG` = valeurs de `mods.env`) avec `ffdec -importScript` dans un SWF
  minimal, puis insère le DoAction obtenu dans `loader.swf` **avant** `dofus.DofusLoader.main(this)` (ajout de tag,
  aucun bytecode existant modifié, FPS inchangé). Le noyau `00-core.as` emballe `DofusLoader.prototype.initCore` :
  les mods s'installent (monkey-patching des prototypes, try/catch par mod, journal `_global.LDDF.log`) après le
  chargement de `core.swf`. Tous MOD_* à 0 → sortie identique au client « correctifs seuls ». Variables :
  `CLIENT_DIR`, `CLIENT_BACKUP_DIR`, `FFDEC_JAR` (depuis un worktree, pointer vers le checkout principal).
  Mods QoL (doc : `docs/client-mods.md`) : déplacements ×2 et animations plafonnées à 400 ms **en combat**, mode
  tactique systématique en combat (damier, sans touche ; T laissée libre pour l'humain), Espace = fin de tour / Prêt, X = mode créature, Entrée/Espace ferment la fin de combat, Entrée vend l'objet sélectionné chez un marchand (`MOD_SHOP_KEYS`), J = diagnostic clavier/file d'actions dans le chat
  (humain sur MacBook Air QWERTY ANSI : jamais de touches F ni de pavé numérique pour les raccourcis).
  `_global.API` n'existe qu'après `initCore` (file de DofusCore) : ne le lire qu'à l'usage. Ne pas fermer (closure)
  sur des variables locales en AS2 compilé par ffdec : passer par `_global.LDDF`.
  GKK : la fin d'une animation n'a pas d'identifiant (`GAC.applyEnd` / `MovieClip.end` -> `seq.onActionEnd()`) ;
  écourter une attente impose d'absorber la fin tardive (`21-fight-fast-anim.as`). Le serveur termine une action
  au GKK ou à sa durée (`Move` 300 ms/case, `Cast` 500 ms) : pas de blocage possible par le client.
- **Audit de nuit (5/12)** : IA scriptées — `clone()` partageait la liste d'actions entre monstres (pipeline qui
  grossit à chaque combat) et un `whether` imbriqué remontait au niveau supérieur (soigneur seul qui fuyait) :
  corrigé dans `GeneratorBuilder`/`AbstractScriptingAiBuilderFactory`, `FlotteAiScriptsTest` charge toutes les IA.
  Boss : `h:1` (`MAX_SUMMONED_CREATURES`, `max_summons`) sinon aucune invocation de monstre. XP des quêtes :
  `quest.rate.xp` (`RATE_QUEST_XP=50` pour flotte, exporté par `start-server.sh`). `GA;100` vers un joueur porte
  l'élément (tests amont adaptés). GT tardif ignoré, pas de soin en quittant le placement, cases de placement
  manquantes = case libre la plus proche (plus de tirage au hasard). Générateur : réponse « Parlons de la
  traversée. » chez les passeurs, déclencheurs vers la même carte écartés (`keep_internal`), arrivées hors
  passage, places de combat praticables (`room.places`), sous-zones neuves (`subareas`), icônes uniques entre
  îles, gardes soin/Fruit/articles. Options `--lenient`, `--content-dir`, `--out` (tests hors dépôt).
- **Fruits d'Écho consommables (5/12)** : Friandises (type 42) → `FruitItem` (`UsableFactory`, option
  `player.fruit.itemType`, `FRUIT_ITEM_TYPE=42` pour flotte) ; manger = `FruitService#eat` (bonus permanent dans
  `PlayerCharacteristics#feats`, remplace le précédent, table `PLAYER_FRUIT`, rechargé au `PlayerLoaded`). Fruit
  élémentaire = effet 700 sur le modèle (`"element"` dans le JSON) : `EffectsHandler#attackEffectId` convertit les
  dégâts 91-100 des **sorts** du mangeur (pas les armes). Affiché comme un bonbon : `FruitBuffEntry` envoyé en case 20
  (barre en haut), mod client `MOD_FRUITS` (texte de l'effet 700, élément dans le grimoire). Fenêtre d'objet,
  onglet Effets : plages du modèle (`MOD_ITEM_RANGES`, champ `lr` des objets écrit par `build_flavor.py`). Détails :
  `docs/flavors.md`. **Écouteurs uniques par classe** (`DefaultListenerAggregate`) : jamais
  `dispatcher().add(Evt.class, lambda)` sur un joueur (un 2e `SimpleListener` remplace le 1er ; le 6/12 il
  remplaçait la déconnexion → « The player is already loaded », chargement infini) : classe nommée. Amulettes droppables des îles 2-8 : +1 PA ; bottes des îles 3-8 : +1 PM (`migrate-db.sh` les donne aux exemplaires déjà possédés).
- **Passer son tour vite (4/12)** : Araknemu enchaînait `GTF`, `GTM`, `GTS` et l'action de l'IA dans la même
  milliseconde ; le `GTM` vide les files d'actions du client (`Game#onTurnMiddle` → `clearAllNextActions`) : lignes de
  dégâts perdues, déplacement en cours qui glisse au-delà de sa case (la durée serveur d'un `Move`, 300 ms × (cases + 1),
  est plus courte que l'animation ×0,75 : ~660 ms/case). Corrigé côté serveur par `fight.turn.clientReadyTimeout`
  (`TURN_READY_TIMEOUT=4000` dans les deux `flavor.env`, `ClientTurnReadyModule`) : après `GTF`, `GTR<id>` puis attente du
  `GT` de chaque joueur (comme l'officiel/StarLoco) ; un bot ou script protocole doit répondre `GT` à `GTR` (sinon 4 s
  par tour). Côté client : `MOD_FIGHT_TURN_SAFE` (`22-fight-turn-safe.as`) et tampon du chat vidé à chaque `GTF/GTM/GTS`.
  Restent connus (non corrigés) : `GKK` sans identifiant d'action (`TerminateTurnAction`), effets de fin de tour envoyés
  après `GTF`, pool de 4 threads au verrou non équitable (paquets d'un joueur traitables dans le désordre).
- **« Chargement de la carte… » bloqué ~40 s (4/12)** : au changement de carte Araknemu envoie `GDM` **puis** `GA;2`
  (`ChangeMap#start` ; StarLoco/officiel : `GA;2` d'abord). `GameActions#onActions` (type 2) met dans la file du perso
  `gfx.clear`, une attente de 50 ms puis le message (`CenterTextMap`, timer 40 s), retiré seulement par
  `DofusBattlefield#onMapLoaded` : carte construite en moins de 50 ms (fichier local, 60 FPS) → message affiché après
  et laissé 40 s. `MOD_MAP_LOADING_FIX` (`15-map-loading.as`) ne l'ouvre pas si `gfx.isMapBuild`.
- **Chat qui remonte en haut** : `ank.gapi.controls.ChatArea` (défini dans `loader.swf` **et** `modules/core.swf`)
  réécrit tout l'historique à chaque ligne ; avec Flash Player 32 `scroll` revient à 1 avant le test « lecteur près du
  bas ? ». `scripts/patch-client-chat-scroll.py` sauve/restaure `scroll` autour de la réécriture (insertion de bytecode
  AS2 avec recalcul des sauts ; sauvegardes `*.orig`). En cas de souci client : remettre les `.orig`.
- **Monstre affiché en plusieurs exemplaires (2/12)** : 6 sprites d'origine (1089 Marmiton, 1460, 1507, 1632 Tentacules,
  9001, 9077) ont des instances oubliées sur leur scène principale, à 260-540 px du vrai monstre (copies figées, pâles
  au survol du vrai). `FIX_SPRITE_GHOSTS` (`scripts/patch-client-sprite-ghosts.py [--check | --restore]`) les
  neutralise, aussi dans `clips.fps-orig/` et **avant** le 60 FPS (re-timing refait une fois). Le serveur n'y est pour rien.
- **Sort Dopeul** : « Invocation de Dopeul <classe> » = sort `1900 + id de classe` (Sacrieur 1911), à donner
  explicitement (le client l'affiche dans le grimoire même si le perso ne l'a pas → `Im1169` au lancement).
- **Cache de langue périmé** : le client lit les textes de langue dans ses caches Flash (`~/Library/Preferences/Macromedia/Flash Player/#SharedObjects/*/localhost/ANKLANGSO.sol` et `ANKXTRASO*.sol`), pas directement dans `client/data/lang`. Un cache vide (ex. `ANKXTRASO_M.sol` de 45 octets) avec des VERSIONS à jour n'est jamais rechargé. Correctif (client fermé, action humaine) : déplacer ces fichiers dans un dossier de sauvegarde, relancer le client et accepter le stockage local illimité si Flash le demande. Sauvegarde du 28/11 : `#SharedObjects/backup-lang-cache-20261128/`.
- **Rates (mod Jalon 3)** : `fight.rate.xp` / `fight.rate.drop` sont natifs Araknemu ; `player.rate.pods` est ajouté par le mod (`GameConfiguration.PlayerConfiguration#podsRate`, appliqué au total de pods dans `PlayerCharacteristics#pods`, défaut 1.0, valeur <= 0 -> 1.0). `config.ini` lit `${RATE_XP|RATE_DROP|RATE_PODS:-1.0}` ; `scripts/env.sh` source `flavors/<jeu actif>/flavor.env` (XP/drop ×20 pour dofus ; flotte : XP ×150, drop ×50 ; pods ×67). Surcharge ponctuelle : `RATE_PODS=1 make start`. Tests : `GameConfigurationTest`, `PlayerCharacteristicsTest`, `PlayerServiceTest`, `PvmXpProviderTest`, `PvmItemDropProviderTest`.
- **Vie restaurée après combat (mod)** : `fight.restoreLife.enabled` (défaut `false` = vanilla ; `flavors/dofus/flavor.env` met `RESTORE_LIFE=true`). À la sortie du combat (fin ou abandon), `StopFightSession` remet la vie au max ; un joueur mort (vie 0) reste mort,
  sauf avec `fight.restoreLife.dead` (défaut `false` ; `RESTORE_LIFE_DEAD=true` dans `flavors/flotte/flavor.env` : vie au max aussi après une défaite, 2/12). Tests : `StopFightSessionTest`, `GameConfigurationTest`. `RESTORE_LIFE=false make start` pour le vanilla.
- **Recompilation** : `make start` recompile si une source Java ou `pom.xml` est plus récente que le JAR (sinon un changement de code n'est pas pris en compte).
- **Conversion StarLoco (1.39.8) -> Araknemu (1.29.1)** : voir `scripts/convert_starloco.py` et `docs/conversion-report.md`.
  - Effets d'items/panoplies : seuls les IDs de `server/.../data/constant/Effect.java` sont acceptés (`Effect.byId` lève sinon, ex. `945`/`0x3b1`).
  - Sorts : 20 champs `|`, effets `;` (params `,`), `nb zones == nb effets + nb effets critiques`, portée `min <= max`.
  - Cartes : si `client/data/maps` existe, le client fait foi : on garde uniquement les cartes présentes dans le client, avec sa date et sa `mapData` déchiffrée par la clé StarLoco (XOR + checksum, cf. ArakneUtils), sinon par une clé retrouvée par cryptanalyse (`data/map-keys-recovered.csv`, versionné, produit par `scripts/recover_map_keys.py`, ~1-7 % de clés acceptées pouvant comporter quelques cellules fausses). Sinon la carte est écartée (sans quoi elle s'afficherait en noir). Lancer la conversion **après** avoir installé le client. Arrivées de téléport sur case bloquée recalées sur la plus proche praticable.
  - Drops : `MONSTER_REWARD_ITEM.RATE` est un entier (pourcentage) — borné dans `[1, 100]`.
- **Sélection de personnage (`ASNaN` / mauvais ID)** : le client 1.29.1 (code obfusqué « DCS » dans `ChooseCharacterSprite`) envoie `id + parseInt(reverse(ticket), 16) % (2*serverId+1)`. Avec un ticket de lettres aléatoires, ça donne `ASNaN` ou un ID décalé presque toujours (sélection qui « marche par chance »). Corrigé dans `TokenService` : ticket = 30 lettres + `[g-z]0` → décalage toujours 0 (`TokenServiceTest`). Les scripts protocole n'appliquent pas cette transformation : ils ne voient pas ce bug.
- **Objets inconnus du client** : le seed StarLoco (1.39) contient des modèles d'objets absents de `client/data/lang/swf/items_fr_*.swf` (ex. 11539-11761, panoplies Qu'Tan/Ilyzaelle). Un personnage qui en possède un est **déconnecté par le client** à l'entrée en jeu (« Connexion interrompue avec le serveur », aucune erreur serveur). `create-character.py` les écarte ; le convertisseur ne les filtre pas encore (drops/PNJ possibles).
- **Familiers (mod)** : Araknemu ne les gérait pas (aucune fabrique `PET` → `NoSuchElementException` au chargement de l'inventaire, emplacement 8 = `NullSlot`). Ajout de `PetSlot` (8) + `WearableFactory(SuperType.PET)` : un familier équipé applique ses caractéristiques ; ni nourriture, ni perte de vie, ni évolution. Tests : `PetSlotTest`, `InventorySlotsTest`.
- **Téléportation par la carte** : native pour un compte MJ (permissions non nulles) : `MapExplorer` envoie `BaMx,y`,
  Araknemu `GoToGeolocation`. Compte `test` créé avec `PERMISSIONS=1` par `reset-db.sh` ; `make gm` sinon.
- **Raccourcis perso du client** : stockés dans le SO `undefinedSHARED_OBJECT_SHORTCUTS` (login inconnu à l'init du
  KeyManager) ; l'humain a `NEXTTURN` = Espace et `SH0..SH4` = ` 1 2 3 4.
- **Client 60 FPS (29/11)** : la cadence est celle de l'en-tête de `loader.swf` (20 d'origine) ; les déplacements sont au temps
  réel (`Sprite#basicMove`, pas `min(dt, 50 ms)` → à 20 FPS les images de combat > 50 ms ralentissaient les déplacements),
  mais les timelines (sprites, sorts) et le code `onEnterFrame` (chiffres de dégâts `ank.battlefield.mc.Points`) vont ×3.
  Interpoler les sprites (lignes ou Catmull-Rom) n'apporte qu'un gain modeste : ~15 % des changements sont des remplacements
  de dessin non interpolables. Mesurer les vrais FPS : `patch-client-debug-console.py` puis `/console` et `/fps` en jeu.
  Re-timing (~4 min) sauté si `clips.fps-orig/clips_{sprites,spells}.stamp` correspond (code du script + réglages +
  nom/taille des fichiers) ; `--restore` les efface ; supprimer le tampon pour forcer.
  Patchs client par insertion : le nom de classe est dans ExportAssets, le code est le DoInitAction suivant.
- **Conditions PNJ** : sans `npc.dialog.conditions` (jeu dofus), les conditions de questions ne sont pas évaluées ; seule la question initiale est assignée au PNJ.
- **Bot (`scripts/bot.py` + `scripts/dofusbot/`)** : compte `bot` ajouté en base par le script (pas par `reset-db.sh`) ;
  `make reset-db` l'efface avec son perso, le prochain lancement recrée les deux. Spawn Cra = Incarnam 10300 case 320 ; route vers
  Astrub (14 cartes) par le graphe `MAP_TRIGGER` (bords de carte inclus). Case praticable = `movement > 1` (ArakneUtils
  `CellMovement#walkable`) — **`convert_starloco.py#decode_cells` utilise `> 0`** (recalage des arrivées de téléport possiblement
  faux sur les cases d'objets interactifs). Un téléport ne part qu'en fin de déplacement : arrivé sur un déclencheur, il faut en
  sortir puis y revenir. Araknemu met **tous** les sorts de classe dans le grimoire dès le niveau 1 (`SpellBookService#load`) :
  le bot n'utilise Flèche Enflammée (165) qu'à partir du niveau 6, comme en jeu normal.
- **Sorts du Crâ = solomonk.fr (30/11, validé en jeu)** : `scripts/solomonk_spells.py` récupère les 22 sorts du
  Crâ (6 niveaux) via l'AJAX du site (`get_spell_infos.php`, en-têtes `X-Requested-With` + `Referer` obligatoires)
  dans `data/solomonk/cra-spells.json` (+ .csv). Le convertisseur les applique **avant** les données du client
  (assertion : Flèche Enflammée niv. 1 = 4 PA, portée 1-3). Le client lisant ses propres sorts, le mod
  `MOD_SITE_SPELLS` (`mods/client/as2/60-site-spells.as`, généré par `scripts/gen-site-spells-as.py`) remplace
  niveaux, nom et description dans `DofusTranslator#getSpellText` ; les icônes restent celles du client (164 et 176
  renommés : Flèche Empoisonnée, Flèche Persécutrice). Mise à jour : scraper -> générateur -> `make patch-client`
  -> `make reload-data`. Perso de test : `create-character.py --race 9 --name "Cra Test"`.
- **Sorts = client 1.29.1 (30/11)** : StarLoco a les sorts **1.39** (ex. Flèche Enflammée 4 PA portée 1-3 au lieu de
  6 PA 1-5 : « vous visez à 5 alors que la portée est de 1 à 3 » en jeu ; 82 des 240 sorts de classe différaient,
  dont les 20 du Crâ). Le convertisseur lit `client/data/lang/swf/spells_fr_*.swf` (évaluateur de littéraux AS2
  `swf_lang_globals`, sans ffdec) : tout sort connu du client prend ses 6 niveaux et son nom ; StarLoco ne donne
  plus que le sprite et `SPELL_TARGET` (gardé seulement si la suite d'effets est identique). Sorts de classe et
  ordre d'apprentissage : `classes_fr_*.swf` (`G[classe].s`). Les invocations du client sont déjà en numéro de
  grade (pas de traduction niveau -> grade). 311 sorts StarLoco inconnus du client gardés tels quels.
  Test : `test-spell.py --spell 165 --level 1 --far` (vise à la portée max). `REALM_PORT=14444` pour une instance de test.
- **Invocations (Arakne, sort 370)** : le sort ne faisait rien car le monstre 246 manquait (`EntityNotFoundException:
  Monster 246 is not found` dans `server/logs/errors.log`, rien côté client). StarLoco remplit les grades absents par
  `-1` en fin de liste ; le convertisseur écartait tout le monstre (20 monstres, surtout des invocations). En plus, pour
  les effets 181/185/405, StarLoco lit le 2e paramètre comme un **niveau** (`getGradeByLevel`) et Araknemu comme un
  **numéro de grade** 1-indexé (`GradeSet#get`) : le convertisseur traduit niveau -> grade (valeur 1..n gardée telle
  quelle). Assertion : les invocations des sorts de classe et de parchemin visent un monstre/grade existant.
  Les ~160 invocations restantes vers des monstres absents sont des sorts WIP StarLoco ou 3 sorts de monstres
  (Tournesol Affamé, Robot Masse d'arme, Coffre Piégé) dont la cible est corrompue dans le dump. Test : `scripts/test-spell.py`.
- **Entrées de donjon (PNJ « Donner la clef et rentrer »)** : l'action StarLoco 15 (`map,cellule,clef,carte exigée`)
  est convertie en `REM_OBJECT clef,1,1` (réponse visible seulement avec la clef) + `TELEPORT` + `LEAVE`, appliqués
  dans l'ordre de la clé primaire (`LEAVE` < `REM_OBJECT` < `TELEPORT`). Araknemu ne sait pas vérifier la « carte
  exigée » (4e argument) : le convertisseur s'en sert pour réparer le dump. Exemple : chez Ernesto Rouste (Fungus,
  carte 11927), le dump proposait la réponse 4580 des Blops, d'où une entrée chez les Blops. Règle : réponse d'un
  autre donjon, ou unique réponse sans action (DV / « trousseau de clefs » 1.39), remplacée par l'entrée orpheline
  de la carte (Fungus 766, Kitsounes 2577, Abraknyde 2927). Copies du PNJ hors de l'entrée (labyrinthes) rendues
  muettes. Questions initiales StarLoco `carte,question|…` (un modèle sur plusieurs cartes) lues par carte
  (PNJ des Blops). Assertion : chaque entrée n'est proposée que depuis sa carte. Restent cassés dans le dump :
  Donjon Ensablé (2944, dialogue qui n'y mène pas), Forgerons (carte 2085 absente du client), labyrinthes
  (actions StarLoco 16/981 non converties). Outils : `test-npc-response.py`, `move-character.py`, `give-items.py`.
- **Chat amélioré (`MOD_CHAT`, 30/11, validé en jeu)** : le serveur ajoute l'élément en 3e champ de `GA;100`
  (`cible,valeur,élément`, ordinal d'`Element` : 0 neutre, 1 terre, 2 eau, 3 air, 4 feu ; dégâts via
  `DamageApplier`, soins du vol de vie via `StealLifeHandler` ; ignoré par le client d'origine).
  `mods/client/as2/56-chat.as` regroupe LOST_LP / WIN_LP / NOCHANGE_LP d'une attaque, une ligne par entité :
  « X perd Z (A+B) PDV. » (total noir, parts colorées), un seul effet sans parenthèses ; « attaque avec <arme> »
  (accessoire 0 du sprite) ; police du style `ChatTextArea` ×`CHAT_FONT_SCALE`. Tests : `ActionEffectTest`,
  `SendFighterLifeChangedTest`.
- **Marchands des îles (6/12)** : un PNJ par île (`9004`…`9074`, `"store": "spell_scrolls"`, `build_flavor.py#STORES`)
  vend les 26 parchemins de sort du client (sorts spéciaux de classe, maîtrises d'armes, invocations) + 2 parchemins
  propres au jeu (Boomerang perfide 50043, Marteau de Moon 50044 : `"learns_spell"` du JSON, 8/12) à 10 000 kamas et
  rachète les ressources au prix plein (`economy.npc.resourceSellPriceMultiplier`, `RESOURCE_SELL_RATE=1.0` pour flotte ;
  affichage client : `MOD_RESOURCE_SELL_PRICE`). Le convertisseur met le sort appris dans l'effet 604 des parchemins
  (StarLoco le gardait dans `objectsactions`) ; `PG=n` (classe) vérifié à l'utilisation si `player.item.useConditions`
  (`ITEM_USE_CONDITIONS=true` pour flotte). Le client affiche le prix d'achat de ses données de langue : `ft.IP`
  (mod de textes) le remplace. Détails : `docs/flavors.md`. Test : `scripts/test-npc-store.py`.
- **Sort baissé d'un niveau (8/12)** : bouton « - » du grimoire (`MOD_SPELL_DOWNGRADE`, `43-spell-downgrade.as`) →
  paquet ajouté `SD<sort>` → `DowngradeSpell` / `SpellBookEntry#downgrade` (points rendus : niveau N = N - 1),
  option `player.spell.downgrade` (`SPELL_DOWNGRADE=true` dans les deux `flavor.env`, défaut `false`). Réutilise
  l'évènement `SpellUpgraded` (envoi `SUK` + stats, sauvegarde). Tests : `DowngradeSpellTest`, `SpellBookEntryTest`.
- **Armes non dégressives (8/12, mod)** : Araknemu réduit dégâts, vol de vie et soins de 10 % par case d'éloignement
  du centre de la zone (`EffectsUtils#applyDistanceAttenuation`, appelé via `AbstractAttenuableAreaEffectHandler` :
  `DamageHandler`, `StealLifeHandler`, `HealHandler`), armes comprises (bâton `Tb` = 3 cases, marteau `Xb` = 4 cases
  hors lanceur). Option `fight.weapon.areaAttenuation` (défaut `true` = vanilla ; `WEAPON_AREA_ATTENUATION=false` dans
  `mods/server/mods.env`, tous les jeux) : une `CastableWeapon` frappe à distance 0 partout ; sorts inchangés. Passée
  par `CommonEffectsModule(fight, bool)`. Tests : `WeaponAreaAttenuationTest`, `GameConfigurationTest`.
- **Défis de combat (13/12, mod)** : 1 ou 2 par combat contre des monstres, bonus d'XP et de butin (StarLoco) si réussis,
  dans tous les jeux (`fight.challenges.enabled`, `CHALLENGES=true` dans `mods/server/mods.env`). Liste, bonus, faisabilité
  et boss exclus : enum `PvmChallenge` ; faits du combat : `PvmChallengeFacts` ; suivi : `PvmChallengesModule` (les classes
  `Challenge*` d'Araknemu = duels entre joueurs). Paquets `Gd…`, `GdOK`/`GdKO`, `Gdi` (clic sur l'icône). Un défi de fin de
  tour est ignoré pour un tour où il est irréalisable (position, PM ou PA perdus). Le tour du coup final est contrôlé comme les
  autres (`TurnStopped` arrive alors que `fight.active()` est déjà faux) ; effets lancés, pièges et glyphes compris :
  `EffectsHandler#apply` -> `PvmChallengesModule#onCast`. Détails : `docs/confort.md`.
- **Banque (correctif serveur)** : la réponse PNJ `BANK` (question 318, réponse 259) échouait toujours (« Player is busy ») car
  le dialogue restait ouvert ; `OpenBank#apply` ferme d'abord l'interaction en cours (`DV` puis `ECK5`). Test : `OpenBankTest`.
