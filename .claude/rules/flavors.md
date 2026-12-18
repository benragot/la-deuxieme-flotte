---
paths:
  - "flavors/**"
  - "scripts/build_flavor*"
  - "scripts/flavor_maps.py"
  - "scripts/build_temporix*"
  - "scripts/gfx_bounds.py"
  - "scripts/render_*.py"
  - "scripts/test-islands.py"
  - "scripts/test-suns.py"
  - "scripts/migrate-db.sh"
  - "server/scripts/ai/**"
---

# Contenu des jeux : La Deuxième Flotte et Dofus TemporiX

Formats, options du JSON, numérotation des îles, règles de TemporiX : **`docs/flavors.md`** (à lire avant de modifier du
contenu). Ici : seulement les pièges déjà payés.

## Cycle de modification
- `flavors/flotte/content/*.json` (+ dossier de design `.md`) -> `python3 -I scripts/build_flavor.py [--only <île>] [--check]`
  (~25 s) -> `FLAVOR=flotte make reload-data`, serveur du jeu arrêté. Les `100-*.sql` et `7*-*.as` générés ne se modifient pas à la main.
- `PLAYER_RACE` est la seule table `PLAYER*` que `reset-db.sh` accepte dans un calque SQL.
- Aperçus sans client : `render_map.py`, `render_gfx.py` (Pillow, **sans** `-I`).
- Tests sur serveur et base de test : `test-islands.py` (parcours complet), `test-suns.py` (~5 min par île), `test-dialog.py`
  (quêtes), `bot.py run --max-group-ratio 3` (IA et combats ; zones par jeu : `dofusbot/bot.py#ZONES_BY_FLAVOR`).
- Le client ne connaît ni les monstres, ni les sorts, ni les objets d'un jeu : sans `MOD_FLAVOR_TEXTS` (calque
  `flavors/<jeu>/client/as2`, passé à `patch-client-mods.py --as2-extra`), noms « undefined ».

## Monstres et IA
- IA Groovy `server/scripts/ai/*.groovy` (`fight.ai.scripts.path`) : chargée au premier combat qui l'utilise. Modifier un
  `.groovy` exige `make restart`, et ses erreurs n'apparaissent **qu'au combat** → `FlotteAiScriptsTest` puis le bot.
- Un monstre qui fuit doit cesser de fuir quand il est seul (`FerHealer` : combat sans fin le 3/12).
- Un monstre qui invoque a besoin de `h:1` (`MAX_SUMMONED_CREATURES`, champ `max_summons`), sinon aucune invocation.
- `PLAYER_STATS` est en base 32 (`b:2to` = 3000 de vitalité) : une valeur décimale donne des stats absurdes.

## Quêtes et dialogues
- Quêtes suivies par `QuestService` (`QUEST_TEMPLATE`, `PLAYER_QUEST`), affichées dans « Tes quêtes » ; **jamais** par des
  objets d'inventaire (refusé par l'humain le 2/12).
- Quêtes de StarLoco (`mods/sql/050-starloco-quests.sql`, commun) : portées à la main depuis ses scripts **Lua**
  (`reference/starloco-game/scripts/data/quests|npcs/`) ; ses tables SQL `quest*` et actions 40-42 ne marchent pas, même dans
  StarLoco. Une question a **une** condition et des actions globales : PNJ qui disent la même réplique = réplique distincte
  (848 dit 3684). Ordre d'essai des questions d'ouverture : conditions d'abord, question sans condition (cible de `NEXT`) en dernier.
  Test : `scripts/test-quests.py` (serveur de test).
- Le passeur parle d'abord de sa quête non finie ; la traversée vient après (d'où la réponse « Parlons de la traversée. »).
- Un numéro d'objet repris par un vrai objet ne doit plus être migré en quête : `migrate-db.sh` effaçait les parchemins
  50043/50044 de la flotte à chaque démarrage.

## Cartes en miroir et décor (`build_flavor.py`, `flavor_maps.py`)
- Le client lit les cases dans **ses** fichiers de carte, pas sur le serveur : `flavor_maps.py` écrit `<id>_<date>.swf` en
  clair dans le client du jeu (jamais dans `client/`). Clé vide → `GDM|id|date|` → pas de « X ».
- Les cases du JSON sont celles des cartes **finales** (après miroir). Format d'une case : `flavor_maps.py#decode_cell`.
- Fond `backgroundNum` retourné à l'affichage par `70-flavor-texts.as` (`MapHandler#build`, axe = (largeur - 1) x 53 / 2).
- Sol **en pente** (slope ≠ 1) : le client affiche l'image n° slope sans rotation puis la retourne si gflip → en miroir,
  changer slope mais **pas** gflip (sinon double retournement : trous bleus dans l'herbe, vu en jeu).
- Décor remplacé : `check_decor` (le remplaçant tient dans la boîte de l'original + sa case + 12 px, tailles par
  `gfx_bounds.py`) ; toute case qui reçoit un remplaçant devient non praticable (sinon le personnage s'y confond avec
  l'objet) ; `unblock_paths` retire l'objet là où le blocage couperait un passage, une arrivée, le départ, un PNJ ou un
  placement de combat ; `check_layout` le vérifie.
- PNJ visibles : `check_npcs_visible` refuse un PNJ caché à plus de 25 % par un décor et liste les cases dégagées proches.
- Beaucoup de bords n'ont pas de déclencheur dans StarLoco : `island_links` complète les liens entre cartes voisines.

## Soleils (passages visibles)
- Images 1030/4088 (jaune), 1029 (rouge), 745 (terrier à soleil) = `flavor_maps.py#SUNS`.
- `tidy_suns` retire ou déplace les soleils morts ; `dead_suns` (dans `check_layout`) fait échouer la génération si un soleil n'a
  pas de passage, ramène sur la même carte ou est inatteignable (une case de passage ne se traverse pas). Salles de
  donjon : aucun soleil. `sun_links` sur toutes les îles : un soleil vers chaque voisine.
- Un passage mène à une voisine **directe** et son soleil est du bon côté (`far_links`, `facing` ; exception `keep_links`).

## Icônes, carte du monde
- Icône d'objet = `clips/items/<type>/<gfx>.swf` (`Item#iconFile`) : emprunter l'icône d'un objet d'un **autre type** ne
  s'affiche pas. `build_flavor.py` génère `flavors/<jeu>/client/item-icons.txt` (copies faites par `patch-client.sh` vers
  `clips/items/<type>/<id>.swf`) et donne `g = id` à ces objets seulement.
- Carte du monde : super-zone 10 (`getMapAreaInfos` détourné, `AREA.SUPERAREA_ID`), image `clips/maps/10.swf` dessinée par
  `build_flavor_worldmap.py` (Pillow, **sans** `-I`) dans `flavors/<jeu>/client/files/`, copié tel quel dans le client du jeu.

## Fruits, équipements, marchands
- Fruits d'Écho : `FruitItem`, `FruitService#eat`, table `PLAYER_FRUIT`, bonus dans `PlayerCharacteristics#feats` ; effet 700 sur le
  modèle = élément (`EffectsHandler#attackEffectId`, dégâts 91-100 des **sorts**, pas des armes) ; `FruitBuffEntry` en case 20.
- Les objets déjà possédés ne suivent pas le modèle : un bonus ajouté à un équipement (+1 PA des amulettes des îles 2-8, +1 PM
  des bottes des îles 3-8) doit aussi être donné aux exemplaires existants par `migrate-db.sh`.
- Marchands (`"store": "spell_scrolls"`, `build_flavor.py#STORES`) : le prix affiché vient des données du client, donc `ft.IP` (mod
  de textes) doit répéter le prix serveur. Même règle pour TemporiX (`build_temporix.py`).

## Dofus TemporiX
- Tableau règle -> option -> code et décisions : `docs/flavors.md`, section « Dofus TemporiX ». Générateurs : `build_temporix.py`
  (marchands, textes) et `build_temporix_drops.py` (réserve de drop), tous deux avec `--check`.
- Écran de fin de combat : le paquet ne porte que `modèle~quantité`, donc jamais de nom doré là → message de chat (`AddItems`).
- Plafond de résistance : `PlayerFighterCharacteristics#get` est le **seul** point de vérité.
- Dofus : seulement sur les boss de donjon, dans leur salle (champ `boss` de `data/dungeons.json` -> `build_dungeons.py` ->
  table `DUNGEON_BOSS`). Équipements : `EQUIPMENT_DROP` % par objet possible et par monstre, x prospection/100.
- Un nom de style absent de `DofusStylePackage` (client) = texte invisible : `61-radiant.as` déclare tous ceux qu'il demande.
