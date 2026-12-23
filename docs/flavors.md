# Flavors : plusieurs jeux sur un seul moteur

Une *flavor* est un jeu complet construit sur le même moteur (serveur Araknemu + client Flash 1.29 patché) :
`dofus` (Dofus 1.29 moddé, par défaut) et `flotte` (La Deuxième Flotte, conversion totale post-apo maritime).
`temporix` (Dofus TemporiX, 12/12) = Dofus 1.29 avec des règles de serveur Temporis : voir la dernière section.

**Confort** : commun à tous les jeux, jamais copié par jeu (`mods/server/mods.env`, `mods/client/mods.env`, `docs/confort.md`).

## Principe
- **Un seul code**, sur `main` : `server/` (Java), `mods/client/as2/`, `scripts/`. Pas de branche par jeu.
- **Un calque par jeu** dans `flavors/<jeu>/` : réglages, données SQL, surcharges des mods client
  (plus tard : textes du client et contenu écrit en YAML).
- **Une base et un client par jeu** : les personnages ne se mélangent jamais ; changer de jeu =
  `make dofus` ou `make flotte` (fenêtre du jeu fermée) : arrêt du serveur si c'est l'autre jeu, choix du jeu,
  client créé s'il manque, démarrage, ouverture du client. Briques séparées : `make stop`, `make use F=…`, `make start`.
- Toute nouvelle mécanique moteur est une option de config au **défaut neutre** ; chaque jeu l'active ou non
  dans son `flavor.env` (le confort, lui, est activé partout). Une amélioration du moteur profite donc à tous les jeux.

## Contenu d'une flavor
| Fichier | Rôle |
|---|---|
| `flavor.env` | `DB_NAME`, `CLIENT_DIR`, `FLAVOR_TITLE`, rates et options moteur (`: "${VAR:=valeur}"`) |
| `client.env` | surcharges de `mods/client/mods.env` (`KEY=valeur`), appliquées par `patch-client.sh` |
| `sql/*.sql` | appliqués par `reset-db.sh` après le seed StarLoco et `mods/sql/` (idempotents, jamais ACCOUNT/PLAYER) |
| `content/`, `lang/` | réservés : contenu en YAML et textes du client (étapes suivantes) |

| Jeu | Base | Client |
|---|---|---|
| `dofus` | `araknemu_clean` | `client/` |
| `flotte` | `araknemu_flotte` | `build/clients/flotte/` (clone APFS de `client/`, quasi sans place disque) |
| `temporix` | `araknemu_temporix` | `build/clients/temporix/` (idem) |

## Feuille de route de La Deuxième Flotte sur ce moteur
| Idée du pitch | Ce que le moteur sait déjà faire | Travail à prévoir |
|---|---|---|
| Combat PA/PM/PO/ligne de vue/poussée, IA | natif | données |
| Îles par tranche de niveau | cartes 1.29 existantes, isolées, retournées en miroir, décor remplacé (`build_flavor.py`, `flavor_maps.py`) ; carte du monde dessinée (`build_flavor_worldmap.py`) ; voyage en bateau par PNJ | fait (îles 1 à 8) ; cartes dessinées de zéro = plus tard |
| Monstres, sorts, objets humoristiques | tables SQL + mod de textes client ; graphismes existants réutilisés | fait (îles 1 à 8) |
| Panoplies | natif | données |
| Donjons à clef (3-4 salles + boss) | `REM_OBJECT` + `TELEPORT`, groupe fixe par salle, `WIN_FIGHT_TELEPORT` (natif) | fait (îles 1 à 8) |
| Craft des clefs et équipements | à vérifier dans Araknemu | moteur, commun aux deux jeux |
| Navire-Base (banque, atelier, carte) | une carte + PNJ banquier (corrigé) | données ; atelier dépend du craft |
| Îles débloquées par améliorations du navire | conditions de questions PNJ (`npc.dialog.conditions`, 2/12) | fait : la traversée exige l'objet d'amélioration |
| Quêtes | `QuestService` (fenêtre « Tes quêtes », état dans `PLAYER_QUEST`) + dialogues à états (`expand_quests`), actions `QUEST_START`/`QUEST_END`/`ADD_OBJECTS`/`REM_OBJECTS`/`ADD_XP`/`ADD_KAMAS`/`SAVE_POS` | fait (2 par île) ; « tuer N » = rapporter une preuve |
| Fruits d'Écho | Friandises consommables (`FruitItem`, `player.fruit.itemType`) : bonus permanent, un seul à la fois (`PLAYER_FRUIT`) ; fruits élémentaires (dégâts convertis) | fait (5/12) : caractéristiques + 4 éléments ; passifs et sorts signature = plus tard |

## Contenu d'un jeu : `scripts/build_flavor.py` (30/11)
Le contenu jouable est décrit en JSON dans `flavors/<jeu>/content/<île>.json` (le dossier de design d'origine,
en Markdown, est rangé à côté). `python3 -I scripts/build_flavor.py [--flavor flotte] [--check]` le compile en :

| Sortie (générée, versionnée) | Rôle |
|---|---|
| `flavors/<jeu>/sql/100-<île>.sql` | serveur : départ des classes (`PLAYER_RACE`, seule table `PLAYER*` permise), île isolée (sorties vers le monde Dofus coupées, conditions retirées, PNJ et monstres d'origine retirés), **liens manquants entre cartes voisines** (calculés sur les cases praticables), noms de zones, objets et panoplies, PNJ et dialogues, sorts, monstres, récompenses et drops, groupes |
| `flavors/<jeu>/client/as2/70-flavor-texts.as` | client : mod `MOD_FLAVOR_TEXTS` (activé dans `flavors/<jeu>/client.env`) qui répond à `DofusTranslator#getMonstersText`, `getSpellText`, `getItemUnicText`, `getItemSetText`, `getNonPlayableCharactersText`, `getDialogQuestionText`, `getDialogResponseText`, `getMapSubAreaText`, `getMapAreaText` pour les identifiants du jeu ; `getMapText` (coordonnées propres de l'île), `getMapAreaInfos` (super-zone du jeu → carte du monde), et retourne l'image de fond des cartes en miroir (`MapHandler#build`) |

Fichiers de carte et carte du monde (client du jeu seulement, jamais `client/`) :

| Outil | Rôle |
|---|---|
| `scripts/flavor_maps.py` | bibliothèque du miroir (cases, pentes `1 + coins O=1 N=2 E=4 S=8`, rotations/retournements des calques, placements de combat, directions) et du remplacement de décor ; en outil (`--flavor --client`, appelé par `patch-client.sh`), écrit `data/maps/<id>_<date>.swf` **en clair** à partir des lignes `UPDATE maps SET mapData` du SQL généré et de l'en-tête du fichier d'origine (`…X.swf` : fond, musique). Le serveur envoie une clé vide (`GDM|id|date|`) : le client charge le fichier sans « X » |
| `scripts/gfx_bounds.py` | taille (boîte englobante, ancrage sur la case) des objets de décor `clips/gfx/o*.swf`, lue dans les SWF sans rendu ; `python3 -I scripts/gfx_bounds.py --client client 111 1178` ; utilisée par le garde-fou `check_decor` |
| `scripts/build_flavor_worldmap.py` | dessine la carte du monde (Pillow : lancer **sans** `-I`) et l'écrit en `flavors/<jeu>/client/files/clips/maps/<super-zone>.swf` (versionné, copié dans le client par `patch-client.sh`) : symboles `i_j` = morceaux de 15 x 15 cartes, 600 x 345 px (40 x 23 par carte) ; `--preview fichier.png` |

Règles : identifiants propres au jeu (monstres et sorts 5001+, objets 50001+, panoplies 501+, PNJ 9001+, questions et
réponses 90101+, groupes 90001+) ; sprites et races empruntés à des monstres du client (`gfx_from`, `race_from`),
animations à des sorts existants (`sprite_from`), icônes à des objets (`icon_from`), apparences à des PNJ (`look_from`) ; IA = script Groovy
`server/scripts/ai/<Nom>.groovy` (nom = classe en majuscules, 12 caractères max), chargé au premier combat qui l'utilise : modifier un script
exige un redémarrage du serveur (`make restart`) ou `fight.ai.scripts.hot-reload = true`.
Animations (6/12) : 92 sorts sources différents, au plus 3 sorts de monstre par animation, jamais deux fois la même sur
une île ; choisir un `sprite_from` du thème du sort (élément, soin, armure, boost, invocation) peu utilisé ailleurs.
Portée modifiable (6/12, `build_flavor.py#mark_modifiable_range`) : sorts à distance (portée max > 1) des tireurs
(`FERKITER`), soigneurs (`FERHEALER`) et boss (IA propre) → sensibles aux retraits/bonus de portée (27 monstres sur 49) ;
les cogneurs non. Surcharge `"modifiable_range": true|false` sur un monstre ou un sort.
Les cartes et déclencheurs d'origine sont lus dans la base de référence `araknemu_clean` (`--source-db`) pour que la
sortie reste déterministe. Assertions : sorts/monstres/groupes référencés existants, IA présentes, groupes sur l'île.

Après une modification du contenu : `python3 -I scripts/build_flavor.py`, `python3 scripts/build_flavor_worldmap.py`
(si l'île change de forme ou de nom), puis (serveur de ce jeu arrêté) `FLAVOR=flotte make reload-data` ; le client
est mis à jour par `make flotte` (re-patch automatique dès qu'un fichier de `mods/client`, `flavors/<jeu>/client*`
ou `flavors/<jeu>/sql` est plus récent que son `loader.swf`).

### Île 1 : l'Île de la Ferraille (`content/ile-de-la-ferraille.json`)
- Cartes : l'ancienne île des Wabbits (sous-zone 161, 35 cartes), **retournée gauche-droite** (1/12) : chaque carte
  en miroir, l'île entière aussi, nouvelles coordonnées x -2..2 / y -4..4 (`origin` [24, -6] : x = 24 - x d'origine,
  y = y d'origine + 6). Décor rappelant les Wabbits remplacé (`decor` : statues -> tour à canon / épave, maison
  Wabbit -> maison, murets à oreilles -> rochers, carottes -> caisses / tonneaux, piliers -> fourneau de métal ;
  repérés par leur part d'usage dans les sous-zones Wabbit, choix vérifiés sur des planches ffdec). Les cases du
  JSON (départ, PNJ) sont celles des cartes finales. Départ et respawn : plage sud, carte 819 (1,3) case 175.
  73 liens d'origine + 39 liens générés (les cartes 803/804 étaient inaccessibles, le passage 831 -> 830 exigeait
  l'objet 960) ; vérifié : les 119 déclencheurs partent et arrivent sur des cases praticables, 35/35 cartes
  atteignables depuis le départ, bot 12/12 combats sur 33 cartes.
- Carte du monde : super-zone 10 « L'Archipel de la Coupure » (`AREA.SUPERAREA_ID` = 10 : la téléportation MJ par
  la carte cherche dans cette super-zone), `clips/maps/10.swf` dessiné (île, zones, épave, village, casse d'Yvon,
  îles inconnues dans la brume).
- Zones (nord y=-4 -> sud y=4 ; sous-zones 161 Terrils de la Casse, 1101 Plage aux Pious, 1102 Village du Dégrippant,
  champ `subareas` du JSON) : village sans monstre au sud ; Plage aux Pious (1 Piou par groupe : un niveau 1
  gagne, deux Pious le battent) ; Dunes de la Casse (Pious + Rats) ; Cimetière des Coques (Rats, Crabes, Marmites) ;
  Parvis des Vis-Sans-Fin (Crabes, Marmites, Écrous-Bâtons) ; Yvon Rouiller et sa garde sur la carte 825 (pointe
  nord) en attendant le donjon.
- IA : `FerKiter` (Piou : tire puis recule), `FerRusher` (Rat : retrait PA puis morsure, ne recule pas), `FerTank`
  (Crabe : bouclier, se colle), `FerHealer` (Marmite : soigne sous 65 %, repousse au contact), `FerPusher`
  (Écrou-Bâton : poussée, graissage), `FerYvon` (bouclier sous 90 %, invoque un Rat s'il a moins de 2 alliés).
- Objets (42, ids 50001-50042, extraits du dossier de design) : 12 ressources, 2 consommables (soin hors combat),
  la clef, les voiles, 4 armes, 21 équipements, 2 panoplies (501 Goudron-et-Plumes, 502 Brico-Lourd), le Fruit du
  Coup-de-Boulon (type Dofus : vitalité et intelligence). Drops des monstres = taux et prospection du design.
- PNJ : Jean-Marteau de la Bricole (plage d'arrivée, 819 case 146) et Gertrude du Dégrippant (village, 832 case 256),
  répliques du design et texte d'introduction de leur quête.
- Panoplies (1/12, hors dossier de design) : Soudeur Fou (intelligence, niv. 11-14, pièces rouges du Piou Rouge,
  avec l'Amulette Louche-Chaude) et Marée Noire (chance, niv. 13-17, pièces bleues du Piou Bleu, avec l'Anneau
  Rondelle-du-Bonheur) ; +1 PA à 5 pièces. Pièces en drop sur Marmite, Écrou-Bâton et Yvon.
- Décor remplacé : garde-fous de taille et de blocage dans `build_flavor.py` (`check_decor`, `unblock_paths`,
  `check_layout`), tailles des objets par `scripts/gfx_bounds.py`.
- Soleils : les deux îles passent le garde-fou `dead_suns` de `build_flavor.py` (chaque soleil visible change de carte) ;
  test réel avec un personnage : `scripts/test-suns.py`.
- Drops provisoires (1/12) : faute de craft, les 19 objets prévus par recette (équipements, armes, consommables,
  clé, voiles) tombent du monstre de leur niveau, à 1-5 % avant le ×50 (`_drops_sans_craft` du JSON). À retirer
  avec l'arrivée du craft.
- Pas encore faits : craft (pas de métiers), conditions d'objets,
  donjon en 4 salles, mécanique « tôle cassée contre un mur », passif et sort du Fruit d'Écho, Navire-Base.
  Le fond (image `backgroundNum`) des cartes en miroir est retourné par le mod client : à vérifier en jeu.

## Quêtes, voyages et donjons (2/12)

Moteur (commun aux jeux, neutre par défaut) :
- `npc.dialog.conditions` (`DIALOG_CONDITIONS`, `true` pour tous les jeux dans `mods/server/mods.env` depuis le 18/12) : la condition d'une question
  (`NPC_QUESTION.CONDITIONS`, `DialogCondition`) est évaluée ; le PNJ pose la **première** question d'ouverture
  (`NPC.QUESTIONS`, 255 caractères depuis `mods/sql/050-starloco-quests.sql`) dont la condition passe. Syntaxe : `PO=objet[,n]` (au moins n), `PO!objet`
  (aucun), `QE=quête`/`QE!quête` (en cours), `QT=quête`/`QT!quête` (finie), `QO=objectif`/`QO!objectif` (objectif de quête fait),
  `PL>n`/`PL<n`/`PL=n`, `PG=classe`, `&` puis `|` (pas de parenthèses) ; tout le reste = vrai (ancien comportement).
- Actions de réponse ajoutées : `ADD_OBJECTS id,n;id,n`, `REM_OBJECTS id,n;…` (réponse visible seulement si tout est
  en inventaire), `ADD_XP n`, `ADD_KAMAS n`, `SAVE_POS carte,case` (point de retour, comme un zaap), `FIGHT monstre,grade;…`
  (ferme le dialogue et lance un combat contre ces monstres). Une action de chaque type par réponse (clé primaire) ;
  appliquées dans l'ordre alphabétique (ADD_* avant REM_* : `build_flavor.py` refuse un objet à la fois donné et repris),
  sauf `NEXT`, toujours en dernier (la question suivante voit l'effet des autres actions).
- Réponse d'id **négatif** dans `NPC_QUESTION.RESPONSE_IDS` : jamais affichée, ses actions sont faites quand la question est
  posée (si elles sont possibles), avant de calculer les réponses affichées. Sert aux objectifs « parler à » et aux quêtes
  prises en parlant.
- Quêtes suivies (`game/quest/QuestService`) : `QUEST_TEMPLATE` = une ligne par étape (`STEP_ORDER`, récompense `REWARD_XP`
  x `quest.rate.xp`, `REWARD_KAMAS`, `REWARD_ITEMS id,n;…` donnée quand tous les objectifs de l'étape sont atteints, puis étape
  suivante ou quête finie) ; vide = fenêtre vide, jeu inchangé. Objectifs (`OBJECTIVES`, `;`) : `id` (action `QUEST_OBJECTIVE
  quête,objectif[,objectif]`, réponse visible seulement s'ils sont dans l'étape en cours et pas faits), `id,objet,n` (coché tant
  que le personnage possède l'objet), `id,kill,monstre,n` (n monstres dans un combat JcM gagné), `id,map,carte` (arrivée sur la
  carte) ; suffixe `@classe` = objectif d'une seule classe. État par personnage `PLAYER_QUEST` (étape en cours `STEP_ID`, objectifs
  faits `OBJECTIVES`) ; actions `QUEST_START id` / `QUEST_END id` ; messages `Im054` (nouvelle), `Im055` (mise à jour), `Im056`
  (finie) ; paquets du vrai client : `QL` -> `QL+id;finie;ordre|…`, `QS<id>` -> `QS quête|étape|objectif,coché;…|précédente|suivante|dialogue;`.
  Tables créées et mises à niveau, anciens objets « Mission » convertis par `scripts/migrate-db.sh` (`start-server.sh`, `reset-db.sh`).
- Quêtes de StarLoco (17, Incarnam et Astrub) : `mods/sql/050-starloco-quests.sql`, portées des scripts Lua de StarLoco (écarts
  en tête du fichier). Pas portées : 45 (PNJ Wilde Pyrite absent des données), 186, 198, 230, 1054 (sans étapes en Lua) ; les 410
  quêtes des tables SQL `quest*` de StarLoco n'y fonctionnent pas (actions 40-42 commentées dans `Action.java`). Test :
  `scripts/test-quests.py`.
- Objets de quête (type 24, super-type QUEST) : fabrique ajoutée (sinon `NoSuchElementException` à la création).

Contenu (`build_flavor.py`) :
- `quests` : `id` (aussi l'étape ; objectifs `id x 10 + n`), un donneur, `require` [objet, n, consommé ?], `rewards`, répliques `intro` / `in_progress` / `ready` /
  `completion` → ligne `QUEST_TEMPLATE`, textes client `QQ`/`QS`/`QO` (`getQuest*Text`, boussole vers le donneur),
  questions `question_base + 0..8`, réponses `response_base + 0..14` (`expand_quests`). Étapes « tuer » = preuve qui
  tombe du monstre ; « fabriquer » = montrer l'objet (pas de craft).
- Réponses PNJ à plusieurs actions : `[[type, argument], …]` ; `@arrival:<île>` (arrivée du bateau) et
  `@dungeon:<île>` (salle 1) résolus à la génération. Traversée = `TELEPORT` + `SAVE_POS` + `LEAVE`.
- `dungeon` : salles = cartes de donjon Dofus recyclées (pas sur l'île), case d'arrivée calculée (grande zone
  praticable, hors placements), un groupe fixe par salle (`MAX_SIZE` 0), victoire → salle suivante, la dernière →
  `exit` ; coordonnées affichées = celles de la carte d'entrée (`coords_from`) ; sous-zone renommée, rattachée à la
  zone de l'île.
- Plusieurs fichiers de contenu (une île chacun) : un SQL par île, textes client et icônes fusionnés ; une seule île
  porte `start` (départ des classes), les autres `arrival`.
- Test par protocole : `scripts/test-dialog.py --npc N --path q:r,q:r --end q --items id:+n --xp n --kamas n --map m --quest id:active|finished|none [--objectives 1,0]`
  (inventaire préparé par `give-items.py [--with-effects]`, serveur arrêté).

### Île 1 (corrections du 2/12)
- Quêtes jouables : « Des Plumes dans l'Engrenage » (Gertrude : 5 Plumes Mazoutées + un Sandwich → Clé de la Casse,
  2 grogs, 220 XP, 90 kamas) puis « Vis-à-Vis avec Yvon » (Jean-Marteau : Écrou Sacré d'Yvon + Voiles de
  Fortune-de-Pot → Anneau Rondelle-du-Bonheur, 650 XP, 250 kamas).
- Sortie de l'île : Jean-Marteau propose la traversée vers les Terres du Sel-à-Vie dès que le personnage a les Voiles.
- Donjon « La Casse aux Vis-Sans-Fin » : Vigile de la Casse (pointe nord, 825), 4 salles du donjon des Rats du Château
  d'Amakna (10142, 10144, 10146, 10148), Yvon en salle 4 ; le groupe provisoire d'Yvon sur 825 est retiré.

### Île 2 : les Terres du Sel-à-Vie (`content/terres-du-sel-a-vie.json`, niv. 15-35)
- Cartes : Champs d'Astrub (98) + calanques d'Astrub (335), 50 cartes en miroir (`origin` [18, -26] : x 5..14,
  y -3..3, à l'est de l'île 1). Arrivée : Ponton du Marais Salant (10175 case 239, Alain Gourmand).
- Zones (ouest → est) : Potagers Noyés (Navets), Marais Salants (Navets, Goélands), Champs des Épouvantails,
  Cuisines du Bouillon-Cube (Épouvantails, Marmitons), Saloir du Duc (Marmitons, Cochons-Salés).
- PNJ : Alain Gourmand (quête 1, retour vers l'île 1), Maître Pot-au-Feu (7454, quête 2), Portier de la Marmite (7453).
- Donjon « La Marmite Royale » : salles 9768-9771 (donjon des Champs), Duc de la Moutarde-au-Nez (IA `SELDUC`).
- 4 panoplies, une par élément : Cul-Salé (chance), Chou-Fleur-de-Lys (intelligence), Cochon-Salé (force) et Goéland
  Chapardeur (agilité) ajoutées hors dossier de design. Tout équipement, la clé et la Coque tombent des monstres.
- Pas encore : mécanique « Moutarde qui Monte » au contact, Fruit d'Écho actif.

## Îles 3 à 8 (3/12)

| # | Île (`content/*.json`) | Niv. | Arrivée | Donjon (entrée -> salles) | Quêtes | IA du boss |
|---|---|---|---|---|---|---|
| 3 | `clochers-engloutis` (55 cartes) | 30-50 | 10790:326 | 4908 -> 1505, 1504, 12130, 1507 | 1201, 1202 | `CloFulgence` |
| 4 | `bastion-du-tampon-humide` (48) | 45-65 | 9466:419 | 4221 -> 9592, 9601, 9597, 9724 | 1301, 1302 | `BasThibault` |
| 5 | `caldeira-des-forges-molles` (51) | 55-75 | 12139:383 | 4693 -> 10191, 10193, 10195, 10194 | 1401, 1402 | `CalRognard` |
| 6 | `canopee-des-mats-pendus` (53) | 65-85 | 10739:253 | 11186 -> 11072, 11071, 11073, 11069 | 1501, 1502 | `CanAmiral` |
| 7 | `banquise-des-chroniques` (53) | 75-92 | 9979:256 | 9946 -> 10019, 10020, 10024, 10025 | 1601, 1602 | `BanGodefroy` |
| 8 | `oeil-de-la-coupure` (42) | 85-100 | 10318:415 | 9557 -> 11973, 11972, 11974, 11976 | 1701, 1702 | `OeiAlderic` (+ `OeiTricheur`) |

Numéros de l'île n (k = n - 1) : monstres et sorts 5001 + 100k, objets 50000 + 100k + …, PNJ 9001 + 10k, questions et
réponses 90000 + 1000k, quêtes 1001 + 100k. Dans les objets : `+13` trophée du boss, `+16` clé du donjon, `+17`
amélioration du navire (elle ouvre la traversée vers l'île n + 1), `+18` Fruit d'Écho. La quête 1602 (île 7) demande de
montrer les sept trophées ; rien n'est repris.

Options de contenu ajoutées :
- `order` : rang de l'île (ordre de génération, route sur la carte du monde).
- `blocks` : `[{"maps": […], "shift": [dx, dy]}]` : rapproche des zones Dofus éloignées pour composer une île.
- `sun_links` : au moins un soleil visible vers chaque carte voisine (sinon un passage ajouté est introuvable en jeu).
- Soleils cohérents (5/12, garde-fous de `check_layout`) : tout passage entre deux cartes de l'île mène à une **voisine
  directe** (sinon écarté : liens Dofus en diagonale ou entre zones recollées par `blocks`, ex. 18,15 -> 11,18 aux
  Clochers ; `keep_links: ["carte:case"]` pour en garder un voulu), et son soleil est sur le **bord de la zone
  praticable qui fait face** à cette voisine (`facing` : bord le plus proche, égalité comprise, ou à 2 demi-cases au
  plus). Un lien d'origine posé sur un autre bord est écarté et remplacé par un lien généré ; un lien généré qui ne
  trouve aucune case du bon côté n'est pas ajouté si l'île reste reliée sans lui (Caldeira 12138, 12141, 12143).
- `label_side` : `left` ou `below` pour le nom de l'île sur la carte du monde.
- `give` (quête) : texte de la réponse de rendu (défaut « Voici : … », ou « Regarde : … » si rien n'est consommé).
- `build_flavor.py --only <île> [--out dossier]` : contrôle une seule île sans toucher aux fichiers générés.

Champs et garde-fous ajoutés par l'audit du 5/12 (`build_flavor.py`) :
- Monstre : `max_summons` (défaut 1, 1 à 8 ; seulement pour un monstre qui a un sort `summon`). Émis dans
  `CHARACTERISTICS` (`h:<n>`, `MAX_SUMMONED_CREATURES`) : sans elle le plafond d'invocations est 0 et le sort ne fait rien.
  Tout monstre qui a un sort d'invocation reçoit la caractéristique ; `max_summons` sans sort d'invocation = erreur.
- Sort : `no_self: true` autorise un soin de portée minimale > 0 (sinon erreur : un soigneur seul ne pourrait plus se
  soigner ; écrire `range: [0, n]`).
- Objet : `icon_shared_ok: true` autorise le partage de son icône avec un autre objet (sinon erreur : une icône par objet,
  toutes îles confondues, ce qui était avant limité à l'intérieur d'une île d'ordre >= 3). Un Fruit d'Écho (type 23) sans
  `stats` = erreur.
- Île : `subareas` = `{"<sous-zone>": [cartes…]}` : `UPDATE maps SET SUBAREA_ID`, et le client lit la sous-zone dans
  `getMapText(id).sa` (`LDDF.ft.MAP[id] = [x, y, sous-zone]`, repéré par `as2-dis.py` : `DofusMap#subarea`). Chaque clé doit
  être dans `subarea_names` (nom) et dans la table `SUBAREA` ; toute clé de `subarea_names` doit contenir au moins une carte
  de l'île (la sous-zone d'une carte est celle de la base, sauf `subareas`), sinon erreur. Un identifiant neuf (absent de
  `SUBAREA`) est créé (`INSERT … ON DUPLICATE KEY UPDATE`, zone de l'île, nom de `subarea_names`, hors conquête).
- Île : `keep_internal` = `[[carte, case], …]` (cases des cartes **finales**, après miroir) : déclencheurs d'origine qui
  ramènent sur la même carte et qu'il faut garder (téléport interne voulu). Par défaut ils sont écartés (la carte se
  recharge pour rien : 9457:260 d'origine vers elle-même). Attention : certains relient des zones d'une carte
  (Bastion 9463:189 et 9463:364) : les écarter coupe l'île (garde-fou « cartes inatteignables »), il faut alors les lister.
- Salle de donjon : `places` = `[[cases équipe 0…], [cases équipe 1…]]` ou texte brut `maps.places` (`« xx…|yy… »`) : remplace les placements de
  combat de la carte (`UPDATE maps SET places`). Chaque équipe doit avoir au moins autant de cases praticables que la salle
  a de monstres. Sans `places`, les placements d'origine posés sur un obstacle sont écartés (message à la génération).
- Déclencheurs (`island_layout`) : une arrivée posée sur une case de passage est recalée ; les déclencheurs inatteignables
  à pied, sans soleil et qui ne servent pas d'arrivée sont retirés (liste affichée à la génération). `check_layout`
  vérifie : aucun passage vers la même carte hors `keep_internal`, aucune arrivée sur un passage, aucun passage introuvable.
- Placements de combat : `join_places` ne garde que les cases praticables ; `check_layout` refuse une place sur un
  obstacle et exige, sur une carte où apparaît un groupe, qu'une équipe ait au moins `max_size` places (groupe fixe :
  son nombre de monstres).
- Quêtes : la question d'ouverture de chaque quête (proposition et « en cours ») propose « Parlons de la traversée. »
  (`NEXT` vers les questions d'ouverture conditionnées qui contiennent un `TELEPORT @arrival:`) : la réponse n'apparaît
  qu'avec l'objet d'amélioration du navire (`NextQuestion.check`). `NEXT` accepte plusieurs questions `"a;b"`. Le texte de
  rendu par défaut est `Voici : …` si un objet est consommé, `Regarde : …` sinon ; une réponse de plus de 250 caractères
  est une erreur (plus de troncature).
- Textes : « vers/sur/dans/à/de/jusqu'à La|Le + Majuscule » (`vers La Canopée`) est une erreur (article en minuscule).
- `build_flavor.py` : `--client` vaut par défaut `$LDDF_CLIENT_DIR`, sinon `<dépôt>/client`, sinon le client du checkout
  principal (worktree) ; `--out <dossier>` seul (sans `--only`) génère toutes les îles hors du dépôt ; `--content-dir
  <dossier>` lit une copie des JSON ; `--lenient` affiche les erreurs des garde-fous sans arrêter (diagnostic).

Textes client : un ou plusieurs `71-<île>-N.as` par île, marqués `// @data` en 2e ligne. Chacun devient un DoAction à part
(la table de constantes d'un DoAction est limitée à 64 Ko).

Garde-fous ajoutés (échec de la génération) : carte de l'île inaccessible à pied depuis le débarcadère ; arrivée sans
retour possible vers le débarcadère (`stranded_arrivals`) ; arrivée serrée entre des cases de passage recalée
(`clear_arrivals`) ; placement de combat isolé retiré (`join_places`) ; déclencheur d'origine posé sur une case non praticable
ignoré. `transform_map` remet `o2int` à 0 quand un objet interactif est remplacé (sinon le décor reste cliquable).
Chaque île doit avoir une panoplie intelligence (intelligence dans son dernier bonus) dont toutes les pièces tombent de
monstres placés dans un groupe hors donjon (`check_all`, règle de l'humain du 4/12) : le boss peut doubler une pièce,
jamais en être la seule source.

Aperçus sans le client : `scripts/render_map.py` (cartes) et `scripts/render_gfx.py` (monstres, PNJ, icônes), voir leur
en-tête. Le rendu réel reste à valider en jeu.

Pas encore fait, ou approché : passifs et sorts signature des Fruits d'Écho (les fruits se mangent et donnent un bonus
permanent, voir « Fruits d'Écho consommables ») ; mécaniques spéciales des dossiers de design (Fracture Glaciaire, Bornes et Expropriation, anneau qui pousse,
retour en arrière de l'île 8), remplacées par des sorts classiques ; pas de bonus « tacle » ni « vol de vie » sur
les objets ; décor d'origine conservé dans les salles de donjon.

Vérifié par protocole le 3/12 (instance de test) : les 883 soleils des six îles (`test-suns.py`), les traversées, les 12 quêtes et les
6 entrées de donjon (`test-islands.py`), les 268 objets chargés en inventaire et tous présents dans un butin, les six boss affrontés.

## Fruits d'Écho consommables (5/12)

Un Fruit d'Écho est une **Friandise** (type 42, `"type": 42` dans le JSON) : bouton « Utiliser » dans l'inventaire. Le
manger donne un bonus **permanent** ; en manger un autre **remplace** le précédent (un seul fruit actif par personnage,
table `PLAYER_FRUIT`, créée par `migrate-db.sh`). Option serveur `player.fruit.itemType`
(`FRUIT_ITEM_TYPE=42` dans `flavors/flotte/flavor.env`, 0 = désactivé, défaut).

- Bonus : les caractéristiques tirées de l'objet mangé (`stats`), affichées dans la colonne « dons » des
  caractéristiques ; la vitalité monte la vie max (vie pleine gardée pleine à la connexion). Les effets spéciaux
  (initiative, prospection, pods) s'appliquent comme ceux de l'équipement (`PlayerCharacteristics#setFruit`, gardés par
  `rebuildSpecialEffects`).
- `"element": "fire"` (`earth`, `water`, `air`, `neutral`) : effet 700 (`2bc#63#0#0#Feu`, texte = nom de l'élément) ;
  tous les dégâts **des sorts** du mangeur (dégâts directs 96-100 et vols de vie 91-95, poisons compris) passent dans
  cet élément, donc calculés sur la caractéristique de l'élément et réduits par les résistances de la cible
  (`EffectsHandler#attackEffectId`, `cast.action() instanceof Spell`). Armes et corps à corps gardent leur élément.
  Soins et autres effets inchangés. Seuls les joueurs : pas leurs invocations.
- Affichage (comme les bonbons) : le serveur envoie le fruit mangé en case 20 (`FruitBuffEntry`, id `0x7FFFFFF0`,
  jamais stocké ; `OAKO` au `GameJoined` et à chaque repas, `OR` avant le remplacement) → barre des bonbons en haut
  de l'écran (`dofus.graphics.gapi.ui.Buff`), clic = ses effets. Mod client `MOD_FRUITS` (`57-fruits.as`, activé par
  `flavors/flotte/client.env`) : texte de l'effet 700 « Tous vos sorts frappent en #4 », et grimoire/infobulles de
  sorts avec les dégâts dans l'élément du fruit (`Spell#getSpellLevelText` 0 et 1).
- Les fruits ne se mangent pas en combat (placement compris).
- Fruits élémentaires (sans caractéristiques), lâchés par les boss à 4 %, 100 de prospection : Fruit de la Glaise
  (terre, 50149, Duc de la Moutarde), Fruit du Ressac (eau, 50246, Père Fulgence), Fruit de la Braise (feu, 50448,
  Maître Rognard), Fruit du Grand Large (air, 50546, Amiral Borgne). Les 8 fruits d'île (stats) : 100 de prospection.
- Garde de `build_flavor.py` : un fruit sans `stats` ni `element` = erreur ; `element` hors fruit = erreur ; type 23 refusé.
- Migration (`migrate-db.sh`) : un fruit encore porté dans un emplacement de Dofus revient dans l'inventaire ; les
  fruits élémentaires déjà possédés reçoivent l'effet 700 (sinon aucun effet affiché) ; les amulettes des îles 2-8
  déjà possédées reçoivent le +1 PA.
- Tests : `FruitTest`, `EffectsHandlerTest#applyDamageWithFruitElement` / `#attackEffectId`, `GameConfigurationTest`.

Amulettes droppables des îles 2 à 8 : `+1 PA` (`"pa": [1, 1]`), cumulable avec le PA du bonus 5 pièces des panoplies.
Armes feu renforcées (5/12) : dégâts ×1,3 à ×1,5, au niveau des armes force (terre + neutre) du même niveau + 10 %.
Les armes possédées reprennent les dégâts du modèle au démarrage (`migrate-db.sh`, 1re ligne de dégâts).
Bottes des îles 3 à 8 (toutes, 5/12) : `+1 PM` (`"pm": [1, 1]`, en tête des `stats`), cumulable avec le PM des panoplies.
Les exemplaires déjà possédés reçoivent ce PA/PM au démarrage (`migrate-db.sh`, idempotent).

## Marchands : parchemins de sort et rachat des ressources (6/12)

Un marchand par île (PNJ `9004`, `9014`, … `9074`, question `98001 + 100 × (île - 1)`), sur la carte du premier PNJ
de l'île, menu **Acheter/Vendre** (client : `N.a = [1, 3]`).

- `"store"` d'un PNJ (JSON) : nom de catalogue de `build_flavor.py#STORES` ou liste d'identifiants d'objets →
  `NPC_TEMPLATE.STORE_ITEMS`. Catalogue `spell_scrolls` : les 26 parchemins de sort du client 1.29.1 (Flamiche,
  Libération, Foudroiement, invocations d'Arakne et de Chaferfu, Cawotte, les 8 maîtrises d'armes et les 12 sorts
  spéciaux de classe : Flèche de dispersion, Brokle, Félintion…), `price` 10 000 → `UPDATE ITEM_TEMPLATE SET PRICE`
  (prix d'achat, le même pour tout le jeu) et `_global.LDDF.ft.IP` (prix affiché par le client, qui lit sinon `p` dans
  ses données de langue : 1 kama pour 4 parchemins).
- Sorts spéciaux connus du client mais sans parchemin 1.29.1 (8/12) : **Boomerang perfide** (364, parchemin 10605 de
  la 1.39, inconnu du client) et **Marteau de Moon** (366, appris chez un PNJ en officiel) → parchemins propres au jeu
  `50043` et `50044` (île de la Ferraille, type 75, `"learns_spell": <sort>` → effet `25c#0#0#<sort>`), ajoutés au
  catalogue : 28 parchemins. Un objet vendu en boutique est dispensé de la règle « tombe d'un monstre ».
  Non vendus : Capture d'âmes (413) et Apprivoisement de monture (414), sans pierres d'âme ni montures dans Araknemu.
- Parchemins réparés par le convertisseur (tous les jeux) : StarLoco apprend le sort par `objectsactions` (type 6) et
  laissait l'effet 604 sans sort (`25c#0#0#0`) ou vide : effet `25c#0#0#<sort>` (Araknemu `LearnSpellEffect`).
- Sorts de classe réservés : condition `PG=n` du modèle (« Réservé aux Crâs »), vérifiée à l'utilisation si
  `player.item.useConditions` (`ITEM_USE_CONDITIONS=true`, tous les jeux ; `DialogCondition`, nouvel atome `PG`). Un
  parchemin d'une autre classe est refusé (« Im17 », impossible d'apprendre ce sort) et reste dans l'inventaire : il se
  revend 1 000 kamas (10 %).
- Revente des ressources (super-type 9) : `economy.npc.resourceSellPriceMultiplier` (`RESOURCE_SELL_RATE=1.0`,
  tous les jeux : prix plein ; défaut = `economy.npc.sellPriceMultiplier`, 0,1). Autres objets : 10 % inchangé. Le client
  affiche le gain avec son propre multiplicateur : mod `MOD_RESOURCE_SELL_PRICE` (`59-resource-sell-price.as`,
  `RESOURCE_SELL_PRICE_RATE`, actifs partout).
- Garde de `build_flavor.py` : catalogue inconnu, objet en double ou absent d'`ITEM_TEMPLATE`, deux prix pour un
  objet, deux PNJ sur la même case (cases dégagées proches proposées).
- Test : `scripts/test-npc-store.py` (achat, parchemin appris ou refusé, revente). Tests JUnit : `NpcStoreTest`,
  `UseObjectTest`, `DialogConditionTest`, `GameConfigurationTest`.

## Armes : 100 % des dégâts sur toute leur zone (8/12)

Option moteur `fight.weapon.areaAttenuation` (`WEAPON_AREA_ATTENUATION`, défaut `true` = vanilla : -10 % par case
d'éloignement du centre). `mods/server/mods.env` la met à `false` : le bâton (zone en T, 3 cases) et le marteau (croix, 4 cases hors
lanceur) infligent les mêmes dégâts sur chaque case ; idem vol de vie et soins d'arme. Les sorts restent dégressifs.
Depuis le 12/12, `false` dans tous les jeux (`mods/server/mods.env` ; `WEAPON_AREA_ATTENUATION=true make start` pour le vanilla). Code : `AbstractAttenuableAreaEffectHandler`.

## Dofus TemporiX (12/12)
Tout est activé par `flavors/temporix/flavor.env` ; défauts neutres ailleurs.

| Règle | Option (`flavor.env` -> `config.ini`) | Code |
|---|---|---|
| XP et drop x15, réapparition x6, 25 000 pods de base | `RATE_XP`, `RATE_DROP`, `RESPAWN_SPEED`, `sql/010-base.sql` | natif |
| 33 zaaps gratuits, découverts en passant sur leur carte, même super-zone | `ZAAPS` | `game/exploration/waypoint`, table `PLAYER_WAYPOINT` |
| Chaque équipement de la famille du monstre (± 10 niveaux, une douzaine en moyenne) a 3,5 % de chance de tomber par monstre battu, pour 100 de prospection (200 -> 7 %) : environ 1,7 par combat contre 4 monstres (guide : `docs/temporix-drops.md`) | `EQUIPMENT_DROP` (%) | `EquipmentDropProvider`, réserve `EQUIPMENT_DROP` générée par `scripts/build_temporix_drops.py` |
| Aucun butin ne demande plus de 100 de prospection (12/12) | aucune (données) | `flavors/temporix/sql/030-drop-discernment.sql` |
| Dofus : seulement sur les boss de donjon (niveau 30+), 4 % par boss, dont 1 % de Dofus rayonnants | `DOFUS_DROP`, `DOFUS_RADIANT`, `DOFUS_DROP_MIN_LEVEL` | idem ; table `DUNGEON_BOSS`, champ `boss` de `data/dungeons.json` (`build_dungeons.py`) |
| 1 équipement tombé sur 100 rayonnant : jets parfaits x1,5 arrondi au-dessus, même avec un seul bonus, effet 2000, nom doré | `RADIANT_CHANCE`, `MOD_RADIANT` | `RadiantItemFactory`, `61-radiant.as` |
| Résistances d'un joueur plafonnées à 50 % en combat (la fiche montre le total réel) | `MAX_RESISTANCE` | `PlayerFighterCharacteristics` |
| Dofus et Bouclier non échangeables entre joueurs (banque autorisée) | `DOFUS_LINKED` | `LinkedItemPolicy` |
| Concasseur (gfx 7021, carte 2051) : 50 à 80 % du poids des bonus en runes, 1000 objets ou piles à la fois ; commun à tous les jeux depuis le 13/12 (`docs/confort.md`) | `CRUSHER`, `MOD_CRUSHER` | `game/exploration/crusher` |
| Bouclier de l'Infini, rang 1 à 1000, nourri de runes (`5 + rang³/55 000` points par rang) : rang ~600 au niveau 200 en brisant tout son butin, ~7 fois plus de points pour le rang 1000 (réglage : `scripts/simulate-temporix-shield.py`) | `INFINITY_SHIELD_ITEM` | `game/player/infinity`, effet 2001 (rang, points, centièmes) |
| Palais des Lacs (hall, carte 10853, montagne des Koalaks) : 16 marchands, Gardien de l'Infini (bouclier et concasseur), alchimiste. Potion 50002 gratuite, par 10, chez l'alchimiste du palais, de l'ancien marché (carte 952), du zaap d'Astrub (carte 7411) et de la statue de départ d'Incarnam (carte 10300, case 293, depuis le 18/12) ; le bouclier se demande au Gardien, sans quête (un par personnage) ; au palais, il ramène au zaap d'Amakna. On sort à pied (carte 9015) mais on n'entre qu'avec la potion : les portes de maison ne sont pas gérées | effet d'objet 601 (carte, case) : `TeleportEffect` | `scripts/build_temporix.py` |
| Donjons sans clef ; textes du client | | `scripts/build_temporix.py` (`--check`) -> `sql/100-*`, `sql/110-*`, `client/as2/` |

Décisions de l'humain et règles non visibles dans les options :
- Non retenu : titres, montiliers, nouvelles classes, percepteurs, hôtel de vente, arènes, cartes blanches, gâteau, quête des 6
  Dofus, Île de l'Ascension, panoplies Gélatineux/Ankarton, récompenses de fin.
- Rayonnant : malus à sa valeur la moins mauvaise, jamais multiplié ; dégâts min/max d'une arme multipliés aussi,
  comme son bonus de coup critique (14/12 ; calculé en combat, donc valable pour les armes déjà obtenues).
  Possible aussi sur les équipements du butin normal du monstre.
- Prix serveur = prix affiché par le client, équipements à `max(prix du client, niveau² x 4, 100 kamas par point de bouclier rendu au concasseur)` (13/12 : un familier à
  4 kamas rendait 200 points) ; un prix d'achat n'est jamais ≤ au prix
  de revente. Jamais vendus : Dofus, clefs, objets de quête.
- Familiers maison (19/12, `build_temporix.py#PETS`, objets 50003-50005, chez la Marchande de familiers, triés par niveau puis numéro comme le reste : `62-shop-sort.as`) : +1 PA à 100 000 kamas,
  +1 PM +1 PO à 500 000, +1 PA +1 PM +1 PO à 1 000 000.
- Donjons sans clef : seules les **clefs** (type 84) ne sont plus consommées ; les réponses 197, 4614 et 4615 gardent leur coût.
- Zaaps : arrivée sur une case praticable proche, qui n'est ni un passage ni une poche isolée ; 114 = utiliser, 44 = sauvegarder.

Objets cliquables d'une carte (`GA500<case>;<compétence>`) : implémenter `InteractiveObjectHandler` et l'enregistrer dans
`GameModule` (`InteractWithObjectFactory`). L'emplacement de bouclier (15) est ouvert dans tous les jeux (`ShieldSlot`).

Tests réels sur serveur isolé (jamais celui de l'humain) : `scripts/test-server.sh start 14444` avec `DB_NAME=…_test`, puis
`test-zaap.py`, `test-crusher.py`, `test-infinity-shield.py`, `test-npc-store.py` (`REALM_PORT`, `GAME_PORT`, `DB_NAME`, `FLAVOR`).
