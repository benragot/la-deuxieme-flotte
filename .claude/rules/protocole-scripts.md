---
paths:
  - "scripts/smoke-*.py"
  - "scripts/test-*.py"
  - "scripts/test-server.sh"
  - "scripts/give-items.py"
  - "scripts/move-character.py"
  - "scripts/create-character.py"
  - "scripts/perfect-items.py"
  - "scripts/elemental-potion.py"
  - "scripts/*bot*.py"
  - "scripts/dofusbot/**"
  - "scripts/log4j2-debug.xml"
---

# Scripts protocole (client « headless »)

Les scripts Python parlent le protocole Dofus 1.29.1 directement : c'est notre seul moyen de tester
« en jeu » sans client graphique.

- Paquets terminés par `\0` côté serveur ; envoi `PAQUET\n\0`. Réutiliser `scripts/dofusbot/net.py` (connexion, attente
  par préfixe) et `scripts/dofusbot/testkit.py` (arguments, personnage de test, contrôles, code de sortie des testeurs).
- Realm (4444) : `HC<clé>` → envoyer `1.29.1` → `utilisateur\n#1<crypt>` → `AH…` (serveurs) →
  `AX<id>` → `AYK ip:port;ticket`.
- Jeu (5555) : `HG` → `AT<ticket>` → `ATK0` → `AL` → `ALK…|nb|id;nom;…` → `AS<id>` → `ASK…` → `GC1`
  (entrée en jeu ; le serveur envoie notamment `Ow<poids>|<max>` et les sprites de la carte).
- Chiffrement du mot de passe : `HASH[(a//16 + b) % 64] + HASH[(a%16 + b) % 64]` avec la clé `HC`. Mot de passe de **32 caractères au plus**
  (clé `HC` de 32, `ConnectionKey`) : au-delà, `crypt` échoue (le Maître du Jeu en avait 48 le 15/12).
- Compte de test : `test` / `test`. Ne pas modifier le personnage de l'humain (« Agygu ») dans un script
  qui agit (déplacement, combat, achat) : créer/utiliser un personnage de test dédié.
- `Ak0`, `Ag`, `CWJ`, `CWV`, `ScreenInfo` sans effet = normal.
- Pour voir ce que le vrai client envoie : lire `server/logs/game.log`, toujours actif
  (Recv `<<` / Send `>>` ; connexion au realm : `make debug` et `network-debug.log`). C'est la référence pour reproduire un flux.
- Un script de smoke sort avec code 0/1 et une ligne `OK : …` / `ÉCHEC : …` lisible.
- Bot (`scripts/bot.py` + paquet `scripts/dofusbot/`) : compte `bot`/`bot` (créé en base si absent), Cra
  « Bot-Cra » créé par `AA`. Python système 3.9 : `from __future__ import annotations` obligatoire pour `int | None`.
- Déplacement hors combat : `GA001` + triplets `<dir><cellule b64 2 car.>`, les **8 directions** (droit
  donné à tous ; en combat b/d/f/h seulement), éviter les cases `MAP_TRIGGER` (StopOnTrigger tronque) ; réponse
  `GA<id>;1;<sprite>;<chemin>` puis acquitter `GKK<id>` ; `GA;0` = refus. Position du perso : `GI` -> `GM|+cellule;…;id`.
- Combat (bot) : `GJK` -> `GP<places>|<équipe>` -> `GR1` ; tour `GTS<id>|…` ; état `GTM|id;0;vie;PA;PM;case;;max` ; action
  `GA300<sort>;<case>` ou `GA001<chemin>` -> `GAS…`/`GA0;…`/`GAF<fin>|<id>` puis `GKK<fin>` ; refus `GA;0` ; `Gt` fin de tour ;
  `GE…` fin, puis renvoyer `GC1` + `GI` pour revenir en exploration. Équipe d'un sprite de combat = dernier champ non vide.
- Banque : `DC<id PNJ>` -> `DQ318…|259;…` -> `DR318|259` -> `DV` + `ECK5` -> `EMO+<objet>|<qté>` -> `EV`.
- `net.select_or_create` renvoie aussi le paquet `ASK` (niveau, inventaire) : le transmettre à `Bot.on_packet`.
- Charge : `scripts/test-load.py` (usage en tête) lance N robots sur un serveur de **test** ; 50 robots de niveau 60 ont révélé des joueurs bloqués à la
  sortie des maisons d'Astrub (case d'arrivée fermée, `ValidateWalkable`). Créer les robots serveur **arrêté** (`--prepare`).
- Répondre `GT` à chaque `GTR` en combat, sinon 4 s d'attente par tour.
- Un téléport ne part qu'en **fin** de déplacement : arrivé sur un déclencheur, il faut en sortir puis y revenir. Case praticable =
  `movement > 1`.
- Bot : spawn Cra = Incarnam 10300 case 320, route vers Astrub par le graphe `MAP_TRIGGER`. Flèche Enflammée (165) seulement à partir du
  niveau 6, comme en jeu normal, alors que le serveur la donne dès le niveau 1. Test de la banque : `--bank-ratio 0.0005 --expect-bank`
  (avec les pods multipliés, 90 % n'est jamais atteint). `make reset-db` efface le compte `bot` ; le lancement suivant le recrée.

## Testeurs (usage complet en tête de chaque script)

Par défaut « Bug-Testeur » (compte `bot`), jamais un personnage de l'humain. Serveur de test : `REALM_PORT=14444 GAME_PORT=15555
DB_NAME=…_test FLAVOR=…`. Les scripts qui effacent des données refusent une base dont le nom ne contient pas `_test`.

| Script | Vérifie |
|---|---|
| `test-dialog.py` | dialogue suivi pas à pas (`--path q:r,…`) : objets, XP, kamas, carte, « Tes quêtes » ; `--response N` : effet d'une seule réponse (`TELEPORT`, `REM_OBJECT`) |
| `test-quests.py` | les 17 quêtes de StarLoco de bout en bout (dialogues, combats, carte) ; `--prepare` serveur arrêté, `--only 183,184` |
| `test-npc-store.py` | boutique : prix payé, parchemin appris ou refusé (`--expect-refused`), revente |
| `test-spell.py` | sort en combat, invocation attendue, aucune exception (`--errors-log`) |
| `test-dungeon.py` | un donjon de l'entrée à la sortie, un vrai combat par salle |
| `test-doors.py` | portes à dalles (`OPEN_DOORS`) : paquets `GDC`/`GDF` reçus, un seul joueur franchit chaque porte ; `--closed` : contrôle porte fermée |
| `test-islands.py`, `test-suns.py` | îles de flotte : parcours complet ; chaque soleil change de carte |
| `test-zaap.py`, `test-crusher.py`, `test-infinity-shield.py` | règles de TemporiX |
| `test-travel.py` | voyage automatique (`BaG`, `player.travel`) : vrais trajets de carte en carte, aucune téléportation en route, refus attendus (`!x,y,super-zone`) |
| `test-annonce.py` | un joueur connecté reçoit ce qu'envoie une commande (annonce du Maître du Jeu `cs…`, expulsion `M018|…`, objet `OAK…`) ; `scripts/gm.py` = Maître du Jeu (commandes `BA…`, fin des réponses repérée par `ping`/`pong`) |
| `test-restore-player.sh` | `restore-player.sh` ne remet que le personnage visé (base de test, shell) |
| `simulate-temporix-shield.py` | calcul sans serveur : rang du Bouclier de l'Infini du niveau 1 à 200 (cible ~600) et marchands rentables à briser ; à relancer après un changement d'XP, de butin ou de prix |

Préparer un personnage, serveur **arrêté** (il garde les personnages en mémoire et écraserait la base) : `give-items.py` (objets, `--kamas`),
`move-character.py`, `perfect-items.py` (jets parfaits), `elemental-potion.py` (potion de forgemagie élémentaire sur des armes), `create-character.py` (« The Lynx », Sacrieur 200 ; `--spells-only` ; `--race 9
--name "Cra Test"`). Tous rejouables ; `create-character.py` **supprime et recrée** le personnage du même nom ; à relancer après `make reset-db`.
