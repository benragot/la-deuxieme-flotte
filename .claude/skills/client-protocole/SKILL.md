---
name: client-protocole
description: Écrire ou étendre un script Python qui joue le rôle du client Dofus 1.29.1 par le réseau (login, entrée en jeu, déplacement, dialogue PNJ, combat, bot de test) pour vérifier un comportement serveur sans client graphique. À utiliser pour tout test « en jeu » automatisable ou un bot de combat.
---

# Client protocole headless

Lire `.claude/rules/protocole-scripts.md`. Base existante : `scripts/dofusbot/net.py` (connexion, paquets),
`scripts/dofusbot/testkit.py` (socle des testeurs) et `scripts/smoke-game.py` (realm → jeu → personnage → `GC1`).

## 1. Capturer le vrai flux d'abord
Ne pas deviner le format d'un paquet. Deux sources :
- le code Araknemu : parseur `network/game/in/**` (format attendu) et `network/game/out/**` (`toString()` des
  paquets envoyés) ;
- une capture réelle : l'humain joue avec le serveur en `--debug`, on lit `server/logs/network-debug.log`.

## 2. Écrire le script
- Fichier `scripts/<nom>.py`, docstring avec usage, arguments `utilisateur mot_de_passe` par défaut `test test`.
- Partir de `dofusbot/testkit.py` (ou `dofusbot/net.py` pour un simple échange) plutôt que de recopier l'entrée en jeu.
- Timeouts explicites, attente par préfixe de paquet, sortie `OK : …` / `ÉCHEC : …` et code retour 0/1.
- Personnage : un script qui **agit** (bouge, combat, achète) utilise un personnage de test dédié, créé par
  le protocole si absent — jamais le personnage de l'humain.
- Déplacements : le chemin doit être valide case par case ; décoder les cellules de la carte avec la logique
  de `scripts/convert_starloco.py` (`decode_cells`, `MapInfo.coords`) en lisant `maps` dans la base.

## 3. Vérifier
- Serveur lancé (`make start`), exécuter `python3 -I scripts/<nom>.py`, confirmer dans `logs/server.log`
  qu'aucune exception n'est apparue.
- Si utile pour la non-régression, ajouter une cible Makefile `## description` (pas de Flash).
- Testeur : ajouter sa ligne au tableau de `.claude/rules/protocole-scripts.md` ; l'usage reste en tête du script.
