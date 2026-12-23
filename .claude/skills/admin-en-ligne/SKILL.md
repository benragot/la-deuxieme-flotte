---
name: admin-en-ligne
description: Administrer le serveur EN LIGNE (VPS loué) depuis le Mac pour l'humain — comptes, bannissements, personnages bloqués, inventaires, annonces aux joueurs, redémarrages, mises à jour, sauvegardes, santé. À utiliser dès que l'humain parle « du serveur en ligne », « des amis », d'un joueur nommé ou d'une action sur le serveur loué (pas le serveur local du Mac).
---

# Administrer le serveur en ligne

Une seule porte : `./scripts/deploy-server.sh [utilisateur@adresse] <commande> …` depuis le dossier du projet
(`cd /Users/benjaminragot/la-deuxieme-flotte && …`). Il lance `scripts/server-linux.sh <commande>` sur le serveur (un `case`
par commande, liste en tête du script et dans `docs/en-ligne.md`). L'adresse est retenue dans `.online-host` (checkout principal,
jamais commité : le dépôt est public) ; ne jamais écrire l'adresse du serveur dans un fichier versionné, un commit ou une issue.

## Trois niveaux : choisir avant d'agir
| Ce qu'on change | Quand le serveur le lit | Comment |
|---|---|---|
| Comptes, mots de passe, droits MJ, bannissements | à chaque connexion | tout de suite, sans redémarrage |
| Personnage (inventaire, position, kamas…) | à l'entrée en jeu ; écrit à la sortie et par `*save` | joueur **hors ligne**, sinon `--expulser` (il est prévenu puis expulsé) |
| Données du jeu, taux, `config.ini`, nouvelle version | au démarrage | redémarrage **annoncé** (`redemarrer`, ou `deploy-server.sh` pour une mise à jour) |

Événement XP double (`xp-double <heures>`) : passe par un redémarrage annoncé au début et à la fin (taux du jeu ×2, fichier
`/etc/dofus-event.env` lu par systemd, minuteur `dofus-event-end.timer`). Maintenance (`maintenance on|off`) : immédiate, sans
redémarrage (fichier lu par le realm à chaque connexion, option `maintenanceFile`).

## Confirmer avec l'humain avant
- Toute action destructive : supprimer un compte ou un personnage, vider un inventaire ou une banque, restaurer une sauvegarde
  (une sauvegarde est faite seule avant, son nom est affiché : le redonner à l'humain).
- Un événement XP double, une maintenance ; un redémarrage ou une mise à jour **avec des joueurs connectés** (`en-ligne` d'abord) : dire combien, proposer le délai.
- `--expulser` d'un joueur en ligne.
Sans confirmation : lectures (`status`, `sante`, `en-ligne`, `comptes`, `infos-compte`, `fiche`, `journal`, `logs`, `bilan`),
création de compte, annonce, sauvegarde, mise à jour vers `main` quand personne n'est connecté.

## Mettre à jour (nouvelle version)
Quand le faire sans demander : `.claude/rules/03-portee-et-mise-en-ligne.md`, section 2. `deploy-server.sh` envoie ce qu'il trouve, sans
rien recompiler ni vérifier :
1. **Jeu** : celui que `sante` affiche, toujours passé en `FLAVOR=`. Sinon le jeu actif du Mac remplace celui des amis.
2. **Code** : être sur le commit de `main` qui porte le tag, sans modification, puis `./scripts/build.sh -q` (le JAR présent peut être ancien).
3. **Données** : si `convert_starloco.py` ou ses sources (`data/`) sont plus récents que `build/seed-araknemu.sql` du checkout principal, reconvertir avant.
4. `en-ligne` juste avant l'envoi, puis depuis le worktree :
   `FLAVOR=<jeu en ligne> SEED=<checkout principal>/build/seed-araknemu.sql ./scripts/deploy-server.sh` (sauvegarde faite avant, personnages gardés).
5. `sante` : bonne version, bon jeu, en marche, 0 nouvelle erreur. Sinon `logs`, puis `retour-version`.

Zip des amis : `FLAVOR=<jeu en ligne> ./scripts/package-client.sh <adresse sans utilisateur@>` depuis le checkout principal (il a le client) ;
l'humain le donne lui-même, ne jamais le publier.

## Le Maître du Jeu
Compte réservé créé à l'installation (`maitre-du-jeu`, mot de passe dans `/etc/dofus.env`, invisible dans `comptes`), personnage
« Arbite ». `scripts/gm.py` (sur le serveur) s'y connecte le temps d'envoyer des commandes d'administration Araknemu
(`*msg`, `*online`, `*shutdown`, `@Perso kick`, `#compte ban`) puis se déconnecte. Tout ce qui touche les joueurs est annoncé
dans le chat (`annonce "texte"`) : prévenir avant, dire quand c'est fini.

## Après chaque action
- `journal` garde une ligne par action (date, commande, jamais de mot de passe).
- Dire à l'humain ce qui a été fait, ce que les joueurs ont vu, et comment vérifier (commande exacte, une ligne copiable).
- Bug signalé par un ami : skill `diagnostic-jeu`, section « serveur en ligne ».
