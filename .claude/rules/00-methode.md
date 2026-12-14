# Méthode de travail (toujours applicable)

Leçons tirées de la première session (jalons 0 à 3). Elles complètent les garde-fous de `CLAUDE.md`.

## Preuves avant action
- Un bug signalé « en jeu » se diagnostique avec trois sources réelles : `logs/server.log` (ou `server/logs/`),
  `server/logs/game.log` (tous les paquets de jeu, combats compris ; jours passés : `server/logs/AAAA-MM/game-*.log.gz`), et le code Java du handler concerné.
  Pas de correctif « au feeling ».
- Avant d'annoncer un résultat chiffré (« 147 clés récupérables »), **valider sur un échantillon par la vraie
  chaîne** (ex. déchiffrer avec `decrypt_map_data` + checksum, booter le serveur). Leçon : un test de jeu de
  caractères base64 acceptait du texte hexadécimal → faux positif annoncé puis retiré.
- Si une hypothèse s'avère fausse : le dire franchement, annuler les changements non commités, repartir.
- Distinguer « vérifié par moi » (smoke, test JUnit, requête SQL) de « à vérifier par l'humain en jeu ».

## Toujours finir par « Comment tester » (exigence de l'humain, 29/11/2026)
- **Chaque** réponse qui livre ou modifie quelque chose se termine par une section **« Comment tester »** :
  étapes numérotées, commandes exactes (bloc `bash`, dans quel dossier), gestes dans le jeu (où aller, quoi
  cliquer, quelle touche), ce qu'on doit voir si ça marche, et comment revenir en arrière si ça casse.
- Une liste « à vérifier » sans les gestes pour lancer le test ne suffit pas. Le skill `jalon` applique cette règle.

## Rien de graphique, jamais
- Interdit : `Flash Player.app`, `scripts/start-client.sh`, `make run`, `make client`, `make dofus`, `make flotte` (toute cible nommée d'après `flavors/`), `open …`, `osascript`,
  automatisation clavier/souris, outils computer-use sur le client.
- Pour vérifier un comportement en jeu sans client : scripts protocole (`scripts/smoke-login.py`,
  `scripts/smoke-game.py`) ou tests JUnit. Sinon, donner à l'humain une **check-list de test manuel précise**.
- Toute action sur les caches Flash (`~/Library/Preferences/Macromedia/...`) exige que Flash soit fermé :
  vérifier avec `pgrep -x "Flash Player"` et demander à l'humain en cas de doute.

## Données et base
- Une modification de données = un changement dans un script versionné (`scripts/convert_starloco.py`,
  `scripts/reset-db.sh`, `mods/sql/*.sql`), puis rejeu. Jamais de `UPDATE` manuel.
- `make reset-db` **efface les personnages** de l'humain (ex. « Agygu ») : demander avant, serveur arrêté.
- Ne jamais toucher la base `araknemu` (ancienne) ni d'autres bases ; seulement `araknemu_clean`.

## Jalons et commits
- Un jalon = livrable vérifié (build + tests ciblés + smoke) puis **un** commit Conventional Commits en anglais
  (`feat(db): …`, `fix(mod): …`, `docs: …`), puis arrêt pour validation humaine avant tout mod gameplay.
- Avant de commiter : `git status --short` et vérifier qu'aucun chemin ignoré (`client/`, `tools/`,
  `reference/`, `build/`, `logs/`, `server/target/`, `server/config.ini`) n'apparaît.
- Utiliser le skill `jalon` pour la check-list complète.

## Outils et commandes
- Écrire/modifier des fichiers avec les outils Write/Edit plutôt que des heredocs shell longs : les heredocs
  complexes, `rm -rf` dans le Makefile et les `mv` sur variables sont bloqués par le contrôle de sécurité.
- Python : `python3 -I` pour les scripts du dépôt, **sauf** `recover_map_keys.py` (numpy est dans le
  site-packages utilisateur, invisible sous `-I`).
- Les commandes longues (> 2 min : conversion, cryptanalyse, build complet) tournent en arrière-plan.
- Répondre à l'humain en français.
- Vocabulaire pour l'humain : dire « le client » (« ferme le client », « relance le client », « la fenêtre du jeu »),
  jamais « Flash », « Flash Player » ou « Projector », qu'il ne comprend pas. Donner le geste concret si utile :
  fermer = cliquer sur la fenêtre du jeu puis ⌘ Cmd + Q. « Flash » reste réservé aux docs, scripts et commits.
- Clavier de l'humain : MacBook Air QWERTY ANSI, sans touches F ni pavé numérique → raccourcis en lettres.
