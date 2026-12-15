# Plan : administrer le serveur en ligne depuis Claude Code (et un Maître du Jeu qui parle aux joueurs)

Plan rédigé le 15/12/2026 pour une session Claude Code qui le réalise lot par lot. Lire aussi `docs/en-ligne.md` (le serveur en
ligne tel qu'il existe), `scripts/server-linux.sh` (commandes sur le serveur) et `scripts/deploy-server.sh` (pilotage depuis le Mac).

## But
L'humain (qui ne connaît ni git ni Linux) dit à Claude Code « crée un compte pour Pierre », « débloque le perso de Léa »,
« redémarre le serveur ce soir » ; Claude le fait sur le serveur loué, sans casser la partie des autres, et **les joueurs sont
prévenus dans le chat du jeu** de tout ce qui les touche (redémarrage dans 10 minutes, mise à jour, retour du serveur).

## Ce qui existe déjà (ne pas refaire)
- `./scripts/deploy-server.sh root@IP` : envoie et installe (sauvegarde avant, personnages gardés) ; `root@IP <commande>` lance
  `scripts/server-linux.sh <commande>` sur le serveur : `start|stop|restart|status|logs|compte|comptes|mj|joueur|sauvegarde`.
- Le serveur tourne sous systemd (`dofus.service`, `Restart=always`), sauvegarde chaque nuit (`dofus-backup.timer`, 14 gardées dans
  `/var/backups/dofus`), l'ancienne version reste dans `/opt/dofus.old` après une mise à jour. `python3` est installé sur le serveur.
- Commandes de maître de jeu d'Araknemu (paquet client `BA<commande>`, `server/.../game/admin/`), préfixe = contexte :
  `*` serveur, `@Perso` joueur, `#compte` compte, `!` soi-même. Utiles ici :
  - `*msg [--color red] TEXTE` (message à tous, markdown accepté), `*online`, `*save`, `*shutdown in 10m|at 15:00|now|show`, `*kick`, `*banip`
  - `@Perso kick [raison]`, `@Perso goto …`, `@Perso getitem …`, `@Perso addxp …`, `@Perso setlife …`, `@Perso save`
  - `#compte ban for 5d raison`, `#compte ban unban`, `#compte ban list`, `#compte info`
  - Permissions (bits de `ACCOUNT.PERMISSIONS`, voir `scripts/set-account-permissions.sh`) : `*shutdown`, `*banip` = SUPER_ADMIN (2) ;
    kick, online, save = MANAGE_PLAYER (4) ; ban = MANAGE_ACCOUNT (8). Lire `requires(...)` de chaque commande avant de s'en servir.
- `scripts/dofusbot/net.py` : `connect_game(user, pw)`, `select_or_create(conn, nom)`, `Connection.send/wait` ; le skill
  `client-protocole` explique tout. `scripts/test-deploy.sh` + `.github/workflows/en-ligne.yml` testent l'installation sur Ubuntu.

## Faits qui décident de tout (vérifiés dans le code, à revérifier si un lot en dépend)
| Donnée | Quand le serveur la lit | Conséquence |
|---|---|---|
| Comptes, mots de passe, droits MJ, bannissements | à chaque connexion | jamais de redémarrage |
| Personnage (inventaire, position, kamas…) | chargé à l'entrée en jeu, écrit à la sortie et par `*save` | SQL seulement si le joueur est **hors ligne**, sinon écrasé |
| Données du jeu (objets, monstres, PNJ, drops), réglages (`config.ini`, taux) | au démarrage | redémarrage obligatoire |
Vérifié au lot 1 (serveur de test, robot connecté, `@Perso addxp 5000` puis arrêt) :
- un arrêt normal (`systemctl stop` = SIGTERM, ou `*shutdown`) écrit les personnages connectés : XP en base 0 -> 5000 après l'arrêt
  (`KickAllOnShutdown` ferme les sessions, `SavePlayer` écrit à la déconnexion, avant la fermeture de la base) ;
- `*shutdown now` termine le processus Java seul en ~4 s ; systemd (`Restart=always`) le relance 5 s après. `*shutdown in 10m`
  prévient les joueurs tout de suite puis 1 min avant (`shutdownReminderMinutes`, défaut 1,10,30,60,120), annulable (`*shutdown cancel`) ;
- démarrage : 5-6 s sur le Mac ; `wait_ready` affiche la durée réelle (« prêt en N s »), mesurée par la CI Ubuntu.

## Règles pour toute commande d'administration
1. **Une seule porte d'entrée** : une commande = un `case` de `scripts/server-linux.sh`, appelée depuis le Mac par
   `deploy-server.sh <hôte> <commande>`. Pas de nouveau serveur, pas d'interface web, pas de démon en plus.
2. **Sauvegarde automatique avant toute action destructive** (suppression, vidage, restauration) ; le nom du fichier est affiché.
3. **Joueur en ligne** : une commande qui modifie un personnage refuse, sauf option `--expulser` (annonce privée puis `@Perso kick`,
   puis modification). Savoir qui est en ligne : `*online` via le Maître du Jeu.
4. **Journal** : chaque commande qui modifie quelque chose ajoute une ligne à `/var/log/dofus-admin.log` (date, commande, arguments,
   jamais de mot de passe). Commande `journal` pour le lire.
5. Noms validés comme `account_name()` le fait déjà ; SQL jamais construit avec une valeur non validée.
6. Rien de propre à un jeu : tout marche pour `dofus`, `flotte`, `temporix` (positions de départ lues par jeu, pas codées en dur).
7. Tests : sur le Mac avec un serveur et une base de **test** (`CLAUDE.md`, `test-server.sh`, base `araknemu_<jeu>_test`), et les
   commandes de `server-linux.sh` ajoutées à `scripts/test-deploy.sh` (CI Ubuntu). Jamais de test sur le vrai serveur de l'humain.

## Lot 0 — Préparer le terrain
- **Adresse du serveur retenue** : fichier non versionné `.online-host` à la racine du checkout principal (le dépôt GitHub est
  public : l'adresse ne doit pas y aller ; l'ajouter à `.gitignore`), écrit à la première utilisation ; `deploy-server.sh` sans
  adresse le lit. Les worktrees lisent celui du checkout principal (même principe que `CLIENT_DIR`).
- **Hébergeurs sans root direct** (OVH, Infomaniak : utilisateur `ubuntu` + sudo) : `deploy-server.sh ubuntu@IP` doit marcher
  (préfixer `sudo` quand l'utilisateur n'est pas root), sinon documenter la commande d'une ligne qui copie la clé vers root.
- **Skill `admin-en-ligne`** (`.claude/skills/`) : quand l'humain parle du serveur en ligne, la session sait quelle commande
  lancer, quelles actions demandent confirmation (destructives, redémarrage avec joueurs connectés), et rappelle les 3 niveaux
  (instantané / joueur hors ligne / redémarrage).
- Le **Comment tester** de chaque lot passe par `deploy-server.sh` comme l'humain le ferait.

## Lot 1 — Le Maître du Jeu qui parle dans le chat
- À l'installation, `server-linux.sh install` crée (si absent) un compte réservé, ex. `maitre-du-jeu`, mot de passe aléatoire gardé
  dans `/etc/dofus.env` (root seulement), permissions juste suffisantes (`msg`, `online`, `kick`, `save`, `ban`, `shutdown`), et
  son personnage (nom au choix, ex. « Le-Gardien », à faire valider par l'humain). Ne s'affiche pas dans `comptes` comme un joueur.
- `scripts/gm.py` (sur le serveur, réutilise `dofusbot.net`) : se connecte en local, envoie une ou plusieurs commandes `BA…`,
  renvoie la réponse de la console, se déconnecte. Pas de connexion permanente.
- Commandes `server-linux.sh` :
  - `annonce "texte"` → `*msg --color …` ; style fixe et reconnaissable (préfixe, couleur) ;
  - `en-ligne` → `*online` (remplace le comptage `ss` de `status` par la vraie liste) ;
  - `expulser <perso> [raison]` → `@Perso kick`.
- Vérifier sur le serveur de test qu'un client réseau (robot) **reçoit** l'annonce (paquet reçu, texte exact).
- Répondre aux 3 questions ouvertes du tableau ci-dessus (arrêt = sauvegarde ? `*shutdown` + systemd ? durée).

## Lot 2 — Redémarrages et mises à jour annoncés
- `redemarrer [délai]` (défaut 10 min **si quelqu'un est en ligne**, sinon tout de suite) : annonces à 10, 5, 1 min et 10 s
  (« ⚠ Redémarrage du serveur dans 10 minutes : finissez vos combats »), `*save`, redémarrage, attente que le serveur réponde.
  Option `--maintenant`. Une annonce `annuler-redemarrage` si l'humain change d'avis (minuteur à arrêter proprement).
- `deploy-server.sh <hôte>` (mise à jour) utilise la même séquence : envoi du paquet d'abord, puis annonces, puis échange de version.
  L'annonce dit la version (`VERSION`) et si le zip des amis est à refaire (ligne du `CHANGELOG.md`).
- `retour-version` : remet `/opt/dofus.old` en place (et la base sauvegardée avant la mise à jour, si le schéma a changé — à
  décider en lisant `migrate-db.sh`), avec annonce.
- Annonce automatique au démarrage : « Serveur de retour (version X) » n'a de sens que s'il y a des joueurs : ne rien dire sinon.

## Lot 3 — Comptes (aucun redémarrage)
- Existant : `compte`, `comptes`, `mj`, `joueur`.
- `bannir <compte> <durée> <raison>` / `debannir <compte>` : via `#compte ban` (expulse si en ligne) ; si le Maître du Jeu ne peut
  pas (serveur arrêté), écrire la table de bannissement directement (lire `BanishmentService` et son dépôt avant).
- `supprimer-compte <compte>` : sauvegarde, refuse si en ligne (ou `--expulser`), supprime le compte, ses personnages, leurs objets,
  banque, etc. (lister toutes les tables liées à `PLAYER_ID` / `ACCOUNT_ID` dans `server/resources/db` avant d'écrire le SQL).
- `infos-compte <compte>` : personnages, niveaux, dernière connexion, banni ou non, MJ ou non.

## Lot 4 — Personnages (joueur hors ligne, ou `--expulser`)
- `fiche <perso>` : compte, niveau, classe, kamas, carte, inventaire résumé (lecture seule, toujours permise).
- `debloquer <perso>` : renvoie à la position de départ du jeu actif (lire où chaque jeu la définit, ne pas coder Astrub en dur).
- `vider-inventaire <perso>`, `vider-banque <compte>` (sauvegarde avant ; demander confirmation).
- `donner <perso> <id ou nom d'objet> [quantité]`, `kamas <perso> <+/-montant>` : hors ligne en SQL ; en ligne via `@Perso getitem`.
  Les objets créés doivent avoir des jets valides : passer par la même logique que le jeu (lire `getitem` côté Java) plutôt
  qu'insérer une ligne SQL incomplète.
- `renommer <perso> <nouveau nom>` (règles de nom du jeu), `supprimer-perso <perso>`.
- `restaurer-perso <perso> <sauvegarde>` : restaure **ce personnage seul** depuis une sauvegarde (charger la sauvegarde dans une
  base temporaire `_restore`, copier ses lignes, supprimer la base temporaire). Le lot le plus délicat : test JUnit ou script de
  test qui prouve que les autres personnages ne bougent pas.

## Lot 5 — Sauvegardes hors du serveur
- `rapatrier` (depuis le Mac) : copie les sauvegardes du serveur vers le Mac (dossier non versionné, ex. `backups/online/`, à
  ajouter à `.gitignore`), seulement les nouvelles. Indispensable chez un hébergeur sans sauvegarde (Infomaniak).
- `restaurer <fichier>` : toute la base à une date (sauvegarde de l'état actuel avant, annonce + redémarrage, confirmation).
- Vérification : restaurer une sauvegarde dans une base de test du Mac et compter comptes/personnages.

## Lot 6 — Surveillance
- `sante` : version, service actif, joueurs en ligne, mémoire, disque, âge de la dernière sauvegarde, erreurs des dernières 24 h
  dans les logs (en filtrant les paquets bénins listés dans `CLAUDE.md`).
- `bilan` : joueurs actifs sur 7 jours, niveaux, kamas totaux et plus fortes hausses d'un jour à l'autre (bug de duplication ou
  triche) : comparer deux sauvegardes suffit, pas besoin de nouvelle table.
- Diagnostic d'un bug signalé par un ami : le skill `diagnostic-jeu` doit savoir lire les logs **du serveur en ligne**
  (`deploy-server.sh <hôte> logs`, et `server/logs/game.log` distant) : ajouter cette source au skill.
- Optionnel, à proposer à l'humain : une tâche planifiée locale (sur le Mac) qui lance `sante` chaque matin et lui envoie le résumé.

## Lot 7 — À discuter avec l'humain avant de coder (mods gameplay : validation en jeu d'abord)
- Événement « XP double ce week-end » : changer un taux = réglage + redémarrage annoncé ; démarrage et fin automatiques ?
- Mode maintenance (seuls les MJ entrent) : existe-t-il dans Araknemu ? sinon, est-ce utile pour un groupe d'amis ?
- Messages automatiques de vie du serveur (« bonne nuit, sauvegarde en cours ») : probablement du bruit, à ne pas faire sans demande.

## Ordre et fin de chaque lot
Lots 0 → 6 dans l'ordre ; chacun est un jalon (skill `jalon` : tests, commit, ligne dans `CHANGELOG.md`, `scripts/release.sh mineur`,
fusion dans `main`, push), puis mise à jour de `docs/en-ligne.md` (tableau des commandes) et du skill `admin-en-ligne`. Le lot 7
attend la décision de l'humain. Chaque réponse finit par « Comment tester » avec les commandes `deploy-server.sh` exactes.
