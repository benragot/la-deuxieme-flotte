# Mods du client Flash 1.29.1.2

Mods de confort pour le client Dofus 1.29.1.2, appliqués par script et entièrement réversibles.
Aucun SWF ni code décompilé n'est versionné : seuls les sources AS2 (`mods/client/as2/`), la configuration
(`mods/client/mods.env`) et les scripts le sont.

## Commandes

| Commande | Effet |
|---|---|
| `make install-ffdec` | installe JPEXS ffdec 26.5.0 dans `tools/ffdec/` (compilateur AS2, SHA-256 vérifié) |
| `make patch-client` | repart des SWF d'origine (`build/client-orig/`), applique les correctifs `FIX_*` puis les mods `MOD_*` ; rejouable |
| `make unpatch-client` | remet les 3 SWF d'origine (SHA-256 de `mods/client/originals.sha256` vérifiés) et les animations d'origine |
| `MOD_TACTICAL=0 make patch-client` | surcharge ponctuelle d'un flag (variables d'environnement > `mods.env`) |
| `python3 -I scripts/patch-client-mods.py --check` | indique si `loader.swf` contient les mods |

Les changements sont pris en compte au **prochain lancement** du client (Flash peut rester ouvert pendant le patch).
Depuis un worktree, pointer vers le checkout principal :
`CLIENT_DIR=…/client CLIENT_BACKUP_DIR=…/build/client-orig FFDEC_JAR=…/tools/ffdec/ffdec-cli.jar`.

## Mods et flags (`mods/client/mods.env`)

| Flag | Défaut | Effet |
|---|---|---|
| `FIX_LANG_VERSIONS` | 1 | correctif des noms de monstres « undefined » |
| `FIX_CHAT_SCROLL` | 1 | correctif du chat qui remonte en haut |
| `FIX_SPRITE_GHOSTS` | 1 | copies figées d'un monstre affichées loin de lui (sprites 1089, 1460, 1507, 1632, 9001, 9077) |
| `MOD_FPS60` | 1 | 60 FPS : en-tête de loader/core/soma, sprites re-timés ×3 et interpolés, chiffres de dégâts recalés (pièges : `.claude/rules/client-flash.md`) |
| `MOD_FULL_HD` | 1 | Images 2 fois plus fines, même taille à l'écran : décors, carte du monde, icônes de sorts, illustrations, fonds d'interface (`scripts/patch-client-hd.py`, Real-ESRGAN : `make install-upscaler`). En 1920 x 1080 le jeu est étiré x 1,94. Personnages, monstres et fenêtres sont vectoriels, donc déjà nets. Test : `python3 -I scripts/test-client-hd.py` |
| `SPRITE_INTERPOLATE` | * | sprites dont les images intermédiaires sont calculées : `*` = tous (personnages, monstres, montures), ou une liste (`10,11`) |
| `MOD_SMOOTH_MOVE` | 1 | déplacements à chaque image au lieu de toutes les 40 ms, même vitesse (`23-smooth-move.as`) |
| `SPELL_ANIM_SPEED` | 0.85 | animations de sorts 15 % plus lentes (1 = vitesse 60 FPS) ; particules par code et 32 sorts à scripts inchangés |
| `MOD_FIGHT_SLOW_MOVE` / `FIGHT_MOVE_FACTOR` | 1 / 0.75 | déplacements en combat 25 % plus lents |
| `MOD_DEBUG_CONSOLE` | 1 | `/console` puis `/fps` en jeu pour tout compte (diagnostic local) |
| `MOD_POC_BADGE` | 1 | petit texte gris « [Modded] LDDF … » en haut à gauche (liste des mods actifs) |
| `MOD_DEBUG` / `KEY_DEBUG` | 1 / 74 (J) | écrit un diagnostic dans le chat : 12 dernières touches (focus, traitée par LDDF ou le client), état de la file d'actions du joueur, journal des mods |
| `MOD_MAP_LOADING_FIX` | 1 | « Chargement de la carte… » ne reste plus ~40 s sur une carte déjà chargée (`15-map-loading.as`) : le message de `GA;2`, affiché après une attente de 50 ms dans la file d'actions, n'est plus ouvert si la carte est déjà construite (`Battlefield#isMapBuild`) |
| `MOD_FIGHT_CLEAR_EFFECTS` | 1 | Effets en double (ou valeurs additionnées) dans la liste des effets d'un combattant après la mort d'un autre (`16-fight-clear-effects.as`) : le `GIe` d'Araknemu (tout effacer avant de renvoyer les effets) ne faisait rien, `Game#onClearAllEffect` parcourant les champs de `datacenter.Sprites` au lieu des sprites |
| `MOD_FIGHT_TURN_SAFE` | 1 | Fin de tour rapide sans perte (`22-fight-turn-safe.as`) : au `GTM`, les messages de chat encore en file (« X perd N PDV ») sont écrits avant que `Game#onTurnMiddle` vide les files (`Sequencer#clearAllNextActions`), le déplacement en cours est arrêté net sur sa case (sinon `basicMove` continue depuis la case finale : le perso glisse au-delà) ; Espace attend la fin de l'action en cours (`GAF` + file vide, au plus `TURN_END_WAIT_MS`). Diagnostic : touche J. Le serveur (`fight.turn.clientReadyTimeout`, `GTR`/`GT`) évite déjà ces cas |
| `MOD_FIGHT_FAST_ANIM` / `FIGHT_ANIM_MAX_MS` | 1 / 400 | la file d'actions de combat n'attend pas plus de N ms par animation (sort, attaque, mort) |
| `MOD_SCREEN_EDGES` | 1 | Noms au survol, icônes d'effets et chiffres de dégâts gardés dans la zone visible (`24-screen-edges.as`) ; test : `node scripts/test-screen-mods.js` |
| `MOD_SEE_BEHIND` | 1 | Personnage ou monstre caché par un décor : affiché par-dessus à 60 %, tant qu'il est caché (`25-see-behind.as`) : effet de l'option native « Transparence », appliqué sprite par sprite ; même test. Ne compte pas les objets externes (`cellExt<n>`) |
| `MOD_FIGHT_QUEUE` | 1 | File d'attente des actions de combat (`26-fight-queue.as`) : déplacement, corps à corps et sort s'enchaînent sans attendre les animations ; visée depuis la case prévue, tout est revérifié avant l'envoi ; file annulée si le tour finit, si la case prévue n'est pas atteinte, si la cible a bougé ou si le serveur refuse ; tests : `node scripts/test-fight-queue.js` (règles) et `node --expose-internals scripts/test-fight-real-client.js <code du client décompilé>/scripts/__Packages 5000` (vrai code du client + clics au hasard ; à relancer après toute modification de ce mod) |
| `MOD_SELF_CAST` | 1 | Clic droit ou Maj + clic gauche sur un sort = lancé sur soi (`27-self-cast.as`). Sur un sort en combat, le menu du clic droit est retiré par le lanceur AS3 `jeu.swf` (`scripts/patch-client-rightclick.py`), qui ouvre le jeu ; il peut encore s'ouvrir sur les autres boutons. Trace : console de debug, « clic droit (jeu.swf ou menu) : sort » ; `00-core.as` y répare `loadClip` et `hitTest` |
| `MOD_CELL_AIM` | 1 | Pendant la visée (sort ou corps à corps), seules les cases réagissent à la souris (`28-cell-aim.as`) : un gros monstre ne capte plus le clic destiné à la case derrière lui ; le nom affiché est celui du personnage de la case survolée ; hors visée, survol et clic natifs ; tests : `node --expose-internals scripts/test-cell-aim.js <code du client décompilé>/scripts/__Packages`, et dans le vrai lecteur avec de vrais clics `test-launcher.py visee` (`en-ligne.yml` ; après une modification du mod : `test-launcher.py sonde-swf`) |
| `MOD_TACTICAL` | 1 | damier neutre + décors masqués, **systématique** en combat (aucune touche de bascule) |
| `MOD_FAST_RESULT` | 1 | Entrée/Espace ferment l'écran de fin de combat |
| `MOD_KEYS` | 1 | raccourcis ci-dessous |
| `MOD_WIDESCREEN` / `WIDESCREEN_LEFT` / `WIDESCREEN_MIN_LEFT` / `WIDESCREEN_FIGHT_CHAT_PCT` | 1 / 246 / 100 / 60 | Écran large **adaptatif** : scène en `noScale`, le jeu (742×556) remplit la hauteur de la fenêtre, la largeur restante devient une colonne à gauche (texte réduit jusqu'à ×0,5 si elle est plus étroite que `WIDESCREEN_LEFT` ; bandes en haut/bas seulement sous `WIDESCREEN_MIN_LEFT`) ; journal de combat en haut, chat général + saisie en bas ; en combat, dans l'ancien emplacement du chat : effets du combattant choisi (clic sur un portrait de la frise, défaut : mon perso) et 9 raccourcis en plus (grille 3×3, positions 15-23) ; listes déroulantes (ComboBox) recalées (`55-widescreen-combo.as`) |
| `MOD_FLAVOR_TEXTS` | 0 (1 pour flotte et temporix) | textes du jeu actif : monstres, sorts, objets, PNJ, zones (`docs/flavors.md`) |
| `MOD_RADIANT` | 0 (1 pour temporix) | Objets rayonnants (`61-radiant.as`) : un exemplaire portant l'effet 2000 a une étoile dorée sur son icône dans toutes les cases d'objets (`Container#contentData`) et le style `Radiant` (`Item#style`), donc nom doré (or vif 0xFFC400 sur fond sombre, 0x9A6B00 dans les listes claires) dans la fenêtre d'objet, les listes (inventaire, coffre, échange, boutique) et les infobulles de l'inventaire ; lignes « Objet rayonnant » (2000) et « Rang #n / 1000 » (2001). Pas doré : écran de fin de combat (le paquet ne porte pas les effets), liens du chat, infobulles d'atelier |
| `MOD_SHIELD_ANY_WEAPON` | 1 | Plus aucune arme à deux mains (`44-shield-any-weapon.as`) : croix, emplacement grisé et icône « deux mains » retirés ; le serveur n'applique pas cette contrainte |
| `MOD_POUTCH_200` | 1 | Poutch Ingball niveau 200 des Kanojedos (`64-poutch-200.as`) : ajoute le grade 6 aux données du client ; serveur : `mods/sql/040-poutch-200.sql` |
| `MOD_CRUSHER` | 1 | Concasseur (`45-crusher.as`) : 1000 objets ou piles au lieu de 8, inventaire réduit aux objets brisables, « Tout ajouter » (sauf rayonnants), « Tout retirer », confirmation avec le nombre ; sans effet dans un jeu où `CRUSHER` est désactivé |
| `MOD_SHOP_SORT` | 1 | Boutique de tous les PNJ (`62-shop-sort.as`) : articles rangés par niveau croissant, puis numéro d'objet, dans chaque onglet et chaque type. Les autres tris du menu « + » restent possibles ; l'inventaire du joueur n'est pas touché |
| `MOD_CHAT` / `CHAT_FONT_SCALE` / `CHAT_GROUP_DAMAGES` | 1 / 1.15 / 1 | Meilleur chat (`56-chat.as`) : police du style `ChatTextArea` ×1,15 ; un bloc par lancer, même en zone : une ligne par cible « X perd Z (A+B) PDV. » (total noir, parties colorées : neutre gris, terre marron, eau bleu, air vert, feu rouge ; un seul effet : « perd A PDV. »), un même effet sur plusieurs cibles sur une ligne (« Bouftou (x2), Tofu : … »), puis les soins en dernier, additionnés et toujours en rouge (vol de vie). Test sans le jeu : `node scripts/test-chat-mod.js` ; « attaque avec <arme> ». Le serveur ajoute l'élément en 3e champ de `GA;100` (`cible,valeur,élément`, 0 neutre, 1 terre, 2 eau, 3 air, 4 feu ; ignoré par le client d'origine) |
| `MOD_TRAVEL` | 1 | Voyage automatique : double-clic sur la carte du monde (`66-travel.as`, détail plus bas) |
| `MOD_SPELL_TINT` | 1 | Icônes de sorts légèrement teintées selon l'élément (`65-spell-tint.as`, détail plus bas) ; test : `node scripts/test-spell-tint.js` |

## Touches (inactives quand un champ texte a le focus : chat, login, recherche, popups)

| Touche (code) | Flag | Action |
|---|---|---|
| Espace (32) | `KEY_END_TURN` | combat : fin de tour si c'est mon tour ; placement : Prêt / Pas prêt. Hors combat : comportement natif |
| X (88) | `KEY_CREATURE` | mode créature forcé / automatique (hors combat) |
| Entrée, Espace | `MOD_FAST_RESULT` | ferment l'écran de fin de combat |
| Échap | natif | ferme aussi l'écran de fin de combat |
| Ctrl+Fin | natif | fin de tour (raccourci d'origine, conservé) |
| J (74) | `KEY_DEBUG` | diagnostic dans le chat |

Une touche déjà liée à un raccourci natif sans modificateur (y compris un raccourci personnalisé) reste au client
(sauf Espace en combat). Codes = `Key.getCode()` (lettres : A = 65 … Z = 90). L'humain joue sur un MacBook Air QWERTY ANSI : pas de
touches F (F1-F12 = fonctions macOS) ni de pavé numérique, préférer des lettres libres.

## MOD_TRAVEL : voyage automatique (23/12)

Double-clic sur une case de la carte du monde : le personnage y va à pied, de carte en carte, avec les marches normales du jeu.
- Client (`66-travel.as`) : retient seulement la destination et envoie `BaG<x>,<y>,<super-zone affichée>` au départ puis à chaque
  arrivée sur une carte (`GDK`). Serveur (`player.travel`, `TRAVEL`, `Travel` / `TravelService`) : `BaG<chemin>` jusqu'au prochain
  passage, `BaGK` arrivé, `BaGE` pas de chemin. Rien n'est gardé côté serveur.
- Itinéraire = de carte voisine en carte voisine, dehors, seulement par des cases de changement de carte (`MAP_TRIGGER`) accessibles à
  pied : jamais de bateau, de zaap ni de PNJ. `TravelService` additionne des coûts : 1 par carte voisine (diagonale comprise : ponts),
  `INDOOR_COST` par maison ou souterrain, `JUMP_COST` par saut entre cartes éloignées. Un détour dehors est donc toujours préféré à une
  grotte, et une grotte à un saut. Un saut n'est permis que si la carte d'arrivée a un passage de retour (radeaux de Moon, plates-formes
  brigandines) ; sans retour, c'est une téléportation, souvent une erreur de StarLoco : jamais empruntée (« Pas de chemin à pied »).
- Arrivée : dehors s'il existe une carte extérieure à cette position (`maps.INDOOR`). Conditions des passages ignorées, comme à la marche.
  Une case occupée par un monstre ou un PNJ est contournée si possible.
- Arrêt : clic au sol, combat ou autre action du joueur, reconnue au paquet envoyé (`tvStops` : objet utilisé, dialogue, boutique, zaap, porte,
  téléportation du maître de jeu). S'équiper ou écrire dans le chat ne l'arrête pas. Indisponible en combat et sur la carte d'un donjon.
- La première recherche sans résultat après un démarrage du serveur prend 1 à 3 s (toutes les cartes parcourues), puis ~30 à 500 ms.
- Tests : `TravelTest`, `node scripts/test-travel-mod.js`, `scripts/test-travel.py` (vrais trajets, jusqu'à 100 cartes, chaque carte
  voisine de la précédente).

## Téléportation par la carte du monde (natif, compte maître de jeu)

Le client 1.29 et Araknemu la gèrent déjà : pour un compte MJ, Maj + double-clic (double-clic seul si `MOD_TRAVEL=0`) sur la carte du monde envoie
`BaM<x>,<y>` (`MapExplorer.doubleClick` -> `Basics.autorisedMoveCommand`) et le serveur téléporte sur la carte de
ces coordonnées (`GoToGeolocation`, même cellule ou la plus proche praticable). Hors combat et hors donjon.

- `make gm` (= `./scripts/set-account-permissions.sh test 1`) donne la permission `ACCESS` au compte `test` ;
  `make reset-db` crée désormais `test` avec cette permission (`TEST_PERMISSIONS=0` pour l'éviter).
- Effet à la prochaine connexion. Effets de bord du statut MJ : console admin du client (Ctrl+²), canal admin.
- Retirer : `make gm P=0`.

## Fonctionnement technique

1. `scripts/patch-client-mods.py` concatène les fichiers `as2/*.as` activés (1re ligne `// @always` ou
   `// @flag MOD_X`) après un prélude `_global.LDDF_CFG = {…}` (toutes les valeurs de `mods.env`), les compile
   avec `ffdec -importScript` dans un SWF minimal, puis insère le DoAction obtenu dans `loader.swf` juste avant
   `dofus.DofusLoader.main(this)`. Cette étape ne modifie aucun bytecode existant ni la cadence ; le passage à 60 FPS est un patch
   à part (`MOD_FPS60`, `scripts/patch-client-framerate.py`).
2. `00-core.as` emballe `DofusLoader.prototype.initCore` : une fois `core.swf` chargé, chaque mod s'installe
   (monkey-patching de prototypes) dans un try/catch ; le journal est dans `_global.LDDF.log`.
3. Points d'accroche :
   - déplacement en combat : bytecode de `ank.battlefield.mc.Sprite#moveToCell` (`patch-client-fight-move-speed.py`) ;
   - animations : `ank.utils.Timer.setTimer` (délai « sequencer » plafonné pour `setAnim`, `setSpriteAnim`,
     `addEffect`), `Sequencer.onActionTimeOut`, `MovieClip.prototype.end`, `GlobalSpriteHandler.applyEnd` ;
   - mode tactique : calques d'`ExternalContainer` (sol/Object1/tuiles Object2 masqués, damier à la profondeur 250),
     ticker par frame qui restaure tout en sortie de combat ou au changement de carte ;
   - 16/9 (`50-widescreen.as` + `scripts/patch-client-stage.py`, largeur du RECT dans l'en-tête ;
     fenêtre initiale seulement) ; au runtime `Stage.scaleMode = "noScale"` et `_root` mis à l'échelle/décalé à chaque redimensionnement (`Infos#sendScreenInfo` remet `showAll` : le ticker corrige) ; `ComboBox#drawList` dessine sa liste à des coordonnées globales dans `_root` : converties par `globalToLocal` ; le cadre `MASK` du cœur (rectangles opaques autour de 0-742) est
     masqué à gauche ; `Kernel.showMessage` marque les `INFO_FIGHT_CHAT`, `ChatManager.refresh` les sort de
     l'historique général vers le journal du haut (`ChatArea` ajoutée dans le bandeau) ; `TimelineItem.onRelease`
     choisit le combattant du panneau d'effets (liste `UI_PlayerInfosEffectsItem`, rafraîchie par ticker) au lieu
     d'ouvrir la fenêtre `PlayerInfos` (inchangé pendant une visée de sort) ; `Banner.displayMovableBar` suit l'état
     combat et `MovableContainerBar.drawBar/move` dessinent la barre `MovableBar` en grille fixe ;
   - clavier : `dofus.managers.KeyManager.onKeyDown` (avant le traitement natif, si `Selection.getFocus()` est vide) ;
   - mode créature : `dofus.aks.Game.onSpriteMovement` ; fin de combat : UI `GameResult.callClose()`.

### Intégrité réseau (GKK)

Le client envoie `GKK<id>` via une action non bloquante (`GameActions.actionAck`) ajoutée **derrière** les
animations dans le séquenceur du joueur, à la réception de `GAF`. Le mod ne supprime aucune action : il raccourcit
seulement l'attente des animations par le chemin natif `onActionTimeOut -> onActionEnd`. Une fin d'animation
arrivant après coup (le client ne vérifie pas l'identifiant d'action) est absorbée si la tête de file n'est plus une
animation, pour ne jamais dépiler une autre action. Côté serveur, Araknemu termine une action au `GKK` **ou** à
l'expiration de sa durée (`ActionHandler.start` : `Move` 300 ms/case, `Cast` 500 ms) : un client plus rapide ne
peut pas bloquer le combat, il envoie seulement ses `GKK` plus tôt. Vérification : `make debug`, puis dans
`server/logs/network-debug.log` chaque `GA…` du joueur doit être suivi d'un `GKK` reçu.

## Rollback

```bash
make unpatch-client     # SWF d'origine (SHA-256 vérifiés) et animations ; retire aussi les correctifs FIX_*
```

Garder seulement les correctifs : mettre tous les `MOD_*` à 0 puis `make patch-client` (résultat identique octet pour
octet au client « correctifs seuls »). En dernier recours : copier à la main `build/client-orig/*` dans `client/`.

## MOD_SITE_SPELLS : sorts de solomonk.fr dans l'interface

Le client lit ses sorts (PA, portée, effets, zones) dans `spells_fr_*.swf`, pas sur le serveur : pour que les
info-bulles et la portée suivent les sorts du site, `mods/client/as2/60-site-spells.as` (généré par
`scripts/gen-site-spells-as.py` depuis `data/solomonk/*-spells.json`) remplace, dans `api.lang.getSpellText(id)`,
les niveaux `l1..l6` des sorts du site. Mise à jour : `python3 -I scripts/solomonk_spells.py`, puis
`python3 -I scripts/gen-site-spells-as.py`, `make patch-client` et `make reload-data` (serveur arrêté).
Désactiver : `MOD_SITE_SPELLS=0` dans `mods/client/mods.env`, puis `make patch-client`.

## MOD_FRUITS et MOD_ITEM_RANGES (5/12)

- `MOD_FRUITS` (`57-fruits.as`, activé par `flavors/flotte/client.env`) : texte de l'effet 700 (« Tous vos sorts
  frappent en Feu ») et élément du Fruit d'Écho mangé dans le grimoire / les infobulles de sorts. Le fruit mangé
  arrive du serveur en case 20 : barre des bonbons en haut de l'écran (voir `docs/flavors.md`).
- `MOD_ITEM_RANGES` (`58-item-ranges.as`) : fenêtre d'objet, onglet « Effets » : plages du modèle, lues dans le
  champ `lr` des données de langue de l'objet (`[[effet, min, max], …]`, écrit par `scripts/build_flavor.py` pour
  les objets d'un jeu) ou dans les tables générées des équipements Dofus (voir « Confort commun »). Exemplaire : « +26 Intelligence (11 à 35) » ; objet sans exemplaire (butin, recette) :
  « +11 à 35 Intelligence ». Sans plage connue : affichage natif inchangé.

## MOD_SHOP_KEYS (6/12)

`42-shop-keys.as` (activé par défaut, `KEY_SHOP_SELL` = 13, Entrée) : dans la boutique d'un PNJ marchand
(`NpcShop`), Entrée appuie sur « Vendre » quand un objet de l'inventaire est sélectionné (`NpcShop#click` sur
`_btnSell` : fenêtre de quantité pour une pile, où Entrée valide nativement). Aucun achat au clavier. Sans boutique
ou sans objet sélectionné, Entrée garde son rôle natif (chat).

## MOD_SPELL_DOWNGRADE (8/12)

`43-spell-downgrade.as` (activé par défaut) : grimoire, bouton « - » (fonds natifs `ButtonMoinsUp/Down` de
`core.swf`, composant `Button`) à gauche du « + » (`SpellsItem#_btnBoost`) de chaque sort de niveau 2 ou plus, hors
combat ; le texte « points nécessaires » (`_lblBoost`) est décalé d'autant. Un clic envoie `SD<id du sort>` : le
serveur (`DowngradeSpell`, option `player.spell.downgrade`, `SPELL_DOWNGRADE=true` dans `mods/server/mods.env`) baisse le
sort d'un niveau et rend les points payés pour ce niveau (niveau N = N - 1 points), puis répond comme au « + »
(`SUK`, stats). Option serveur désactivée : `SUE` (message natif « impossible de monter le sort »).

## MOD_SPELL_TINT (18/12)

`65-spell-tint.as` (activé partout) : icônes de sorts teintées (couleurs franches depuis le 19/12) selon ce que fait le sort, partout où le client
les affiche (barre de sorts, grimoire, fiches de sort, création de personnage) : toutes passent par
`ank.gapi.controls.Loader#contentPath` (chemin `SPELLS_ICONS_PATH<id>.swf`), le mod teinte ce Loader.

| Sort | Teinte (multiplicateurs rouge, vert, bleu) |
|---|---|
| frappe Eau | bleue (0,7 / 0,9 / 1,35) |
| frappe Air | verte (0,72 / 1,2 / 0,68) |
| frappe Feu | rouge orangé (1,35 / 0,7 / 0,58) |
| frappe Terre | ocre (1,1 / 0,8 / 0,48) |
| frappe seulement Neutre | inchangée |
| placement sans dégâts : téléporte, recule, attire, échange de places, pousse jusqu'à la case, retour au départ (effets 4, 5, 6, 8, 783, 784) | inchangée |
| aucun dégât : boost, soin, invocation, état, retrait de PA/PM | jaune (1,3 / 1,2 / 0,55) |

Règle : effets normaux du niveau 1, dans l'ordre ; le **premier** effet de dégâts ou de vol de vie Eau/Terre/Air/Feu donne
la teinte (sort mixte = son premier élément non neutre, ex. Flèche Glacée : Feu puis retrait de PA = Feu). Élément d'un
effet = celui des données de langue du client (`effects_fr`, champ `e` : 85-88, 91-95, 96-100), plus 672 (Punition) et 82 (vol de vie
fixe, Folie sanguinaire) = Neutre, 131 (Poison Paralysant) = Feu. 89 (% des PDV du lanceur) est ignoré : dans les sorts de classe, c'est le
prix payé par le lanceur (Contrecoup, Mutilation : jaunes). Flotte : la barre est redessinée quand un fruit change l'élément (`57-fruits.as`).
Piège (400) ou glyphe (401) : élément du sort posé (Piège Sournois = Terre, Glyphe Enflammé = Feu ; piège sans dégâts = jaune).
Multiplicateurs seuls, sans décalage : les transformations natives (sort grisé ou rouge en combat, posées sur l'image,
enfant du Loader) se cumulent, un sort indisponible reste aussi sombre. Un Loader jamais teinté n'est pas touché.
Test hors jeu sur les vraies données du client (teinte de chaque sort des 12 classes) : `node scripts/test-spell-tint.js`.

## MOD_RESOURCE_SELL_PRICE (6/12)

`59-resource-sell-price.as` (activé partout, avec `RESOURCE_SELL_RATE=1.0` côté serveur) : le client calcule le prix de revente affiché
avec `SELL_PRICE_MULTIPLICATOR` (0,1) des données de langue, posé sur tout objet d'inventaire par
`CharactersManager#getItemObjectFromData`. Le mod pose `RESOURCE_SELL_PRICE_RATE` (1 = prix plein) sur les ressources
(super-type 9), comme le serveur (`economy.npc.resourceSellPriceMultiplier`). Les deux valeurs doivent rester égales.

## Confort commun (12/12)

- `MOD_ITEM_RANGES` : bonus sans jet d'un équipement = « +27 en agilité (fixe) » (13/12 ; pas les consommables, ni un
  exemplaire qui s'écarte du modèle). Couvre tous les équipements Dofus et les objets à jet variable : `58-item-ranges-data-NN.as`, généré
  par `scripts/gen-item-ranges-as.py` depuis le seed (chaînes `|objet:effet,min,max;…|`, cherchées à l'ouverture d'un objet).
  Le champ `lr` d'un objet propre à un jeu reste prioritaire. Article de boutique : ligne native (elle montre déjà la plage).
- `MOD_SHOP_SORT` (`62-shop-sort.as`) : boutiques triées par niveau, puis numéro d'objet ; l'inventaire n'est pas touché.
- `MOD_SPELL_SCROLLS` (`63-spell-scrolls.as`) : textes de 50043/50044, prix affiché des quatre parchemins à 1 kama, accueil du
  « Vendeur de parchemins » (PNJ 952).
