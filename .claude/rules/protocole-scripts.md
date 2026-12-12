---
paths:
  - "scripts/smoke-*.py"
  - "scripts/*bot*.py"
  - "scripts/dofusbot/**"
  - "scripts/log4j2-debug.xml"
---

# Scripts protocole (client « headless »)

Les scripts Python parlent le protocole Dofus 1.29.1 directement : c'est notre seul moyen de tester
« en jeu » sans client graphique.

- Paquets terminés par `\0` côté serveur ; envoi `PAQUET\n\0`. Réutiliser `crypt()` et
  `recv_packets(sock, until, timeout)` de `scripts/smoke-login.py` via `importlib.import_module("smoke-login")`
  (tiret dans le nom → pas d'`import` direct).
- Realm (4444) : `HC<clé>` → envoyer `1.29.1` → `utilisateur\n#1<crypt>` → `AH…` (serveurs) →
  `AX<id>` → `AYK ip:port;ticket`.
- Jeu (5555) : `HG` → `AT<ticket>` → `ATK0` → `AL` → `ALK…|nb|id;nom;…` → `AS<id>` → `ASK…` → `GC1`
  (entrée en jeu ; le serveur envoie notamment `Ow<poids>|<max>` et les sprites de la carte).
- Chiffrement du mot de passe : `HASH[(a//16 + b) % 64] + HASH[(a%16 + b) % 64]` avec la clé `HC`.
- Compte de test : `test` / `test`. Ne pas modifier le personnage de l'humain (« Agygu ») dans un script
  qui agit (déplacement, combat, achat) : créer/utiliser un personnage de test dédié.
- `Ak0`, `Ag`, `QL`, `CWJ`, `CWV`, `ScreenInfo` non gérés = normal.
- Pour voir ce que le vrai client envoie : `make debug` puis lire `server/logs/network-debug.log`
  (Recv `<<` / Send `>>`). C'est la référence pour reproduire un flux.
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
