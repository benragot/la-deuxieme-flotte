# Dofus TemporiX — plan technique

Jeu `flavors/temporix/` : Dofus 1.29 (données communes) + règles du Temporis des 10 ans de Dofus Touch choisies par
l'humain le 12/12/2026. Chaque mécanique = option moteur au **défaut neutre**, activée dans `flavors/temporix/flavor.env`.
`dofus` et `flotte` ne doivent changer en rien.

Non retenu : titres, montiliers, nouvelles classes, percepteurs, hôtel de vente, arènes, cartes blanches, gâteau,
quête des 6 Dofus, Île de l'Ascension, panoplies Gélatineux/Ankarton, récompenses de fin.

## Fondations (faites par Opus)
- Options déjà lues par `GameConfiguration`, `config.ini.example`, `start-server.sh`, `flavor.env` (ne pas y retoucher) :
  `player().zaapsEnabled() / dofusLinked() / crusherEnabled() / infinityShieldItem()`, `fight().equipmentDropChance() /
  dofusDropChance() / dofusDropMinLevel() / radiantChance() / maxPlayerResistance()`.
- `ActionType.INTERACT` (`GA500<cellule>;<compétence>`) → `InteractWithObject` (après le déplacement) →
  premier `InteractiveObjectHandler#supports(gfx, compétence)` ; enregistrer les gestionnaires dans `GameModule`,
  `new InteractWithObjectFactory(...)`.
- Effets `RADIANT_ITEM` (2000 = `7d0`) et `INFINITY_SHIELD_RANK` (2001 = `7d1`), `ShieldSlot` (emplacement 15).
- XP/drop ×15, réapparition ×6, 25 000 pods (`sql/010-base.sql`).
- `scripts/test-server.sh start|stop <port>` : serveur de test isolé (realm = port, jeu = port + 1111).

## Règles communes à tous les morceaux
1. Lire `CLAUDE.md` et `.claude/rules/`. Aucune interface graphique. Ne **jamais** toucher aux ports 4444/5555, à
   `pkill`, `make start|stop|reset-db`, ni aux bases `araknemu*` autres que la base de test du morceau.
2. Ne modifier que les fichiers du morceau. Dans `GameModule.java`, seulement les lignes nécessaires.
3. Écouteurs d'un joueur : classes nommées, jamais de lambda (`DefaultListenerAggregate` est unique par classe).
4. Java : style du dépôt (final partout, Javadoc anglaise, licence), tests JUnit avec `GameBaseCase`, cas d'erreur
   et option désactivée testés. Lancer les tests liés : `./scripts/test.sh A,B,C`.
5. Finir par un test protocole réel sur serveur de test quand le morceau a un comportement réseau.
6. Un seul commit sur la branche de l'agent (anglais, Conventional Commits). Pas de push, pas de fusion.
7. Ne pas modifier `CLAUDE.md` ni ce plan : signaler les pièges dans le rapport.

Base de test : `FLAVOR=temporix DB_NAME=araknemu_temporix_test_<x> SEED=/Users/benjaminragot/la-deuxieme-flotte/build/seed-araknemu.sql ./scripts/reset-db.sh --no-convert`.
À la fin : arrêter le serveur de test et supprimer sa base.

Code du client décompilé (lecture seule) : `/private/tmp/claude-501/s/346866640160/scratchpad/as/scripts/__Packages/`
(`dofus/aks/*.as` = paquets). Référence StarLoco : `/Users/benjaminragot/la-deuxieme-flotte/reference/starloco-game/`.

## A. Zaaps (port 14444, base `_a`)
- Objets : gfx 7000, 7026, 7029, 4287. Compétences : 114 « Utiliser », 44 « Sauvegarder ».
- `WaypointService` (paquet `game/exploration/waypoint`) : liste des zaaps calculée **une fois** en parcourant les
  `MapTemplate` (33 attendus sur les données réelles ; pas de table codée en dur) ; case d'arrivée = case praticable
  la plus proche du zaap, qui n'est pas un déclencheur de `MAP_TRIGGER`, reliée au reste de la carte (pas une poche isolée).
- Découverte : à l'arrivée sur une carte à zaap (y compris à l'entrée en jeu) → enregistré, message `Im024` la 1re fois.
  Table `PLAYER_WAYPOINT (PLAYER_ID, MAP_ID)`, dépôt `data/living/repository/player` + SQL, créée par
  `initialize()` **et** `scripts/migrate-db.sh` (`CREATE TABLE IF NOT EXISTS`) ; lignes supprimées avec le personnage.
- 114 : ouvre une `Interaction` et envoie `WC<carte de sauvegarde>|<carte>;0|…` (zaaps connus, même super-zone,
  carte courante comprise ; coût toujours 0).
- `WU<carte>` : refuser (`WUE`) si l'interaction n'est pas ouverte, zaap inconnu, autre super-zone ou carte courante ;
  sinon `WV`, fin de l'interaction, changement de carte. `WV` du client : ferme l'interaction, renvoie `WV`.
- 44 : position de sauvegarde = case d'arrivée du zaap, message `Im06`.
- Vérifier que le personnage qui meurt/rappelle revient bien à la position sauvegardée (mécanisme existant).
- Script `scripts/test-zaap.py` (modèle : `test-dialog.py`) : marche au zaap, clique, voyage, revient, sauvegarde.

## B. Équipements, Dofus et objets rayonnants (port 16444, base `_b`)
> Règles de butin actuelles (chance par objet, boss, rayonnants) : `docs/flavors.md`. Le texte ci-dessous est le plan d'origine ;
> `EQUIPMENT_DROP=100` donne maintenant **tous** les objets possibles d'un coup.

- `EquipmentDropProvider` (nouveau `DropRewardProvider`, après `PvmItemDropProvider`), actif si une chance > 0.
  Pour **chaque monstre battu** : tirage `equipmentDropChance` → un équipement au hasard dont le niveau est dans
  [niveau monstre − 10, niveau monstre + 10] (élargir de 5 en 5 vers le bas si la tranche est vide) ; tirage `dofusDropChance`
  Depuis le 12/12 : parmi les objets de la **famille** du monstre seulement (tables `EQUIPMENT_DROP_MONSTER` / `EQUIPMENT_DROP_FAMILY`, guide `docs/temporix-drops.md`) ;
  (× 5 si le monstre est un boss : archi-monstre de donjon repérable par les données, sinon groupe à `WIN_FIGHT_TELEPORT`)
  si niveau ≥ `dofusDropMinLevel` → un des Dofus (type 23) au hasard. L'objet va à un gagnant joueur tiré au
  hasard, pondéré par sa prospection. Invocations battues : rien.
- Réserve = tables de données : types 1-11, 16, 17, 19, 20, 21, 22, 81, 82 et 18 (familiers) ; écarter objets inconnus du client, objets
  éthérés (`et` dans les données du client), sans effet, et ceux réservés à l'administration. Le serveur ne lit pas
  le client : produire la liste par un script versionné `scripts/build_temporix_drops.py` → table SQL
  `EQUIPMENT_DROP (ITEM_TEMPLATE_ID PRIMARY KEY)` dans `flavors/temporix/sql/020-equipment-drop.sql` (généré, versionné) ; table absente
  ou vide = aucun drop et un avertissement au démarrage, pas d'erreur.
- `DropReward` doit pouvoir porter des `Item` déjà créés (en plus de `items()` id → quantité), affichés dans le
  paquet de fin de combat avec les autres et ajoutés à l'inventaire tels quels (`AddItems`).
- Rayonnant (`RadiantItemFactory` ou équivalent, réutilisable) : tirage `radiantChance` sur ces objets **et sur les
  équipements/Dofus du butin normal du monstre**. Objet créé avec jets maximaux, puis chaque bonus positif
  (caractéristiques ; initiative, prospection, pods ; dégâts min/max d'une arme) × 1,5 arrondi **au-dessus**. Un seul bonus positif au total (hors
  dégâts d'arme) → × 2 (Gelano : 2 PA ; Dofus Ocre : 2 PA ; Vulbis : 2 PM). Malus : valeur la moins mauvaise, inchangée. Puis effet marqueur
  `RADIANT_ITEM`. L'objet doit survivre à sauvegarde/rechargement, échange, banque et équipement (stats x1,5 réelles).
- Tester les chances avec 0 et 100 %, et les distributions par un tirage de masse. Test réel : bot en combat avec
  `EQUIPMENT_DROP=100 RADIANT_CHANCE=100`.

## C. Nom doré dans le client (sans serveur)
- `mods/client/as2/61-radiant.as`, `// @flag MOD_RADIANT` ; `MOD_RADIANT=0` dans `mods/client/mods.env` (commenté),
  déjà à 1 dans `flavors/temporix/client.env`.
- Objet rayonnant = un élément de `item._aEffects` a le type 2000. `dofus.datacenter.Item#style` (getter) renvoie alors
  `"Radiant"` (prioritaire sur `ItemSet` et `Ethereal`). Ajouter les styles `RadiantToolTip`, `RadiantLeftMediumBoldLabel`,
  `RadiantLeftSmallLabel` à `dofus.graphics.gapi.styles.DofusStylePackage` (copie des `ItemSet…`) : **doré** vif 0xFFC400 sur fond
  sombre, 0x9A6B00 pour l'étiquette posée sur fond clair. Recenser **tous** les usages de `.style +` (inventaire, coffre, échange,
  boutique, fin de combat, raccourcis) et les styles réellement demandés ; un nom de style manquant = texte invisible.
- `getEffectText(2000)` → « Objet rayonnant » (ligne de la fenêtre d'objet), `getEffectText(2001)` → « Rang #1 / 1000 ».
  Compatible avec `MOD_FRUITS` et `MOD_ITEM_RANGES` (chaîner l'original). Étudier comment `style` (addProperty) est résolu avant de l'écraser.
- Vérifier aussi (lecture du code) l'affichage de totaux PA/PM élevés (> 12 PA, > 6 PM) : bandeau, fiche du personnage,
  zone de déplacement ; rapporter sans corriger si gros.
- Vérifications : `patch-client-mods.py --source-only`, puis patch complet sur un clone (`cp -cR` de
  `/Users/benjaminragot/la-deuxieme-flotte/client` vers un dossier temporaire ; jamais sur `client/` ni `build/clients`), et relecture du bytecode injecté.

## D. Dofus liés et plafond de résistances (port 18444, base `_d`)
- `dofusLinked` : objet de super type `DOFUS` refusé dans `PlayerExchangeParty` (échange entre joueurs), pas en banque
  ni à la vente. Réponse réseau : message clair (`cMK`/`Im` existant, à justifier dans le client) et l'objet reste à sa
  place sans bloquer l'échange. Aucun contournement (quantité, kamas, modification après acceptation).
- `maxPlayerResistance` : plafonne la résistance en % d'un **joueur** (équipement + buffs) pour chaque élément, partout
  où elle compte (`DamageApplier` et toute autre lecture de `percentResistance`, y compris la simulation de l'IA) ;
  les résistances négatives et les monstres/invocations ne changent pas. Un seul point de vérité. Résistances fixes non plafonnées.
- Vérifier par test qu'aucun plafond de PA, PM, portée ou invocations n'existe côté serveur (équipement donnant 20 PA,
  10 PM, 15 PO) ; s'il y en a un, le signaler.

## E. Marchands et donjons sans clé (port 20444, base `_e`)
- `scripts/build_temporix.py` (déterministe, option `--check`) génère `flavors/temporix/sql/100-merchants.sql`, `110-dungeons.sql` et
  `flavors/temporix/client/as2/70-flavor-texts.as` (mod `flavor-texts`, `// @flag MOD_FLAVOR_TEXTS`, mêmes surcharges
  que celui de flotte : `_global.LDDF.ft` avec `N`, `DQ`, `DR`, `I` ; le morceau F y ajoutera des entrées : prévoir un
  dictionnaire clair dans le script).
- Marchands : Village d'Amakna, carte 951 (zaap) ou une voisine extérieure directe, choisie sur l'aperçu
  (`render_map.py`) : place dégagée, PNJ sur cases praticables, espacés, visibles, sans boucher passage ni zaap, et pas de groupe de monstres. Un itinéraire à
  pied vers le concasseur (carte 2051, case 257) est vérifié dans `MAP_TRIGGER`.
- PNJ 9101+, un par catégorie, nom explicite (« Marchande d'amulettes »…) : amulettes, anneaux, ceintures, bottes,
  chapeaux, capes et sacs, boucliers, armes (3 PNJ : arcs/baguettes/bâtons ; épées/dagues/haches ; marteaux/pelles/autres), familiers, consommables (pains, potions, poissons et viandes
  comestibles, bières, fées d'artifice), ressources (3 PNJ équilibrés), parchemins (caractéristiques et sorts). Apparences variées de PNJ existants du client.
- Articles : connus du client, non éthérés, avec un prix > 0 ; ni Dofus, ni objets de quête, ni clefs, ni documents, ni objets sans effet utile
  ou non gérés par le serveur (vérifier la fabrique du super type). **Prix serveur = prix affiché** : le client lit `p` dans `items_fr` →
  mettre à jour `ITEM_TEMPLATE.PRICE` ; équipements sans prix ou à prix dérisoire (< niveau² × 4) : prix `max(p, niveau² × 4)`
  des deux côtés (champ `IP` des textes, comme flotte). Interdit : un prix d'achat ≤ au prix de revente.
- Donjons sans clé : supprimer les lignes `REM_OBJECT` de `NPC_RESPONSE_ACTION` qui consomment une **clef** (pas 197, 4614, 4615) ; la réponse
  reste visible et téléporte. Les clefs ne doivent plus être exigées nulle part.
- Test réel : `test-npc-store.py` (achat, revente) sur chaque PNJ, `test-npc-response.py` sur ≥ 5 donjons sans clef.

## F. Concasseur et Bouclier de l'Infini (port 22444, base `_f`), après fusion de A-E
- Concasseur : gfx 7021, compétence 181 « Briser un objet » ; 121 ignorée. Ouvre la fenêtre de craft du client
  (`ECK3|<cases>;181`), accepte des équipements (types de la réserve B, Dofus exclus) posés par `EMO`, `EK` les brise.
- Runes : pour chaque bonus positif, poids = valeur × poids unitaire (table `runes` de StarLoco, recopiée dans une constante) ;
  rendement aléatoire 50-80 % ; converti en runes de base / Pa / Ra de la caractéristique, la plus grosse d'abord, reste
  arrondi au hasard. Un rayonnant rend donc plus.
- Bouclier : objet 50001 (type 82, niveau 1, icône d'un bouclier existant), lié au compte, non vendable ni brisable,
  unique. Rang et points gardés dans l'effet 2001 de l'exemplaire (aucune table). Bonus proportionnels au rang, arrondis : rang 1000 = +7500 vitalité,
  +2000 % dommages (« puissance »), +200 prospection.
- Coût du rang r → r+1 : `5 + r / 50` points de poids de rune (~15 000 points au total).
- PNJ « Gardien de l'Infini » à côté du concasseur : « Donne-moi le bouclier » (une fois par personnage, redonné s'il n'en a plus), « Nourris mon
  bouclier avec toutes mes runes » (message du résultat : rang atteint). Même équipé, stats recalculées tout de suite.
