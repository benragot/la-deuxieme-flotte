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
- Arrêt du serveur : `pkill -f jar-with-dependencies` (ce motif ne vise que le JAR Araknemu).
- Makefile : cibles documentées par `## description` (affichées par `make help`) ; prérequis internes
  préfixés `_` ; **pas** de cible avec `rm -rf` ou `mv` sur variables (bloquées par le contrôle de sécurité,
  et dangereuses) : documenter la procédure manuelle dans `CLAUDE.md` à la place.
- Les cibles `run` et `client` lancent Flash : réservées à l'humain, ne jamais les exécuter.
- `start-client.sh` et `install-flash.sh` : écrits pour l'humain, jamais exécutés par un agent.
- Nouveau script → l'ajouter à la section « Commandes exactes » de `CLAUDE.md` (et au Makefile si utile).
