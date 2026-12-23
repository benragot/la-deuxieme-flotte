---
paths:
  - "scripts/*.sh"
  - "Makefile"
---

# Scripts shell et Makefile

- Chaque script : `#!/usr/bin/env bash`, `set -euo pipefail`, `source "$(dirname "$0")/env.sh"` pour
  `ROOT`, `JAVA_HOME`, `SERVER`, `DB_*`. Pas de chemins absolus en dur hors `env.sh`.
- Idempotence : un script relancé ne casse rien (sauvegarde `.bak` une seule fois, vérification des ports
  occupés avant démarrage, `CREATE … IF NOT EXISTS`).
- MariaDB : admin par `mariadb -e "…"` (unix_socket, sans `-u root`) ; l'application utilise
  `araknemu_clean@127.0.0.1` / `localhost`.
- Arrêt du serveur : `pkill -f jar-with-dependencies` (ce motif ne vise que le JAR Araknemu, mais **toutes** ses instances : celle de
  l'humain et les serveurs de test ; un serveur de test s'arrête par `test-server.sh stop`).
- Makefile : cibles documentées par `## description` (affichées par `make help`) ; prérequis internes
  préfixés `_` ; **pas** de cible avec `rm -rf` ou `mv` sur variables (bloquées par le contrôle de sécurité,
  et dangereuses) : écrire la procédure manuelle en commentaire dans le script à la place.
- Les cibles `run`, `client` et celles nommées d'après `flavors/` (`dofus`, `flotte`, `temporix`) lancent Flash : réservées à l'humain, ne jamais les exécuter.
- `start-client.sh` et `install-flash.sh` : écrits pour l'humain, jamais exécutés par un agent.
- Nouveau script → usage complet en tête du fichier (et cible Makefile si utile). Testeur réseau : une ligne dans le tableau de
  `protocole-scripts.md`. `CLAUDE.md` seulement si **toutes** les sessions s'en servent.
- `start-server.sh` appelle `sync-config.sh` (toute clé de `config.ini.example` absente de `config.ini` est insérée **dans sa section**,
  jamais écrasée : en fin de fichier elle tombait dans `[admin]` et le serveur l'ignorait) et `migrate-db.sh` (idempotent).
- Données de jeu périmées : `reset-db.sh` note l'empreinte des sources (`data_sources_id`, `env.sh`) dans le commentaire de la table `maps` ;
  `make start` et `make <jeu>` avertissent si elle diffère (`warn_old_data`), sans rien recharger. Nouvelle source de données : l'y ajouter.
- `start-client.sh` vide le cache de langue, commun à tous les jeux, quand le client est fermé.
- `scripts/server-linux.sh`, `env.sh`, `start-server.sh`, `reset-db.sh`, `migrate-db.sh` tournent aussi sous Linux (serveur en ligne, `docs/en-ligne.md`) :
  pas de `sed -i ''`, `cp -c`, `open` dans ces fichiers. Archive faite sur le Mac : `COPYFILE_DISABLE=1`, sinon des `._x.sql` sont exécutés.
- Test shell : `! commande` n'arrête pas un script `set -e` ; écrire `if commande; then … exit 1; fi`.
- Lanceurs des amis (`mods/client/launcher/`), vérifiés avec le vrai lecteur Adobe : le fichier FlashPlayerTrust doit être en UTF-8 **avec BOM**
  (sinon un chemin accentué, « Téléchargements », bloque la connexion), et sur Mac les accents y sont sous forme décomposée (`UTF-8-MAC`).
  Windows : pas de `Start-Process -ArgumentList` (espace ajouté après le chemin, le jeu ne s'ouvre pas) mais `& $app $loader`.
