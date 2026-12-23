# Versions

Numéro `vMAJEUR.MINEUR.CORRECTIF` :

| Partie qui augmente | Quand | Mise à jour |
|---|---|---|
| **CORRECTIF** (1.0.**1**) | corrections, rien de nouveau | sans risque |
| **MINEUR** (1.**1**.0) | nouveautés, nouveaux réglages au défaut neutre | sans risque, personnages gardés |
| **MAJEUR** (**2**.0.0) | changement qui oblige à repartir de zéro ou casse les anciens clients | lire la note de la version avant |

Mettre à jour le serveur en ligne : relancer `./scripts/deploy-server.sh root@…` (sauvegarde puis mise à jour, personnages gardés).
Chaque version indique si le zip des amis est à refaire. Version en place : `deploy-server.sh root@… status` (serveur),
fichier `VERSION.txt` du zip (client), `make status` (ce Mac). Publier une version : `scripts/release.sh`.

## À venir

- Voyage automatique, dans tous les jeux : le personnage avance toujours de carte voisine en carte voisine. Il n'est plus téléporté d'un coup à l'autre bout du monde (d'Astrub à [1,-8] par exemple). Une grotte ou une maison n'est traversée que s'il n'y a pas de chemin dehors. Zip des amis : inchangé.
- Astrub [6,-19] : deux cases d'herbe qui téléportaient par erreur en [1,-8] ne le font plus, même en marchant normalement (après rechargement des données de jeu).
- Clic droit, dans tous les jeux : en combat, un clic droit sur un sort de la barre le lance sur soi, sans ouvrir le menu « Zoom, Options… » (il peut encore s'ouvrir ailleurs, sur un bouton). Zip des amis : à refaire.
- Combat, dans tous les jeux : viser une case occupée (monstre, allié, soi-même) marche partout sur la case ; avant, le dessin du personnage bloquait le clic et rien ne partait. Zip des amis : à refaire.

## v1.15.1 — 2026-12-23

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Icônes de sorts, dans tous les jeux : Contrecoup, Roue de la Fortune, Mot Stimulant, Mot Drainant et Mutilation sont jaunes, Poison Paralysant est rouge, Folie sanguinaire garde son icône d'origine. La Deuxième Flotte : la barre de sorts change de couleur dès qu'un Fruit d'Écho change l'élément. Zip des amis : à refaire.
- Combat, dans tous les jeux : pendant la visée d'un sort, survoler et cliquer un portrait de la frise marche de nouveau ; la portée est juste sur une case que traverse un personnage en marche. Zip des amis : à refaire.
- Voyage automatique, dans tous les jeux : utiliser un objet, parler à un personnage, prendre un zaap ou se téléporter arrête le voyage pour de bon ; il finit dehors et non dans une maison ou un souterrain à la même position (après rechargement des données de jeu) ; plus de déconnexion si la demande arrive en combat. Zip des amis : à refaire.
- Équipement, dans tous les jeux : glisser un objet refusé sur un emplacement (par exemple de l'eau sur le familier) ne retire plus l'objet porté.
- Serveur : une erreur possible quand plusieurs joueurs se connectaient au même instant est corrigée.
- Au lancement du jeu, un avertissement donne la commande à lancer quand les données de jeu de la base ne sont plus à jour.

## v1.15.0 — 2026-12-23

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Voyage automatique, dans tous les jeux : double-clic sur une case de la carte du monde, et le personnage y va à pied, de carte en carte (jamais de bateau ni de zaap). Un clic au sol l'arrête. Pour un maître de jeu, la téléportation passe sur Maj + double-clic. Zip des amis à refaire.

## v1.14.0 — 2026-12-23

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Combat, dans tous les jeux : un sort ou un coup au corps à corps part sur la case sous la souris, même si le dessin d'un gros monstre la recouvre. Zip des amis à refaire.

## v1.13.1 — 2026-12-23

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Chat de combat, dans tous les jeux : les PDV gagnés (soin, vol de vie) sont toujours écrits en rouge, plus dans la couleur de l'élément du sort. Zip des amis à refaire.

## v1.13.0 — 2026-12-23

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Images en Full HD (1920 × 1080), dans tous les jeux : décors des cartes, carte du monde, icônes de sorts et fonds d'interface deux fois plus fins, à la même taille à l'écran. Zip des amis à refaire.

## v1.12.0 — 2026-12-19

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Dofus TemporiX : la Marchande de familiers du Palais des Lacs vend trois nouveaux familiers : Croum du Temps (+1 PA, 100 000 kamas), Dragoune des Lacs (+1 PM et +1 PO, 500 000 kamas) et Fëanor de l'Infini (+1 PA, +1 PM et +1 PO, 1 000 000 kamas). Zip des amis à refaire.

## v1.11.0 — 2026-12-19

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Icônes de sorts, dans tous les jeux : couleurs nettement plus franches (Eau bleu, Air vert, Feu rouge, Terre ocre, boost et soin jaune) ; les sorts de placement (Bond, Téléportation, Transposition, Attirance, Peur…) gardent leur icône d'origine au lieu du jaune. Zip des amis à refaire.

## v1.10.2 — 2026-12-19

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Sorts de classe lancés sur soi, dans tous les jeux : Maladresse de Masse (Enutrof) et Fourvoiement (Sram) ne touchent plus que les ennemis, Épée Divine (Iop) ne blesse plus le lanceur et ne monte plus les dégâts des personnages autour de lui.

## v1.10.1 — 2026-12-19

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Sacrieur : Dissolution ne blesse plus son lanceur (vol de vie en croix autour de lui seulement), dans tous les jeux.

## v1.10.0 — 2026-12-18

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- TemporiX : un alchimiste distribue les potions du Palais des Lacs dès la statue de départ d'Incarnam (en plus d'Astrub, de l'ancien marché et du palais).
- Client : icônes de sorts légèrement teintées selon l'élément (Eau bleu, Air vert, Feu rouge, Terre ocre, Neutre inchangé, sorts sans dégâts jaunes), dans tous les jeux. Zip des amis à refaire.
- Portes à dalles ouvertes en permanence dans tous les jeux, franchissables seul : Repaire du Kralamour, Souterrain Mystérieux, Donjon d'Incarnam, Larves, Fungus, Kitsounes… (30 cartes, `docs/confort.md`).
- Quêtes de débutant de StarLoco jouables dans tous les jeux : 17 quêtes d'Incarnam et d'Astrub (Piwi, Danaida, milice de Qwizitor, recette de Postor, épouvantail, clef du donjon…), suivies dans « Tes quêtes » avec étapes, objectifs cochés (parler, apporter, tuer, aller sur une carte) et récompenses. Données à recharger (`make reload-data`, personnages gardés).

## v1.9.1 — 2026-12-16

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : fail2ban installé (bannit les robots qui insistent sur SSH). Scripts réseau : `REALM_HOST=<adresse>` pour tester un serveur distant depuis le Mac.

## v1.9.0 — 2026-12-16

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : événement `xp-double <heures>` (annoncé, fin automatique) et mode `maintenance on|off` (seuls les maîtres de jeu entrent, les autres lisent « Votre compte est en maintenance » ; sans redémarrage). Option serveur `maintenanceFile`, vide par défaut.

## v1.8.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : le personnage du Maître du Jeu s'appelle **Arbite** (créé à la prochaine installation ou mise à jour).

## v1.7.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : surveillance, `sante` (état, mémoire, disque, sauvegarde, erreurs des 24 h), `bilan` (joueurs actifs, niveaux, kamas, hausses suspectes), `logs-jeu`.

## v1.6.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : `rapatrier` copie les sauvegardes sur le Mac (`scripts/check-backup.sh` vérifie qu'elles se rechargent), `restaurer` remet toute la base à une date (annoncé, état actuel sauvegardé avant).

## v1.5.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : personnages, `fiche`, `debloquer`, `donner`, `kamas`, `vider-inventaire`, `vider-banque`, `renommer`, `supprimer-perso`, `restaurer-perso` (un seul personnage depuis une sauvegarde), `sauvegardes`.

## v1.4.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : comptes sans redémarrage, `bannir`, `debannir`, `infos-compte`, `supprimer-compte` (sauvegarde avant ; refuse si le joueur est connecté, sauf `--expulser`).

## v1.3.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : redémarrages et mises à jour **annoncés** aux joueurs connectés (10 min avant, rappels à 5 et 1 min, personnages enregistrés), `redemarrer`, `annuler-redemarrage`, `retour-version`.

## v1.2.3 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Combat : les effets ne s'affichent plus en double (ni additionnés) après la mort d'un combattant (`MOD_FIGHT_CLEAR_EFFECTS`, tous les jeux).
## v1.2.2 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Fenêtre d'objet : un effet du modèle absent de l'exemplaire ne recopie plus la ligne du dessus (ligne de dégâts en double sur une arme passée à la potion).
- Carte du monde et minimap : le double-clic de téléportation du maître de jeu remarche (correction faite pour l'ancien lanceur retirée).

## v1.2.1 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Fenêtre d'objet : une arme passée à la potion élémentaire n'affiche plus une ligne de dégâts en double.

## v1.2.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : un **Maître du Jeu** parle aux joueurs dans le chat (`annonce "texte"`), `en-ligne` liste les joueurs connectés, `expulser <perso> [raison]`.

## v1.1.1 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Outil `scripts/elemental-potion.py` : applique une potion élémentaire (Ouragan, Séisme…) aux armes d'un personnage, comme la forgemagie de Dofus 1.29.

## v1.1.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : inchangé, les amis gardent le leur.

- Serveur en ligne : `ubuntu@adresse` (OVH, Infomaniak) marche comme `root@` ; l'adresse est retenue sur le Mac (`./scripts/deploy-server.sh compte pierre` suffit ensuite) ; commande `journal` (une ligne par action d'administration).

## v1.0.2 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Client : plus de lanceur `jeu.swf` ; icônes d'objets de nouveau dans leurs cases et sorts plus grisés à tort en combat.
  Le clic droit sur un sort rouvre un menu (« lancer sur soi » dedans) ; Maj + clic lance toujours le sort sur soi.

## v1.0.1 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

- Carte du monde et minimap : survol, coordonnées et double-clic (téléportation) de nouveau actifs partout, l'ouest
  de la carte ne réagissait plus avec l'écran large.

## v1.0.0 — 2026-12-15

Pour mettre à jour : relancer `./scripts/deploy-server.sh root@…` ; zip des amis : **à refaire** (`./scripts/package-client.sh <adresse>`) et à redonner.

Première version numérotée : tout ce qui existait le 15/12/2026.

- Trois jeux sur le même serveur : Dofus 1.29 (`dofus`), La Deuxième Flotte (`flotte`, 8 îles, quêtes, fruits), Dofus TemporiX
  (`temporix`, butin d'équipements, objets rayonnants, broyeur, Bouclier de l'Infini, zaaps).
- Jeu en ligne : serveur Linux installé et mis à jour en une commande, comptes, sauvegardes chaque nuit ; zip du client pour
  Windows, Mac et Linux ; essayé avec 50 joueurs à la fois.
- Client : 60 images par seconde, écran large, chat des combats regroupé et coloré, infobulles jamais coupées, chiffres de dégâts
  toujours visibles, transparence du décor devant les personnages, file d'actions en combat, clic droit sur un sort = sort sur
  soi sans menu, et les autres conforts de `docs/client-mods.md`.
- Serveur : défis de combat, vie rendue après combat et autres conforts de `docs/confort.md`.
