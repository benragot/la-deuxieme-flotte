---
paths:
  - "scripts/convert_starloco.py"
  - "scripts/recover_map_keys.py"
  - "scripts/reset-db.sh"
  - "scripts/build_dungeons.py"
  - "scripts/test-dungeon.py"
  - "scripts/test-spell.py"
  - "scripts/solomonk_spells.py"
  - "data/**"
  - "mods/sql/**"
  - "docs/conversion-report.md"
---

# Conversion StarLoco (1.39.8) → Araknemu (1.29.1)

## Principes du convertisseur
- **Pur et déterministe** : mêmes entrées → même `build/seed-araknemu.sql` octet pour octet (tri explicite,
  pas de `set` itéré sans `sorted`, pas d'horodatage dans le SQL). Vérifier avec `shasum` sur deux runs.
- Chaque règle de nettoyage **compte** ce qu'elle écarte/corrige (`stats.drop(...)`, `stats.fix(...)`) et
  apparaît dans le rapport. Toute nouvelle règle ajoute une **assertion** d'intégrité (45 à ce jour) ;
  la conversion échoue si une assertion échoue.
- Les listes d'IDs valides viennent **du code Araknemu**, jamais d'une liste recopiée :
  `data/constant/Effect.java` (effets d'items), `game/fight/module/*.java` (`.register(N,` effets de combat),
  `GameDataSet.java` (PLAYER_XP, ITEM_TYPE, PLAYER_RACE de base).
- Écarter > réparer à l'aveugle, mais réparer quand c'est sûr (ex. `min > max` → échange ; arrivée de
  téléport sur case bloquée → case praticable la plus proche).

## Formats Araknemu (vérifiés, à ne pas redécouvrir)
- Effets d'items : hex `id#min#max#special#texte`, séparés par `,`. `Effect.byId` lève
  `NoSuchElementException` sur un ID inconnu (ex. `945`/`0x3b1`) → tout le preload casse.
- Niveaux de sorts : **20 champs** `|` ; effets `;`, paramètres `,` ; nombre de zones == effets + effets
  critiques ; types de zone `PCDLXTO` (`R` inutilisable) ; portée `min <= max` ; `SPELL_TARGET` VARCHAR(32)
  indexé **par position d'effet** → ne jamais supprimer un effet sans handler (décalerait les cibles).
  StarLoco a des listes d'états multi-champs (`[..]`, virgules) à fusionner pour retomber à 20 champs.
- Caractéristiques de monstre : `grade@id:val;` en base 32, `id = ordinal + 8`
  (PA 8, PM 9, Force 10, Sagesse 12, Chance 13, Agi 14, Intel 15, résist. % neutre 31 / terre 35 / eau 39 /
  air 43 / feu 47, esquive PA/PM 28/29).
- `maps.monsters` StarLoco : `id,NIVEAU` (pas un grade) ; garder si le niveau correspond à un grade.
  Groupes : `id,minLvl,maxLvl xN` ; `MAX_SIZE <= 0` = composition fixe ; cellule `-1` = spawn aléatoire.
  Un groupe n'est valide que sur une carte dont les places de combat sont praticables **pour les deux équipes**
  (sinon « No spawn position available on map … » au boot).
- IA : noms de classes `AiFactory` en majuscules (AGGRESSIVE, RUNAWAY, SUPPORT, FIXED, …). Types StarLoco : 2 = fonce sur l'ennemi,
  3 = attaque, soigne puis recule (TACTICAL) ; RUNAWAY ne soigne jamais.
- `statsInfos` StarLoco = dommages;% dommages;soins;invocations max → caractéristiques 18, 21, 22, **17** (sans la 17, un monstre n'invoque rien).
- Drops : `MONSTER_REWARD_ITEM.RATE` entier (pourcentage) borné `[1, 100]` ; monstre 0 (drops globaux)
  et drops conditionnels ignorés.
- PNJ : items de boutique dédoublonnés (sinon clé dupliquée → FATAL au preload) ; seule la question initiale
  est assignée, lue par carte si StarLoco donne `carte,question|…`. Conditions évaluées seulement si `npc.dialog.conditions`.
- **Effets d'objets** : le client ne les contient pas et StarLoco a ajouté des PA/PM (6 pièces Minotot, Sulik, Cape du Petit Chapon
  Rouge). Vérité = fiche solomonk.fr (`/fr/equipement/<id>/x`) ; comparer deux jeux entre eux ne prouve rien (même source).
  Correction : `FAKE_ITEM_EFFECTS` + même liste dans `migrate-db.sh` (exemplaires possédés). PA/PM comparés le 14/12 sur 165 objets.
- Drops et PNJ : 1.39 connaît des objets **absents du client** (ex. 11539-11761, panoplies Qu'Tan/Ilyzaelle). Un personnage qui en
  possède un est **déconnecté par le client** à l'entrée en jeu (« Connexion interrompue avec le serveur », aucune erreur
  serveur). `create-character.py` les écarte ; le convertisseur ne les filtre pas (drops/PNJ possibles).
- Déclencheurs de cartes : seule l'action 0 (téléport `map,cellule`) est convertie.
- Le parseur des dumps gère les deux styles de guillemets (`'` et `"`) et les échappements MySQL.

## Sorts (le client fait foi)
- Niveaux et noms de sorts viennent de `client/data/lang/swf/spells_fr_<version max>.swf` (mêmes 20 champs
  qu'Araknemu ; effet client `[id, min, max, spécial, durée, proba, dés]`), sorts de classe de `classes_fr`.
  StarLoco (1.39) ne sert que pour le sprite, `SPELL_TARGET` (si mêmes effets) et les sorts absents du client.
- Fichiers de langue : `swf_lang_globals()` évalue les DoAction (Push/InitArray/InitObject/SetMember) ; à
  réutiliser pour toute autre donnée du client (monstres, objets, PNJ…) plutôt que ffdec.
- Pourquoi : 82 des 240 sorts de classe différaient en 1.39 (ex. Flèche Enflammée 4 PA portée 1-3 au lieu de 6 PA 1-5 → « vous
  visez à 5 alors que la portée est de 1 à 3 »). Sorts de classe et ordre : `classes_fr_*.swf` (`G[classe].s`). 311 sorts
  StarLoco inconnus du client sont gardés tels quels. Test : `test-spell.py --spell 165 --level 1 --far`.
- **Crâ = solomonk.fr** (choix validé en jeu) : `scripts/solomonk_spells.py` -> `data/solomonk/cra-spells.json`, appliqué **avant** les
  données du client (assertion : Flèche Enflammée niv. 1 = 4 PA, portée 1-3). Côté client : `MOD_SITE_SPELLS` ; icônes inchangées
  (164 et 176 renommés). Mise à jour : scraper -> `gen-site-spells-as.py` -> `make patch-client` -> `make reload-data`.
- **Invocations** (effets 181/185/405) : StarLoco lit le 2e paramètre comme un **niveau** (`getGradeByLevel`), Araknemu comme un **numéro de
  grade** 1-indexé (`GradeSet#get`) : le convertisseur traduit (valeur 1..n gardée). Les sorts du client sont déjà en
  numéro de grade. Grades absents remplis par `-1` : ne pas écarter tout le monstre (sinon `EntityNotFoundException: Monster 246 is
  not found` dans `server/logs/errors.log`, et rien côté client). Restent ~160 invocations mortes : sorts WIP et 3 sorts de
  monstres corrompus (Tournesol Affamé, Robot Masse d'arme, Coffre Piégé).
- Parchemins de sort : StarLoco apprend le sort par `objectsactions` ; le convertisseur le met dans l'effet 604.

- **Cibles d'effets** : le client ne les donne pas. Sort de zone d'un monstre lancé sur soi (portée 0) sans cible StarLoco = lanceur
  exclu (`SELF_HARM_EFFECTS`) ; cas déduits à la main dans `SPELL_TARGET_FIXES` (Mominotor, glyphe du Kaskargo).
- Monstres « Irascibles » 989-992 = bouche-trous à 200 PV, sans stats : salles du Chêne Mou refaites dans `DUNGEON_ROOMS`.

## Cartes (le client fait foi)
- Une carte n'est gardée que si `client/data/maps/{id}_{date}X.swf` existe ; date et `mapData` viennent du
  client, déchiffrées par la clé StarLoco puis par `data/map-keys-recovered.csv`. Sinon : écartée (elle
  s'afficherait en noir). Lancer la conversion **après** installation du client.
- `maps.INDOOR` (maison, souterrain) = `bOutdoor` faux dans la carte swf du client (`swf_indoor`) ; la carte du dessus a souvent la même
  position : voyage et téléportation par la carte du monde préfèrent l'extérieur (`GeolocationService`).
- `scripted_cells` contient des téléports sans retour entre cartes éloignées. Prouvés faux et retirés : 7443 cases 184 et 233 (Astrub ->
  [1,-8]). Laissés faute de preuve : 4409:36 (Bonta -> Otomaï), 7446:271, 9001:234, 10292:430… Le voyage automatique les ignore
  (`TravelService#isPassage`), un joueur qui marche dessus est téléporté.
- Crypto 1.29 : clé = urlunquote(hex) ; offset = 2 × (Σ ord(c) % 16 mod 16) ;
  `plain[i] = cipher[i] XOR key[(i/2 + offset) % L]` puis urlunquote ; contrôle par checksum.
- Cellules : nb = w·h + (w−1)(h−1) ; `active = (d0 & 32) >> 5`, `movement = (d2 & 56) >> 3` ;
  praticable = `movement > 1` (ArakneUtils `CellMovement#walkable`), mais **`convert_starloco.py#decode_cells` utilise `> 0`** : recalage
  des arrivées de téléport possiblement faux sur les cases d'objets interactifs ;
  coordonnées : `line = c // (2w−1)`, `col = c − line·(2w−1)`, `y = line − col % w`, `x = (c − (w−1)·y) // w`.
- Ne pas modifier `data/map-keys-recovered.csv` à la main : le régénérer avec `scripts/recover_map_keys.py`
  (sans `-I`, ~15 min, arrière-plan). Le seuil `MIN_MARGIN = 20` et la vérification par vrai déchiffrement
  évitent les fausses clés ; ne pas les relâcher sans benchmark (`--benchmark N`). ~1-7 % des clés acceptées peuvent donner
  quelques cellules fausses. `--only <cartes>` garde les autres lignes du CSV.
- Clé abîmée dans le dump (carte brouillée, ex. 1789) : les clés de `data/map-keys-*.csv` passent d'abord.

## Donjons (`data/dungeons.json` fait foi)
- StarLoco change de salle par des règles de fin de combat (`endfight_action`, `dungeons/*.lua`) que le convertisseur ne reprend pas.
  Chaîne : `data/dungeons.json` -> `scripts/build_dungeons.py` -> `mods/sql/020-dungeons.sql` (tous les jeux) + version sans clef de
  TemporiX. Salle suivante = `MONSTER_GROUP.WIN_FIGHT_TELEPORT_*`. Choix assumés et salles manquantes : champ `note` du JSON.
- Après un changement : `python3 -I scripts/test-dungeon.py --dead-ends` (culs-de-sac, sans serveur), puis les bots sur une base de
  test (`--prepare [--no-keys]`, puis `--only bouftous`).
- Entrée (« Donner la clef et rentrer ») : action StarLoco 15 (`map,cellule,clef,carte exigée`) → `REM_OBJECT clef,1,1` + `TELEPORT` +
  `LEAVE`. Araknemu ne vérifie pas la « carte exigée » ; le convertisseur s'en sert pour réparer les réponses d'un autre donjon
  (ex. Ernesto Rouste, carte 11927, réponse 4580 des Blops au lieu de 766) et rend muettes les copies de PNJ hors de l'entrée.
  Assertion : chaque entrée n'est proposée que depuis sa carte. Non converti : Forgerons (carte 2085 absente du client),
  labyrinthes (actions 16/981), Gelaxième Dimension (aucune entrée dans les données).
- **Boss imbattables sans triche (constaté, non corrigé)** : Kimbo 1045, Kralamour 423 (mécanique codée en Java chez StarLoco : états
  pair/impair, `checkKrakenState`) et Gourlo 1051 (n'invoque pas ses tonneaux 1080) ont 200 à 900 % de résistance partout ; le
  bot de test les tue par l'effet 141.

## mods/sql
- Scripts **idempotents** (`INSERT … ON DUPLICATE KEY UPDATE`, `DELETE … WHERE` ciblé), rejoués après le seed
  par `reset-db.sh`, qui refuse tout script mentionnant `ACCOUNT` ou `PLAYER*` (sauf `PLAYER_RACE`, données des classes).
- Préfixer par un numéro d'ordre : `mods/sql/010-nom.sql`.
