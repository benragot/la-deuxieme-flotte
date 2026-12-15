# Jouer en ligne avec des amis

Deux commandes sur le Mac : une pour le serveur, une pour le zip à donner aux amis. Essayé avec 50 joueurs à la fois.

## 1. Louer le serveur
Un petit serveur Linux (« VPS »), système **Ubuntu 24.04** (22.04 marche aussi ; Debian 12 devrait, non essayé), **2 Go de mémoire**,
1 ou 2 processeurs, 20 Go de disque. L'hébergeur donne une adresse (ex. `203.0.113.7`) et un accès `root`, ou `ubuntu` avec sudo
(OVH, Infomaniak : c'est pareil, `ubuntu@203.0.113.7` marche). Choisir la connexion par **clé SSH** : sans clé,
le mot de passe est demandé à chaque étape. S'il propose un pare-feu, ouvrir les ports TCP **22, 4444 et 5555**, rien d'autre.

## 2. Installer (et plus tard mettre à jour) le serveur
Dans le dossier du projet, avec le jeu voulu actif (`make use F=temporix`, ou `FLAVOR=temporix` devant la commande) :
```bash
./scripts/deploy-server.sh ubuntu@203.0.113.7
```
L'adresse est retenue sur ce Mac (fichier `.online-host`, jamais envoyé sur GitHub) : ensuite `./scripts/deploy-server.sh` seul
met à jour, et `./scripts/deploy-server.sh compte pierre` lance une commande. Donner l'adresse à nouveau change celle retenue.
La même commande met à jour : comptes et personnages sont conservés, une sauvegarde est faite avant. Si des joueurs sont
connectés, la nouvelle version est d'abord envoyée, puis ils sont prévenus dans le chat (« Mise à jour du serveur (v1.3.0) dans
10 min », avec « Nouveau client à récupérer » quand le zip change) et l'échange se fait 10 min plus tard ; `DELAI=2
./scripts/deploy-server.sh` raccourcit l'attente, `DELAI=0` la supprime. Rien n'est annoncé au retour du serveur : à ce moment-là,
personne n'est connecté. Elle envoie la version
du dossier du projet : ce qui a changé depuis, et s'il faut refaire le zip des amis, est écrit dans [CHANGELOG.md](../CHANGELOG.md). Le serveur redémarre seul après
un plantage ou un redémarrage de la machine. Les personnages du Mac ne sont pas envoyés : chacun repart de zéro.

| Commande (après `./scripts/deploy-server.sh`) | Effet |
|---|---|
| `compte pierre` ou `compte pierre unMotDePasse` | crée le compte, ou change son mot de passe (tiré au hasard si absent) |
| `comptes` | liste des comptes et personnages |
| `mj pierre` / `joueur pierre` | donne / retire les droits de maître de jeu (téléportation par la carte) |
| `status`, `logs`, `restart`, `stop`, `start` | version en place, état et joueurs connectés ; messages ; redémarrer, arrêter, démarrer |
| `sauvegarde` | sauvegarde immédiate (sinon chaque nuit ; 14 gardées dans `/var/backups/dofus`) |
| `infos-compte pierre` | personnages, niveaux, kamas, dernière connexion, banni ou non, maître de jeu ou non |
| `bannir pierre 3j Triche` (durée : `30m`, `12h`, `3j`, `1j12h`) / `debannir pierre` | bannit (expulsé s'il joue, connexion refusée ensuite) / lève le bannissement ; marche aussi serveur arrêté |
| `supprimer-compte pierre` | supprime le compte, ses personnages, leurs objets, sa banque (sauvegarde faite avant, nom affiché) ; refuse s'il joue, sauf `--expulser` (prévenu 5 s avant) |
| `fiche Pierrot` | compte, niveau, classe, kamas, position, inventaire (numéro de chaque objet) |
| `debloquer Pierrot` | renvoie le personnage à son point de sauvegarde (son zaap, sinon le départ du jeu) ; connecté : téléporté tout de suite |
| `donner Pierrot 39 2` (numéro ou nom exact de l'objet) | crée l'objet par le jeu, avec des jets normaux ; le joueur doit être connecté |
| `kamas Pierrot +5000` / `kamas Pierrot -5000` | ajoute ou retire des kamas |
| `vider-inventaire Pierrot`, `vider-banque pierre` | supprime les objets non portés / la banque du compte (objets et kamas) ; sauvegarde avant |
| `renommer Pierrot Pierrette` | change le nom (mêmes règles qu'à la création) |
| `supprimer-perso Pierrot` | supprime le personnage et ses objets ; sauvegarde avant |
| `sauvegardes`, puis `restaurer-perso Pierrot <nom de la sauvegarde>` | remet **ce seul personnage** comme dans la sauvegarde (niveau, objets, sorts, position) ; les autres ne bougent pas ; sa banque non |

Toutes les commandes qui modifient un personnage refusent quand le joueur est connecté (le jeu garde le personnage en mémoire et
écraserait la modification à sa déconnexion) ; avec `--expulser` à la fin, il est prévenu dans son chat, déconnecté 5 s plus tard,
puis la modification est faite.

| Commande | Effet |
|---|---|
| `annonce "Tournoi à 21 h"` | message du **Maître du Jeu** dans le chat de tous les joueurs connectés (en orange, « Annonce : … ») |
| `en-ligne` | joueurs connectés, par nom |
| `expulser Pierrot` ou `expulser Pierrot Pause café` | déconnecte le joueur ; il voit la raison |
| `redemarrer` (`redemarrer 3`, `redemarrer --maintenant`) | redémarre ; s'il y a des joueurs, ils sont prévenus dans le chat 10 min avant (ou le délai donné), puis à 5 et 1 min ; leurs personnages sont enregistrés |
| `annuler-redemarrage` | annule un redémarrage ou une mise à jour annoncés ; les joueurs sont prévenus |
| `retour-version` | remet la version d'avant la dernière mise à jour (même annonce), personnages conservés |
| `rapatrier` | **sur le Mac** : copie les nouvelles sauvegardes du serveur dans `backups/online/` du dossier du projet (jamais envoyé sur GitHub) ; `./scripts/check-backup.sh backups/online/<fichier>` vérifie qu'une sauvegarde se recharge |
| `restaurer <sauvegarde>` (`restaurer <sauvegarde> 0` : sans attendre) | remet **toute** la base à la date de la sauvegarde (tous les joueurs) ; l'état actuel est sauvegardé avant ; joueurs prévenus 10 min avant |
| `xp-double 48` (`xp-double 48 0` : sans attendre) | **événement** : XP des combats et des quêtes doublée pendant 48 h ; redémarrage annoncé 10 min avant, fin automatique (redémarrage annoncé aussi), même si la machine redémarre entre-temps |
| `xp-double` / `xp-double fin` | où en est l'événement / l'arrêter avant l'heure |
| `maintenance on` (`maintenance on 0` : sans attendre) / `maintenance off` / `maintenance` | seuls les maîtres de jeu peuvent entrer ; les joueurs connectés sont prévenus, déconnectés 5 min après, et lisent « Votre compte est en maintenance » s'ils reviennent ; le serveur reste allumé, rien n'est redémarré / rouvrir / état |
| `sante` | version, serveur en marche ou non, joueurs connectés, mémoire, disque, âge de la dernière sauvegarde, erreurs des dernières 24 h |
| `bilan` | joueurs actifs sur 7 jours, niveaux, kamas ; comptes qui ont gagné le plus de kamas et d'objets depuis la veille (bug ou triche) |
| `logs-jeu Pierrot` (`logs-jeu Pierrot 300` : 300 lignes) | paquets échangés avec un joueur aujourd'hui, pour comprendre un bug qu'il signale |
| `journal` | dernières actions d'administration, une ligne chacune (`journal 100` : les 100 dernières) |

Le **Maître du Jeu** est un compte réservé (`maitre-du-jeu`, personnage « Arbite »), créé à l'installation avec un mot de passe
tiré au hasard que personne n'a besoin de connaître : les commandes ci-dessus s'en servent pour parler aux joueurs. Il n'apparaît
ni dans `comptes` ni sur les cartes.

Pas d'inscription libre : seuls les comptes créés ici peuvent entrer. Le client 1.29 envoie le mot de passe presque en clair :
en prendre un qui ne sert nulle part ailleurs. Le compte `test` n'existe pas sur ce serveur.

## 3. Donner le client aux amis
```bash
./scripts/package-client.sh 203.0.113.7
```
Crée `build/<jeu>-client.zip` (environ 260 Mo), à faire passer directement aux amis. C'est le client d'Ankama : ne pas le publier
(ni site, ni dépôt GitHub, qui est public). Chacun décompresse, puis :

| Système | Installer et jouer |
|---|---|
| Windows | double-clic sur `Jouer.bat` |
| Mac | dans le Terminal : `sh ~/Downloads/Dofus-TemporiX/jouer.sh` |
| Linux (PC 64 bits) | `sh jouer.sh` ; s'il manque des bibliothèques, la commande à taper est affichée |

Le premier lancement télécharge le lecteur chez Adobe et vérifie sa signature (empreinte sous Linux). Le zip contient `VERSION.txt` :
quand une version de [CHANGELOG.md](../CHANGELOG.md) dit « zip des amis : à refaire », refaire le zip et le redonner.

Pour jouer soi-même sur le serveur en ligne depuis le Mac du projet : utiliser aussi ce zip ; `make temporix` reste sur le serveur local.

## Comment c'est vérifié
- `.github/workflows/en-ligne.yml` (GitHub Actions, à chaque changement de ces scripts) : `scripts/test-deploy.sh` installe sur Ubuntu 22.04 et
  24.04, crée un compte et un personnage, met à jour, tue le serveur ; et lance les lanceurs du client sous Linux, Mac et Windows avec
  un faux client (celui d'Ankama ne peut pas y être) qui doit réussir à se connecter, depuis un dossier avec espace et accent.
- Charge (`scripts/test-load.py`, sur le Mac) : 50 robots pendant 30 minutes, 3351 combats, 5 coupures brutales ; 0 erreur, réponse du serveur
  en 2 ms au pire, environ 500 Mo de mémoire. Sur un serveur loué, le réseau ajoute son propre délai.
