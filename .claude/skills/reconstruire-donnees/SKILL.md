---
name: reconstruire-donnees
description: Modifier ou corriger les données du jeu (cartes, sorts, items, monstres, groupes, drops, PNJ, téléports) via le convertisseur StarLoco→Araknemu et les mods SQL, puis reconstruire et vérifier la base du jeu actif. À utiliser pour toute erreur de preload au boot, carte noire, sort cassé, monstre absent, ou ajout d'un mod de données.
---

# Reconstruire les données du jeu

Lire d'abord `.claude/rules/conversion-donnees.md` (formats et pièges déjà connus).

## 1. Localiser la cause par preuves
- Erreur au boot : `grep -nE "ERROR|FATAL|Exception" logs/server.log | head` puis la trace complète ;
  identifier la table et l'ID fautifs, lire le loader/transformer Java correspondant
  (`server/src/main/java/fr/quatrevieux/araknemu/data/**/transformer`, `data/living|world/repository`).
- Donnée erronée en jeu : interroger la base (`mariadb araknemu_clean -e "SELECT … WHERE ID=…"`) et le dump
  source (`grep -n "… " reference/starloco-game/game.sql`) pour comparer.
- Carte : vérifier la présence de `client/data/maps/<id>_*.swf` et le statut dans `docs/conversion-report.md`.

## 2. Corriger dans le convertisseur (jamais en base)
- Modifier `scripts/convert_starloco.py` : règle de nettoyage + compteur `stats.drop/fix` + **assertion**.
- Ajout de contenu propre au serveur (pas une conversion) : `mods/sql/NNN-nom.sql` idempotent, sans
  `ACCOUNT`/`PLAYER*`. Contenu d'un seul jeu : `flavors/<jeu>/` (`.claude/rules/flavors.md`).

## 3. Convertir et contrôler
```bash
python3 -I scripts/convert_starloco.py        # échoue si une assertion casse
shasum build/seed-araknemu.sql                 # relancer une 2e fois : même empreinte (déterminisme)
```
Relire le diff de `docs/conversion-report.md` : les chiffres doivent bouger seulement là où on l'attend.

## 4. Recharger la base
`make reload-data` (serveur arrêté) recharge les données en gardant les personnages : c'est le cas normal. La recréation complète
ci-dessous **efface les personnages** : demander d'abord à l'humain si des personnages existent (`make status`) et s'il accepte de les perdre.
```bash
make stop
make reset-db          # ou ./scripts/reset-db.sh --no-convert si le seed est déjà à jour
make smoke             # boot + login, échoue sur ERROR/FATAL
```
Vérifier les `COUNT(*)` affichés par `reset-db.sh` par rapport au rapport.

Correction commune (convertisseur, `mods/sql`) : vérifier dans **chaque** jeu, sur une base de test par jeu si le serveur de l'humain tourne
(`CLAUDE.md`). `reload-data` ne recharge que la base du jeu actif : le lancer pour chacun (`FLAVOR=<jeu> make reload-data`).

## 5. Clés de cartes (rare)
Uniquement si de nouvelles cartes client manquent de clé :
`python3 scripts/recover_map_keys.py` (sans `-I`, ~15 min, en arrière-plan ; `--only 1234,5678` pour cibler, les autres lignes du CSV sont gardées ;
`--benchmark N` pour mesurer sur des cartes à clé connue avant de changer l'algorithme). Puis reconvertir.

## 6. Clore
Skill `jalon` (commit `fix(db): …` / `feat(db): …`, incluant `docs/conversion-report.md`).
