# La Deuxième Flotte — serveur Dofus 1.29.1 local & moddable (Araknemu)

**Où est le reste ?** Les pièges connus sont dans `.claude/rules/` (chargés quand on touche aux fichiers concernés), le
détail des features dans `docs/`, les options de chaque outil en tête de son script. Ne rien ajouter ici qui ne serve
pas à **toutes** les sessions : un nouveau piège va dans la règle du domaine.

**Session principale = orchestrateur** : elle planifie, délègue le travail à des sous-agents en arrière-plan et reste disponible pour
l'humain (`.claude/rules/04-orchestrateur.md`). Un sous-agent, lui, fait le travail confié sans redéléguer.

## Architecture du dépôt

| Chemin | Rôle | Versionné ? |
|---|---|---|
| `server/` | Sources Araknemu (monorepo, `.git` supprimé) — source : `https://github.com/Arakne/Araknemu` @ `1fa31525f8976b81192a026390ac5b10cdcc8857` (2024-07-28) | oui |
| `server/config.ini.example` | Modèle de configuration locale | oui |
| `server/config.ini` | Config locale (identifiants DB) | **non** |
| `scripts/` | Build, reset DB, démarrage serveur, convertisseur StarLoco, config client, bot (`bot.py` + `dofusbot/`) | oui |
| `mods/sql/` | Scripts SQL de mods **idempotents**, appliqués après le seed. Ne touchent JAMAIS `ACCOUNT` ni `PLAYER*` | oui |
| `mods/server/mods.env` | Confort serveur commun à tous les jeux (chargé après `flavor.env`). Tableau : `docs/confort.md` | oui |
| `mods/client/` | Mods client Flash : `mods.env` (flags), `as2/*.as` (code AS2 injecté), `originals.sha256` (SWF d'origine) | oui |
| `flavors/<jeu>/` | Un jeu : `flavor.env` (base, dossier client, rates, options), `client.env` (surcharges de `mods.env`), `sql/`, `content/`, `client/` | oui |
| `data/` | Données sources des générateurs : `dungeons.json`, clés de cartes, sorts de solomonk | oui |
| `docs/` | Documentation des features et rapport de conversion | oui |
| `.flavor` | Jeu actif, écrit par `make use F=…` (absent = `dofus`) | **non** |
| `build/clients/<jeu>/` | Client d'un jeu autre que `dofus` : clone APFS de `client/` (`make flavor-client`) | **non** |
| `build/seed-araknemu.sql`, `build/conversion-report.md` | Seed généré par `scripts/convert_starloco.py` et son rapport | **non** |
| `build/client-orig/` | Sauvegarde intacte des 3 SWF patchés (créée une fois par `patch-client.sh`) | **non** |
| `tools/ffdec/` | JPEXS ffdec 26.5.0, compilateur AS2 CLI (`scripts/install-ffdec.sh`) | **non** |
| `tools/Flash Player.app` | Flash Player Projector 32.0.0.403 | **non** |
| `client/` | Client Dofus 1.29.1.2 (fourni par l'humain) | **non** |
| `reference/starloco-game/` | Dump StarLoco-Game (`https://github.com/StarLoco/StarLoco-Game` @ `038dd961`) | **non** |
| `logs/` | Logs serveur / build | **non** |

## Règles et skills Claude

Toujours chargées : `00-methode.md`, `01-fin-de-jalon-autonome.md`, `02-ponytail.md`, `03-portee-et-mise-en-ligne.md`
(**toute demande vaut pour tous les jeux et, si besoin, le serveur en ligne**), `04-orchestrateur.md`, `confort-partage.md` (où ranger un réglage). Chargées selon les fichiers lus (les lire soi-même si on travaille sur le sujet sans ouvrir ces fichiers) :

| Règle (`.claude/rules/`) | Pièges de |
|---|---|
| `serveur-java.md` | code Araknemu, tours de combat, écouteurs, IA, familiers, défis, banque, `config.ini` |
| `client-flash.md` | correctifs et mods du client, 60 FPS, cache de langue, chat, écran large |
| `conversion-donnees.md` | StarLoco -> Araknemu, sorts, invocations, cartes, donjons, objets inconnus du client |
| `flavors.md` | îles de La Deuxième Flotte, quêtes, miroir, soleils, icônes, fruits, marchands, Dofus TemporiX |
| `protocole-scripts.md` | scripts réseau, bot, testeurs (liste complète) |
| `scripts-shell.md` | scripts shell, Makefile, synchronisation de la configuration |

Skills : `jalon` (vérifier + commiter + fusionner + rendre la main), `reconstruire-donnees` (convertisseur, reset DB),
`mod-gameplay` (paramètre configurable testé), `diagnostic-jeu` (bug vu en jeu → preuves), `client-protocole`
(scripts/bots réseau headless).

## Jeux (flavors)

- Trois jeux sur le même moteur : `dofus` (défaut), `flotte` (La Deuxième Flotte), `temporix` (Dofus TemporiX). Une base et
  un client par jeu, **un seul code** sur `main` : jamais de branche git par jeu. Détails : `docs/flavors.md`.
- Jeu actif : variable `FLAVOR` > fichier `.flavor` > `dofus`. Tout script qui source `scripts/env.sh` le suit ; les scripts
  Python lisent la base via `scripts/dofusbot/flavor.py#active_db`. `make reset-db` n'efface que la base du jeu actif.
- Toute nouvelle mécanique = option au défaut neutre ; confort -> `mods/server/mods.env` / `mods/client/mods.env`, règle d'un
  jeu -> `flavors/<jeu>/`, étiquette `[jeu]` ou `[écart]` (sinon `make check-confort` échoue).

## Commandes

`make` affiche l'aide. Humain : `make dofus` / `make flotte` / `make temporix` (choisit le jeu, (re)démarre le serveur si besoin,
ouvre le client), `make run`, `make client`, `make stop`, `make status`, `make logs`, `./scripts/install-flash.sh`,
`./scripts/start-client.sh`.

**Commande donnée à l'humain** : toujours précédée du dossier du projet, en une ligne copiable :
`cd /Users/benjaminragot/la-deuxieme-flotte && make temporix`. Le terminal de l'app s'ouvre dans la copie de travail de la session
(sans `client/` ni `build/`) ; `make <jeu>`, `run`, `client` et `use` s'y relancent seuls dans le dossier du projet, pas les autres.

**Agents : ne jamais lancer `make dofus`, `make flotte`, `make temporix` (une cible par dossier de `flavors/`), `make run` ni
`make client`** (ils ouvrent Flash). Autorisés : `make start|stop|restart|status|login|smoke|bot|bot-run|build|test T=…|convert`,
`make reload-data` (serveur arrêté ; garde les personnages), `make reset-db` (serveur arrêté ; **efface les personnages** : demander avant).

```bash
./scripts/build.sh                     # mvn package -DskipTests -P!checkerframework (JDK 17)
./scripts/test.sh NomDuTest            # tests JUnit ciblés (plusieurs : 'A,B')
make start | stop | restart | status   # serveur en arrière-plan ; start recompile si une source Java est plus récente que le JAR
make smoke                             # boot + login puis arrêt (code d'échec si erreur ; refuse si le serveur tourne)
make login                             # login test/test (serveur lancé) ; puis python3 -I scripts/smoke-game.py (entrée en jeu, pods)
make use F=flotte                      # change de jeu (serveur arrêté) ; FLAVOR=flotte <commande> pour une commande ponctuelle
make reload-data                       # reconvertit et recharge les données de jeu, personnages conservés
make reset-db                          # recrée la base du jeu actif : conversion, schéma, seed, mods/sql, compte test
make check-confort                     # échoue si un réglage de confort reste isolé dans un jeu
make patch-client | unpatch-client     # correctifs et mods du client (docs/client-mods.md) | tout remettre d'origine
make flavor-client                     # crée et patche le client du jeu actif
make gm                                # compte test maître de jeu (téléportation : Maj + double-clic sur la carte)
FLAVOR=flotte DB_NAME=araknemu_flotte_test ./scripts/test-server.sh start|stop 14444   # serveur de TEST isolé (jeu = port + 1111)
./scripts/deploy-server.sh root@IP | package-client.sh IP   # serveur en ligne et zip du client pour les amis (docs/en-ligne.md)
python3 -I scripts/bot.py run --fights 10   # bot autonome (make bot-run FIGHTS=…)
head -60 scripts/<outil>               # usage complet des autres outils (pas --help : plusieurs le prennent pour un lancement)
```

**Si le serveur de l'humain tourne** (`make status`), un agent teste sur un serveur et une base de **test**, arrêtés par
`test-server.sh stop` : `pkill -f jar-with-dependencies` et `make stop` coupent **tous** les serveurs, celui de l'humain compris.
Base de test : `FLAVOR=<jeu> DB_NAME=araknemu_<jeu>_test SEED=<checkout principal>/build/seed-araknemu.sql
./scripts/reset-db.sh --no-convert`, à supprimer ensuite. Les scripts de test qui effacent des données refusent une base dont le
nom ne contient pas `_test`.

## Base de données

- MariaDB Homebrew `127.0.0.1:3306`, admin via `unix_socket` (`mariadb -e "..."`, sans `-u root`).
- Bases : `araknemu_clean` (dofus), `araknemu_flotte`, `araknemu_temporix` ; utilisateur dédié `araknemu_clean@127.0.0.1` /
  `localhost`. Ne jamais toucher aux autres bases (une ancienne `araknemu` existe).
- Toute modification de la base passe par un script versionné (`scripts/reset-db.sh`, `mods/sql/*.sql`, `flavors/<jeu>/sql/`).
  Jamais de SQL manuel non rejouable. `scripts/migrate-db.sh` (idempotent, au démarrage) met à niveau une base existante.
- Compte de test local : `test` / `test` (hash `plain`, Araknemu le re-hash en argon2 à la première connexion).

## Garde-fous (non négociables)

1. **Aucune interface graphique** : ne jamais lancer `Flash Player.app`, `scripts/start-client.sh`, `open ...`, `osascript`, ni automatisation clavier/souris. L'humain lance et teste le client.
2. **Git** : rien de `client/`, `tools/`, `reference/`, `logs/`, `build/`, `server/target/`, `server/config.ini`, `*.db`, `*.zip`, `*.dmg` n'est commité. Un commit vérifié par jalon.
3. **Jalons** : s'arrêter pour validation humaine en jeu avant tout mod gameplay.
4. **Diagnostic par preuves** : lire le code Java et les logs réseau réels avant d'agir.

## Pièges de toutes les sessions

- **Maven JDK 17** : toujours `-P!checkerframework` (`mvn package -DskipTests=true` seul échoue sur Checker Framework). `JAVA_HOME=/opt/homebrew/opt/openjdk@17`.
- **`config.ini`** : le parseur INI d'Araknemu garde les guillemets littéralement → valeurs **sans guillemets**.
- **Paquets bénins** : `Ak0` (`UndefinedPacketException` après `ATK0`), `Ag` (AskGift), `CWJ`/`CWV` (carte du monde) et `ScreenInfo`
  sont normaux avec le client 1.29.1, sans impact. Ne pas masquer globalement `UndefinedPacketException`.
- **Python** : `python3 -I`, sauf les scripts à numpy ou Pillow (`recover_map_keys.py`, `build_flavor_worldmap.py`, `render_map.py`,
  `render_gfx.py`, `measure-smoothness.py`) : **sans** `-I`.
- **Fichiers générés** (`flavors/*/sql/1*.sql`, `mods/sql/020-dungeons.sql`, `70-flavor-texts.as`, `58-item-ranges-data-NN.as`,
  `60-site-spells.as`, `docs/temporix-drops.md`, `docs/conversion-report.md`…) : modifier la source puis relancer le générateur nommé en tête du fichier.
- **Worktree** : `client/`, `tools/`, `build/` n'existent que dans le checkout principal ; y pointer `CLIENT_DIR`, `CLIENT_BACKUP_DIR`,
  `FFDEC_JAR`, `SEED` (en lecture ; patcher un client = sur un clone).
