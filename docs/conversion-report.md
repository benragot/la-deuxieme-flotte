# Rapport de conversion StarLoco -> Araknemu

Généré par `scripts/convert_starloco.py` (déterministe).

| Table Araknemu | Source | Insérées | Filtrées | Corrections |
|---|---:|---:|---:|---|
| `PLAYER_XP` | 200 | 200 | 0 | - |
| `ITEM_TYPE` | 114 | 114 | 0 | - |
| `AREA` | 53 | 53 | 0 | - |
| `SUBAREA` | 377 | 377 | 0 | - |
| `SPELL` | 2036 | 2034 | 2 | SPELL_TARGET tronqué à 32 caractères: 2, effet de sort sans handler Araknemu (conservé): 31, effet de sort à paramètres invalides retiré: 6, invocation vers monstre absent (laissée telle quelle): 26, liste d'états multi-champs normalisée: 627, portée max < min corrigée: 46, sort de zone lancé sur soi : le lanceur n'est plus touché: 123, sort du client : SPELL_TARGET StarLoco retiré (effets différents): 15, sort du client : portée max < min corrigée: 15, sort inconnu du client 1.29.1 (données StarLoco gardées): 311, sort remplacé par les données de solomonk.fr: 22, sort remplacé par les données du client 1.29.1: 1723, zones d'effet réalignées: 62 |
| `ITEM_SET` | 177 | 177 | 0 | - |
| `ITEM_TEMPLATE` | 10349 | 9108 | 1241 | PA ou PM absent de Dofus Rétro retiré: 8, effet non supporté retiré: 260, parchemin de sort : sort appris (objectsactions type 6) dans l'effet 604: 27 |
| `maps` | 9360 | 9175 | 185 | clé retrouvée (cryptanalyse ou scripts Lua StarLoco): 321, date et mapData alignées sur la version client: 339, places invalides vidées: 3, sous-zone du donjon des Forgerons rétablie: 21 |
| `MAP_TRIGGER` | 23795 | 23322 | 473 | arrivée recalée sur la case praticable la plus proche: 81 |
| `MONSTER_TEMPLATE` | 1388 | 1341 | 47 | grade vide (-1) en fin de liste ignoré: 97, niveau de sort de monstre borné: 9, sort de monstre inexistant retiré: 51 |
| `MONSTER_REWARD` | 1388 | 1341 | 47 | - |
| `MONSTER_REWARD_ITEM` | 4576 | 4295 | 281 | taux < 1% relevé à 1: 928, taux > 100% borné à 100: 1 |
| `MONSTER_GROUP` | 5106 | 5096 | 10 | intervalle de niveau recalé sur les grades: 4, monstre absent retiré du groupe: 4, niveau sans grade correspondant retiré: 508, salle de donjon corrigée (DUNGEON_ROOMS): 4 |
| `MONSTER_GROUP_POSITION` | 5106 | 5096 | 10 | - |
| `NPC_QUESTION` | 5668 | 5667 | 1 | donjon : réponse d'un autre donjon remplacée par l'entrée de cette carte: 1, donjon : réponse sans action (DV/trousseau) remplacée par l'entrée de cette carte: 2 |
| `NPC_RESPONSE_ACTION` | 5326 | 4958 | 368 | donjon (15) converti en REM_OBJECT + TELEPORT + LEAVE: 39, donjon proposé hors de sa carte : téléport retiré (StarLoco refuse aussi): 1 |
| `NPC_TEMPLATE` | 763 | 763 | 0 | doublons retirés des boutiques: 2, question initiale par carte (carte,question|…): 17 |
| `NPC` | 805 | 802 | 3 | PNJ d'entrée de donjon placé hors de l'entrée : rendu muet: 54 |
| `PLAYER_RACE` | 12 | 12 | 0 | - |

## Motifs de filtrage

- `SPELL` — id <= 0 (coup de poing interne StarLoco) : 1
- `SPELL` — niveau invalide (zone d'effet invalide '63') : 1
- `ITEM_TEMPLATE` — absent du client 1.29.1 : 1239
- `ITEM_TEMPLATE` — type d'objet inconnu en 1.29 : 2
- `maps` — carte absente du client 1.29.1 : 151
- `maps` — carte chiffrée côté client, aucune clé valide : 28
- `maps` — clé StarLoco incompatible avec la version client, clé non retrouvée : 3
- `maps` — aucune cellule praticable : 2
- `maps` — mapData corrompue (taille/charset) : 1
- `MAP_TRIGGER` — carte/cellule source invalide : 310
- `MAP_TRIGGER` — action non supportée par Araknemu (seul le téléport sur case est géré) : 106
- `MAP_TRIGGER` — carte/cellule cible absente ou invalide : 40
- `MAP_TRIGGER` — arguments illisibles : 15
- `MAP_TRIGGER` — téléport erroné de StarLoco : 2
- `MONSTER_TEMPLATE` — aucun grade : 39
- `MONSTER_TEMPLATE` — grade illisible (ValueError: niveau/vie <= 0) : 8
- `MONSTER_REWARD` — aucun grade : 39
- `MONSTER_REWARD` — monstre écarté : 8
- `MONSTER_REWARD_ITEM` — drop conditionnel (action StarLoco spécifique) : 212
- `MONSTER_REWARD_ITEM` — objet absent : 44
- `MONSTER_REWARD_ITEM` — drop global StarLoco (monstre 0) non géré par Araknemu : 13
- `MONSTER_REWARD_ITEM` — monstre absent : 12
- `MONSTER_GROUP` — carte sans cases de placement praticables (spawn/combat impossible) : 5
- `MONSTER_GROUP` — groupe fixe : carte/cellule invalide ou carte sans placements : 3
- `MONSTER_GROUP` — aucun monstre valide : 1
- `MONSTER_GROUP` — groupe fixe : monstre absent/illisible : 1
- `MONSTER_GROUP_POSITION` — groupe écarté : 6
- `MONSTER_GROUP_POSITION` — groupe fixe écarté : 4
- `NPC_QUESTION` — id <= 0 : 1
- `NPC_RESPONSE_ACTION` — type d'action StarLoco non supporté : 344
- `NPC_RESPONSE_ACTION` — TELEPORT illisible : 24
- `NPC` — template absent : 2
- `NPC` — carte/cellule invalide : 1

## Assertions d'intégrité

- [x] 12 races présentes
- [x] carte départ Incarnam 10300 cellule 320 présente et praticable
- [x] carte statue d'Astrub race 1 7398 cellule 299 présente et praticable
- [x] carte statue d'Astrub race 2 7545 cellule 311 présente et praticable
- [x] carte statue d'Astrub race 3 7442 cellule 255 présente et praticable
- [x] carte statue d'Astrub race 4 7392 cellule 282 présente et praticable
- [x] carte statue d'Astrub race 5 7332 cellule 337 présente et praticable
- [x] carte statue d'Astrub race 6 7446 cellule 299 présente et praticable
- [x] carte statue d'Astrub race 7 7361 cellule 192 présente et praticable
- [x] carte statue d'Astrub race 8 7427 cellule 267 présente et praticable
- [x] carte statue d'Astrub race 9 7378 cellule 338 présente et praticable
- [x] carte statue d'Astrub race 10 7395 cellule 357 présente et praticable
- [x] carte statue d'Astrub race 11 7336 cellule 198 présente et praticable
- [x] carte statue d'Astrub race 12 8035 cellule 384 présente et praticable
- [x] race 1 Feca : 20 sorts de classe, sorts de départ niveau 1 présents — 1|2|3|4|17|6|9|18|20|14|19|5|16|8|12|11|10|7|15|13
- [x] race 2 Osamodas : 20 sorts de classe, sorts de départ niveau 1 présents — 23|21|34|24|22|35|28|37|30|27|26|33|25|38|36|32|29|39|40|31
- [x] race 3 Enutrof : 20 sorts de classe, sorts de départ niveau 1 présents — 46|42|43|45|41|47|48|49|53|51|52|44|50|54|55|56|58|59|57|60
- [x] race 4 Sram : 20 sorts de classe, sorts de départ niveau 1 présents — 65|64|61|66|68|63|74|72|79|78|71|62|69|77|73|67|70|75|76|80
- [x] race 5 Xelor : 20 sorts de classe, sorts de départ niveau 1 présents — 81|82|83|84|85|92|88|93|100|96|98|86|89|90|87|94|99|95|91|97
- [x] race 6 Ecaflip : 20 sorts de classe, sorts de départ niveau 1 présents — 101|103|102|113|109|111|104|119|105|107|116|106|117|108|115|118|110|112|114|120
- [x] race 7 Eniripsa : 20 sorts de classe, sorts de départ niveau 1 présents — 121|122|123|124|125|126|127|128|130|131|132|133|134|135|129|136|137|138|139|140
- [x] race 8 Iop : 20 sorts de classe, sorts de départ niveau 1 présents — 142|143|141|144|145|146|147|148|154|150|151|155|152|153|149|156|157|158|160|159
- [x] race 9 Cra : 20 sorts de classe, sorts de départ niveau 1 présents — 162|161|163|164|165|172|167|168|169|170|171|166|173|174|176|175|178|177|179|180
- [x] race 10 Sadida : 20 sorts de classe, sorts de départ niveau 1 présents — 181|183|182|200|195|193|192|197|189|198|199|191|186|196|190|194|185|184|188|187
- [x] race 11 Sacrieur : 20 sorts de classe, sorts de départ niveau 1 présents — 432|433|431|434|435|436|437|438|439|443|440|442|441|444|445|446|447|448|449|450
- [x] race 12 Pandawa : 20 sorts de classe, sorts de départ niveau 1 présents — 688|686|687|689|690|691|692|693|694|695|696|697|698|699|700|701|702|703|704|705
- [x] sorts de classe tous repris du client 1.29.1 ou de solomonk.fr — []
- [x] Flèche Enflammée (165) niveau 1 : 4 PA, portée 1-3 (solomonk.fr) — 4|1|3
- [x] sorts de solomonk.fr tous appliqués — []
- [x] 0 portée de sort max < min — 0
- [x] 0 sort avec nb zones != nb effets — 0
- [x] 0 effet d'objet/panoplie inconnu d'Effect.java — 0
- [x] objets : tous connus du client 1.29.1 — 0
- [x] drops et boutiques PNJ : objets tous présents — 0
- [x] triggers : cartes source et cible toutes présentes — 0
- [x] triggers : toutes les arrivées sont sur une case praticable — 0
- [x] drops : taux entiers dans [1, 100]
- [x] groupes de monstres : chaque monstre a un grade dans l'intervalle — 0
- [x] groupes de monstres : toutes leurs cartes ont des placements de combat praticables — 0
- [x] sorts de monstres tous présents dans SPELL — 0
- [x] sorts d'invocation des joueurs (classes, parchemins) : monstre et grade présents — 0
- [x] parchemins de sort : sort appris présent dans SPELL (effet 604) — 0
- [x] PNJ : objets retirés (REM_OBJECT, clefs de donjon) tous présents — 0
- [x] PNJ : entrées de donjon proposées seulement depuis leur carte — 0
- [x] PNJ : questions initiales toutes présentes — 0
- [x] carte 1184 écartée ou valide — présente (valide)
- [x] carte 7787 écartée ou valide — écartée

## Notes / écarts connus

- Objets recoupés avec le client 1.29.1 (`items_fr_*.swf`) : un modèle inconnu du client le déconnecte à l'entrée en jeu d'un personnage qui le possède ; ces modèles sont écartés, ainsi que leurs drops et ventes PNJ.
- Cartes recoupées avec le client 1.29.1 (`client/data/maps`, 9209 cartes) : seules les cartes présentes dans le client et déchiffrables (clé StarLoco, sinon clé retrouvée par cryptanalyse dans `data/map-keys-recovered.csv`, 321 clés) sont gardées, avec la date et la mapData du client.
- Sources : `game.sql` (StarLoco-Game, export du 08/05/2023, inclut les mises à jour db-init 05→09) et `db-init/02-login.sql` (noms des zones/sous-zones).
- `PLAYER_XP`, `ITEM_TYPE` et la base de `PLAYER_RACE` (caractéristiques, boosts, corps-à-corps, maîtrises) proviennent des données 1.29 officielles embarquées dans Araknemu (`GameDataSet.java`), StarLoco ne les stockant pas en base. Les sorts de classe viennent de `Constant.java` StarLoco (départ + montée de niveau ≤ 100).
- Toutes les races démarrent sur la statue d'Incarnam (10300:320), point d'apparition validé par Araknemu avec le client 1.29.1 ; statues d'Astrub par classe (`ASTRUB_STATUES` StarLoco).
- Drops : StarLoco a un taux décimal par grade ; Araknemu un taux entier unique. On prend le max des grades, arrondi et borné à [1, 100] — les drops très rares (< 1 %) sont donc relevés à 1 %.
- Drops globaux StarLoco (monstre 0, ex. parchemins) ignorés : non supportés par Araknemu.
- Groupes de monstres aléatoires : un groupe par carte (cellule -1 = aléatoire), taille max = `maxSize`, nombre de groupes = `numgroup`, respawn 60 s. Groupes fixes (`mobgroups_fix`) : composition exacte (MAX_SIZE 0).
- IA StarLoco → Araknemu : 0→FIXED, 1→AGGRESSIVE, 2→AGGRESSIVE, 3→TACTICAL, autres→AGGRESSIVE.
- Réponses PNJ : type 1 → NEXT/LEAVE (DV), 0 → TELEPORT, -1 → BANK ; les autres actions StarLoco sont ignorées (la réponse est alors masquée par Araknemu si elle n'a plus d'action).
- Triggers : seules les téléportations sur case (ActionID 0 / EventID 1) sont reprises ; 81 téléportations arrivaient sur une cellule non praticable de la carte cible : arrivée recalée sur la cellule praticable la plus proche (distance isométrique).
- Effets de sorts sans handler de combat Araknemu conservés : Araknemu les ignore au lancement (log), les retirer décalerait les cibles `SPELL_TARGET` indexées par position.
