# Confort commun à tous les jeux

Règle : `.claude/rules/confort-partage.md`. Contrôle : `make check-confort`. Ce tableau recense **tout** le confort ;
une ligne par feature, à compléter à chaque ajout. « Commun » = actif dans `dofus`, `flotte`, `temporix` et les suivants.

## Serveur : `mods/server/mods.env`
| Feature | Option |
|---|---|
| Vie au max après un combat, même perdu | `RESTORE_LIFE`, `RESTORE_LIFE_DEAD` |
| Pas d'échec critique | `CRITICAL_FAILURE=false` |
| Tour suivant quand le client a fini d'afficher le précédent | `TURN_READY_TIMEOUT` |
| Bouton « - » du grimoire, points rendus | `SPELL_DOWNGRADE` |
| Voyage automatique à pied : double-clic sur la carte du monde (client : `MOD_TRAVEL`) | `TRAVEL` |
| Parchemin d'une autre classe refusé au lieu d'être gâché | `ITEM_USE_CONDITIONS` |
| Ressources revendues au prix plein | `RESOURCE_SELL_RATE` |
| Armes de zone à 100 % des dégâts sur chaque case (équilibrage, voulu partout par l'humain) | `WEAPON_AREA_ATTENUATION=false` |
| 2 défis par combat, 3 en donjon, bonus d'XP et de butin (équilibrage, voulu partout par l'humain) | `CHALLENGES` |
| Conditions des questions PNJ évaluées (quêtes, questions par classe) | `DIALOG_CONDITIONS` |
| Concasseur : équipements brisés en runes, voulu partout par l'humain (13/12). `dofus`, `temporix` : maison de la carte 709, porte ajoutée par `mods/sql/030-crusher.sql` ; `temporix` : aussi par le Gardien de l'Infini, au Palais des Lacs ; `flotte` : réponse du marchand de chaque île (action PNJ `CRUSHER`) | `CRUSHER` |
| Portes à dalles ouvertes en permanence, faisables seul (Kralamour, Souterrains, Incarnam, Larves… : 30 cartes, section plus bas) | `OPEN_DOORS` |

Sans option (code commun) : aura des niveaux 100 et 200 (visible de face, à l'arrêt, hors combat ; `PlayerSprite`), banque, familiers équipables, placement de combat, connexion, élément des dégâts dans `GA;100`.

## Portes à dalles (18/12)
En 1.29, des joueurs debout sur des dalles (jusqu'à une vingtaine pour le Kralamour), un levier ou des objets portés
ouvrent une porte quelques secondes. Araknemu ne connaît pas ce mécanisme : ces portes restaient **fermées pour toujours**.
Elles sont désormais ouvertes en permanence, dans tous les jeux (`exploration.openDoors`, valeur `OPEN_DOORS`) : le serveur
rend les cases praticables (`OpenDoors`, carte d'exploration seulement, pas en combat) et envoie au chargement de la carte
`GDC` (cases praticables pour le client) puis `GDF|case;3` (porte dessinée ouverte : image 3 des clips 6550 à 6580).
La liste vient de la table `interactive_doors` de StarLoco (`doorsEnable` + `cellsEnable`, 39 lignes, 30 cartes) ;
les dalles, leviers et objets exigés (`requiredCells`, `button`) sont ignorés. Cartes : Repaire du Kralamour (10700 -> 10693),
Souterrain Mystérieux (2017, 2018, 2027 à 2029, 2032 à 2034, 7288, 8269, 8529, et leurs entrées 736, 925, 1213, 1663, 8538),
Donjon d'Incarnam 10352, Larves 6692 et 6904, Fungus 11935, Kitsounes 8308, Firefoux 8279, Bulbes 8294, Cimetière 1186,
Craqueleurs 917, Sufokia 1884, Milice 6164, Brâkmar 6171, Alkatraz 666. Test : `scripts/test-doors.py` (un seul joueur
franchit chaque porte ; `--closed` : contrôle porte fermée). Désactiver dans un jeu : `OPEN_DOORS=" "` + `[écart]`.

## Défis de combat (13/12)
2 défis par combat, 3 en donjon (salle = groupe avec téléportation de victoire, `WIN_FIGHT_TELEPORT_MAP_ID`), tirés au hasard parmi
les défis **réalisables** avec les combattants présents (`PvmChallenge`) ; moins seulement si les combattants n'en permettent pas assez :
- ordre croissant ou décroissant : niveaux de monstres différents ; cible désignée : au moins 2 monstres ;
- garçons ou filles qui achèvent : les deux sexes dans l'équipe ; petits d'abord, mules : niveaux différents ;
- un monstre par joueur : au moins autant de monstres que de joueurs ; défis d'équipe : jamais en solo ;
- Barbare : chaque joueur a une vraie arme ; Élémentaire : un élément que tous possèdent et auquel aucun monstre n'est immunisé ;
- Pétulant : les coûts des sorts permettent de tomber à 0 PA ; Jardinier, Fossoyeur, Casino, Araknophile : un joueur a le sort ;
- boss exclus défi par défi (liste de StarLoco) ; deux défis d'une même catégorie (placement, action, cible, vie) jamais ensemble.

Pendant le combat, un défi de fin de tour n'est pas raté si le joueur ne pouvait pas le respecter (encerclé, ennemi
hors de portée pour Hardi, plus de PM, combinaison de PA impossible). Le tour où meurt le dernier monstre compte comme
les autres : PA restants = Pétulant raté, PM restants = Nomade raté (il faut les dépenser avant le coup final). Zombie
rate dès le 2e PM. Poser un poison est une attaque (Focus, Élitiste, Élémentaire, Imprévisible, Duel) ; un piège ou un
glyphe qui retire PA, PM ou portée compte. Cible de Sursis morte trop tôt = raté, même tuée par un autre monstre.
Non repris, car leur faisabilité ne peut pas être garantie : Économe, Mains propres, Blitzkrieg, Deux pour le prix d'un,
Contamination ; et Le cheat des devs (blague). Bonus réussis : additionnés, puis multiplient l'XP et les chances de butin.

## Client : `mods/client/mods.env`
Correctifs `FIX_*`, 60 FPS (déplacements et monstres compris), images en Full HD (`MOD_FULL_HD`), écran large, mode tactique, raccourcis (Espace, X, Entrée), animations plafonnées, fin de
tour sûre, actions de combat en file d'attente (`MOD_FIGHT_QUEUE`), sort sur soi (`MOD_SELF_CAST`), visée à la case et non au dessin du monstre (`MOD_CELL_AIM`), personnages visibles
derrière les décors (`MOD_SEE_BEHIND`), noms et dégâts gardés dans l'écran (`MOD_SCREEN_EDGES`), chat groupé, carte qui ne reste plus « en chargement », effets de combat sans doublons (`MOD_FIGHT_CLEAR_EFFECTS`), Entrée vend (`MOD_SHOP_KEYS`), boutiques triées par
niveau (`MOD_SHOP_SORT`), concasseur à 1000 objets avec « Tout ajouter » (`MOD_CRUSHER`), bouclier avec toutes les armes (`MOD_SHIELD_ANY_WEAPON`, voulu partout par l'humain), plages de jets de tous les équipements (`MOD_ITEM_RANGES`), prix de revente exact
(`MOD_RESOURCE_SELL_PRICE`), textes des parchemins (`MOD_SPELL_SCROLLS`), icônes de sorts teintées selon l'élément (`MOD_SPELL_TINT`). Détails : `docs/client-mods.md`.

## Données
| Feature | Commun | Emplacement par jeu |
|---|---|---|
| 28 parchemins de sort à 10 000 kamas | `mods/sql/010-spell-scrolls.sql` | `dofus` : « Vendeur de parchemins », Astrub (4,-19), carte 7411 case 182 ; `flotte` : un marchand par île ; `temporix` : marchand de parchemins du Palais des Lacs (carte 10853) |
| 17 quêtes de débutant de StarLoco (Incarnam, Astrub), suivies dans « Tes quêtes » | `mods/sql/050-starloco-quests.sql` | PNJ d'Incarnam et d'Astrub ; dans `flotte`, ces cartes sont hors des îles |
| Poutch Ingball niveau 200, 50 000 PV | `mods/sql/040-poutch-200.sql`, `MOD_POUTCH_200` | Kanojedos, cartes 534 (case 167) et 2021 (case 316) ; dans `flotte`, ces cartes sont hors des îles |

## Volontairement propre à un jeu
| Feature | Jeu | Raison |
|---|---|---|
| Taux d'XP, de drop, pods | chacun | rythme du jeu |
| Quêtes des îles, Fruits d'Écho, +1 PA / +1 PM des équipements | flotte | contenu des îles |
| Zaaps gratuits, donjons sans clef, marchands d'équipement, objets rayonnants, Dofus en drop | temporix | règles du serveur Temporis |
