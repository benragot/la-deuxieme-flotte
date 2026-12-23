---
paths:
  - "scripts/configure-client.sh"
  - "scripts/start-client.sh"
  - "scripts/install-flash.sh"
  - "scripts/patch-client.sh"
  - "scripts/unpatch-client.sh"
  - "scripts/patch-client-*.py"
  - "scripts/client-files.sh"
  - "scripts/make-flavor-client.sh"
  - "scripts/gen-*-as.py"
  - "scripts/as2-dis.py"
  - "scripts/measure-smoothness.py"
  - "scripts/swf.py"
  - "client/**"
  - "mods/client/**"
  - "flavors/*/client/**"
  - "flavors/*/client.env"
---

# Client Dofus 1.29.1.2 et Flash Projector

- Le client (`client/`) et Flash (`tools/Flash Player.app`) sont fournis par l'humain et jamais commités.
  Ne pas chercher de miroir tiers pour le client Ankama.
- `client/config.xml` : `<connserver name="Local" ip="127.0.0.1" port="4444" />` **dans** `<conf>` ;
  `<server/>` racine ignoré ; garder `<dataserver url="data/" type="local" priority="3" />`.
  Valider avec `xmllint --noout` après modification ; garder la sauvegarde `config.xml.bak` d'origine.
- FlashPlayerTrust : `~/Library/Preferences/Macromedia/Flash Player/#Security/FlashPlayerTrust/dofus-local.cfg`
  contient le chemin absolu de `client/`.
- Cartes noires en jeu : la `mapData` en base ne correspond pas au fichier client → problème de conversion
  (voir `.claude/rules/conversion-donnees.md`), pas du client.

## Bugs du client 1.29.1 corrigés par patch (29/11/2026, validés en jeu par l'humain)

Noms et chat : appliqués par `scripts/configure-client.sh` (idempotent, sauvegarde `*.orig` à côté du fichier). Tous :
`make patch-client` (flags de `mods/client/mods.env`, à partir des originaux de `build/client-orig/`).
Après une réinstallation du client : relancer `./scripts/configure-client.sh`. Contrôle : `--check`.

| Symptôme | Cause (code client) | Patch |
|---|---|---|
| Noms de monstres « undefined » | `DofusLoader#updateNextXtra` : `if (!(_aXtraList.length > 0 && cur[2])) continue;` saute toujours le **dernier** fichier. En local la liste = `for (k in VERSIONS.fr)` de `data/lang/versions.swf` (ordre inverse d'insertion) → `monsters` jamais chargé | `patch-client-lang-versions.py` : entrée factice `zzLastSkipped` énumérée en dernier |
| Chat qui remonte tout en haut à chaque message | `ank.gapi.controls.ChatArea#setTextFieldProperties` réécrit tout l'historique ; Flash Player 32 remet `scroll` à 1 avant le test « lecteur près du bas » d'`addScrollBar` | `patch-client-chat-scroll.py` : sauve/restaure `scroll` autour de la réécriture, dans `loader.swf` **et** `modules/core.swf` |
| Monstre affiché en plusieurs exemplaires (copies figées à 260-540 px) | 6 sprites d'origine (1089 Marmiton, 1460, 1507, 1632 Tentacules, 9001, 9077) ont des instances oubliées sur leur scène principale ; le serveur n'y est pour rien | `patch-client-sprite-ghosts.py` (`FIX_SPRITE_GHOSTS`), aussi dans `clips.fps-orig/`, **avant** le 60 FPS |
| « Chargement de la carte… » bloqué ~40 s | Araknemu envoie `GDM` **puis** `GA;2` (`ChangeMap#start`, l'officiel fait l'inverse) : sur une carte construite en moins de 50 ms, le message (`CenterTextMap`, timer 40 s) s'ouvre après `DofusBattlefield#onMapLoaded`, seul à le retirer | `MOD_MAP_LOADING_FIX` (`15-map-loading.as`) : pas de message si `gfx.isMapBuild` |
| ASNaN / mauvais personnage à la sélection | Code « DCS » de `ChooseCharacterSprite` : id envoyé = `id + parseInt(reverse(ticket),16) % (2*serverId+1)` | Côté **serveur** : `TokenService` (ticket = 30 lettres + `[g-z]0`, `TokenServiceTest`). Les scripts protocole ne font pas cette transformation : ils ne voient pas ce bug |

Leçons :
- **Vider le cache Flash ne corrige aucun de ces bugs** (on l'a cru pour les noms « undefined » : faux).
  Avant d'accuser le cache, comparer les clés de `ANKXTRASO.sol` (`VERSIONS`) aux fichiers de `versions.swf` :
  un fichier absent des VERSIONS = jamais chargé (bug de chargement), pas un cache périmé.
- Cache de langue Flash : `#SharedObjects/*/localhost/ANKLANGSO.sol` et `ANKXTRASO*.sol` (un SO par clé de
  données : `M`, `MR`, `MSR` pour les monstres…). `scripts/start-client.sh` les vide à chaque lancement
  (client fermé ; `KEEP_FLASH_CACHE=1` pour garder) : inoffensif, mais pas un correctif. Un cache vide (ex.
  `ANKXTRASO_M.sol` de 45 octets) avec des VERSIONS à jour n'est jamais rechargé : le vider (geste de l'humain, client fermé,
  puis accepter le stockage local illimité si demandé). Le cache est commun à tous les jeux : il faut le vider en changeant de jeu.
- Raccourcis perso du client : SO `undefinedSHARED_OBJECT_SHORTCUTS` (login inconnu à l'init du KeyManager) ; l'humain a
  `NEXTTURN` = Espace et `SH0..SH4` = ` 1 2 3 4.
- Un écran du client qui affiche un sort/objet ne prouve pas que le serveur le connaît : le grimoire montre tous
  les sorts de la classe (« Invocation de Dopeul <classe> » = sort `1900 + id de classe`, ex. Sacrieur 1911, à donner explicitement →
  sinon `Im1169` « vous ne le possédez pas » au lancement).

## Méthode pour un bug côté client (sans lancer Flash)

1. Prouver que le serveur est correct (`network-debug.log`, scripts protocole). Sinon ce n'est pas le client.
2. Trouver la classe : `python3 -I scripts/as2-dis.py client/loader.swf --find <nom>` (chercher aussi dans
   `client/modules/core.swf` ; une classe définie dans les deux → celle de `loader.swf` gagne, patcher les deux).
   Le nom de la classe est dans ExportAssets, son code est le DoInitAction suivant.
3. Lister/désassembler : `as2-dis.py <swf> <Classe>` puis `as2-dis.py <swf> <Classe> <méthode>`.
4. Patch = script versionné idempotent `scripts/patch-client-*.py` (marqueur, sauvegarde `.orig`), appelé par
   `configure-client.sh`. Insertion de bytecode : réutiliser `insert_code()` de `scripts/swf.py`
   (recalcule If/Jump, tailles DefineFunction2, longueur du tag et de l'en-tête SWF). Vérifier sur une **copie**
   que chaque saut/fin de fonction pointe la même instruction qu'avant, puis demander le test en jeu.
5. Les fichiers SWF peuvent être patchés pendant que Flash tourne : pris en compte au prochain lancement.

## Mods client (AS2 injecté, `make patch-client` / `make unpatch-client`)

- Code des mods = AS2 lisible dans `mods/client/as2/`, compilé par ffdec ; installation au runtime via le hook
  `DofusLoader.initCore` (`00-core.as`). Préférer le monkey-patching de prototypes au patch de bytecode.
- Un mod doit être neutre quand son flag est à 0 et ne jamais casser le client s'il lève (try/catch du noyau).
- Combat : le `GKK<id>` part du `sequencer` du joueur (`aks.GameActions.onActionsFinish` → `actionAck`)
  une fois les actions précédentes terminées : tout raccourci d'animation doit appeler le callback de fin.
- En-tête des SWF : deux scripts seulement y touchent, `patch-client-framerate.py` (cadence, `MOD_FPS60`) et
  `patch-client-stage.py` (largeur du RECT, `MOD_WIDESCREEN`). Un mod AS2 n'y touche jamais.
- `patch-client.sh` repart toujours de `build/client-orig/` : remplie depuis `*.orig` ou le fichier en place seulement si le
  SHA-256 = `mods/client/originals.sha256`, jamais écrasée. Tous les `MOD_*` à 0 → client « correctifs seuls ».
- `_global.API` n'existe qu'après `initCore` (file de DofusCore) : ne le lire qu'à l'usage. Ne pas fermer (closure) sur des
  variables locales en AS2 compilé par ffdec : passer par `_global.LDDF`.
- `var x = undefined;` est compilé par ffdec en simple déclaration (`DefineLocal2`) : dans une boucle, `x` garde la valeur du tour
  précédent. Écrire `var x = null;` (`null == undefined` en AS2). `as2-run.js` (JS) ne reproduit pas ce piège.
- Ne pas nommer une variable `ge`, `gt`, `le`, `lt`, `eq`, `ne`, `and`, `or`, `not`, `add` (opérateurs AS1) : ffdec compile en `eval`/`set`.
- GKK : la fin d'une animation n'a pas d'identifiant (`GAC.applyEnd` / `MovieClip.end` -> `seq.onActionEnd()`) ; écourter une
  attente impose d'absorber la fin tardive (`21-fight-fast-anim.as`). Le serveur termine une action au GKK ou à sa durée.
- Le `GTM` vide les files d'actions du client (`Game#onTurnMiddle` → `clearAllNextActions`) : lignes de dégâts perdues et
  déplacement qui glisse au-delà de sa case si le tour s'enchaîne trop vite. Protégé des deux côtés : `MOD_FIGHT_TURN_SAFE`
  (`22-fight-turn-safe.as`, tampon du chat vidé à chaque `GTF/GTM/GTS`) et attente serveur (`serveur-java.md`, « Tours de combat »).
- File d'actions (`26-fight-queue.as`) : `Pathfinding.pathFind` renvoie un chemin **sans** la case de départ (longueur = PM). Un `GA;0`
  (refus du serveur) libère le client natif (`onActions` finit par `GameActionsManager.end`, vérifié avec son vrai code), mais la file doit être vidée. Une doublure de test doit copier la longueur du chemin.
- **Lanceur `jeu.swf`** : retiré le 15/12/2026 (icônes décalées, sorts grisés), remis le 23/12 une fois la cause mesurée. Dedans, un clip
  rempli par `MovieClipLoader.loadClip` perd `getBounds`, `localToGlobal` et `Color` (pas avec `loadMovie`), et `hitTest(x, y)` lit le repère de
  la fenêtre au lieu de `_root`. `00-core.as` répare les deux pour tout le client ; contrôle sur les trois systèmes : `en-ligne.yml`.
  `loadMovie` retrouve un clip par son chemin : deux clips de même nom (`ServersManager`, un par carte) = seul le premier se remplit, d'où le
  renommage. Après toute modification de ce bloc : `test-launcher.py sonde-swf` (la sonde contient ce code compilé), puis relancer `en-ligne.yml`.
  **Un clic droit sur un bouton AS2** (clip avec `onRelease`, donc toute case de sort) n'envoie aucun événement à l'AS3 et ouvre le menu (mesuré le
  23/12, Mac et Linux) : `27-self-cast.as` fait passer `Loader.mouseChildren` à faux tant que la souris est sur une case de sort et rejoue ses gestes.
  Une sonde de clic doit viser un vrai bouton, dans un fichier de version 8 comme `core.swf`, jamais une zone vide.
  Clic droit sans menu : le jeu est ouvert par `jeu.swf` (AS3, `patch-client-rightclick.py`, prouvé par la sonde `scripts/test-data/sonde.as` sur
  Linux, Windows et Mac). Dedans, le jeu n'est plus `_level0` : `00-core.as` recrée le nom (`_global._level0`) et la file de
  `QueueEmbedMovieClip`, créée avant les mods ; `instance1`/`instance2` rendent justes les chemins relus par eval (`Selection.getFocus`). Clavier, souris, `Stage`, `fscommand("quit")`
  et sauvegardes (`SharedObject`, même dossier qu'avant malgré `?rc=` dans l'adresse) marchent comme avant.
- Un clip qui a eu un `onRelease` continue d'arrêter la souris après `delete` (rien ne se déclenche, dessous non plus) : `INTERACTION_SPRITE_NONE`
  ne rend donc pas les cases cliquables. Pour laisser passer : `hitArea` = clip vide, même posé sur le prototype ; `delete` rétablit (`28-cell-aim.as`, sonde `visee.as`).
- Repère des clips `OverHead` / `Points` = celui de `gfx.container` (échelle = zoom de la carte), pas celui de la fenêtre.
- Prix, sorts, plages de jets, textes d'objets : le client affiche **ses** données de langue, pas celles du serveur. Toute valeur
  changée côté serveur a son pendant client (`MOD_SITE_SPELLS`, `MOD_ITEM_RANGES`, `MOD_RESOURCE_SELL_PRICE`, `ft.IP`).
- Fichiers générés : `60-site-spells.as` (`gen-site-spells-as.py`), `58-item-ranges-data-NN.as` (`gen-item-ranges-as.py`, depuis le seed).
- Écran large (`MOD_WIDESCREEN`) : scène `noScale`, `_root` mis à l'échelle (hauteur remplie) et décalé de la largeur
  de colonne restante (variable selon la fenêtre) ; tout code natif qui place un clip dans `_root` avec `localToGlobal`
  sans `globalToLocal` est décalé (corrigé : ComboBox ; restent : `Gapi#showFixedTooltip`, `TipsManager#point*`). Mais
  `hitTest(_root._xmouse, _root._ymouse, true)` (carte du monde, minimap) est juste (dans le lanceur, `00-core.as` convertit déjà) : ne pas le convertir ailleurs ; un élément ajouté
  dans la colonne de gauche a des x négatifs dans le repère du bandeau. Le clip `MASK` du cœur couvre tout ce qui
  sort de 0-742 : le mod masque sa partie gauche.

## Images Full HD (`MOD_FULL_HD`, `scripts/patch-client-hd.py`)

- Décors = images à 1 pixel par pixel de la scène 742 x 556 ; sprites, interface et textes = vectoriel (déjà nets).
- Doubler une image oblige à diviser par 2 l'échelle de **tous** ses remplissages, y compris ceux des tableaux de styles déclarés au
  milieu d'un tracé (sinon plantes 2 fois trop grosses et coupées).
- Sols `g*.swf` : couleurs prolongées dans le vide, moyenne d'origine gardée et transparence non refaite par l'IA, sinon un
  quadrillage apparaît entre les cases (eau, glace).
- Passe avant `patch-client-framerate.py` et traite aussi `clips.fps-orig/` ; un fichier de sprite changé relance le re-timing (~10 min).
- Le cache `build/hd-cache/` dépend du code du script : le modifier recalcule tout (~10 min).

## 60 FPS (`MOD_FPS60`, `scripts/patch-client-framerate.py`)

- La cadence est celle de l'en-tête de `loader.swf` (20 d'origine). Les déplacements avancent selon le temps réel (`Sprite#basicMove`,
  pas `min(dt, 50 ms)` : à 20 FPS les images de combat de plus de 50 ms les ralentissaient, d'où `MOD_FIGHT_SLOW_MOVE` ×0,75),
  mais les timelines (sprites, sorts) et le code `onEnterFrame` (chiffres de dégâts `ank.battlefield.mc.Points`, option
  `--points`) vont ×3 : d'où le re-timing. Gfx de carte et interface sont laissés tels quels (plus rapides).
- `SPRITE_INTERPOLATE=*` : images intermédiaires calculées pour tous les sprites (avant le 14/12/2026 : les 12 classes seulement). Les
  remplacements de dessin ne sont pas interpolables (coup reçu). `gotoAndStop(_totalframes)` et les étiquettes restent valables après
  re-timing (pas d'interpolation de bouclage dans ces fichiers) ; seul `1058` (numéro d'image) et 32 sorts ne sont pas re-timés.
- Originaux dans `clips.fps-orig/`. Re-timing (~10 min par client) sauté si `clips.fps-orig/clips_{sprites,auras,spells}.stamp` correspond (code
  du script et de `swf.py` + réglages + nom/taille des fichiers) ; supprimer le tampon pour forcer, `--restore` l'efface.
  `make unpatch-client` restaure aussi les animations.
- Déplacements : `basicMove` est appelé par `ank.utils.CyclicTimer`, minuterie de 40 ms d'origine (25 pas par seconde) ;
  `MOD_SMOOTH_MOVE` (`23-smooth-move.as`) l'appelle à chaque image.
- Auras (`clips/auras/1.swf` niveau 100, `2.swf` niveau 200) : re-timées aussi. Le serveur envoie le numéro (champ 14 de `GM`,
  `PlayerSprite`) ; le client ne les montre que de face, à l'arrêt (`staticF`, direction 2), hors combat, option « Aura » cochée.
- Mesurer la fluidité image par image, sans client : `python3 scripts/measure-smoothness.py` (numpy, sans `-I` ; usage en tête ;
  60 = fluide, 20 = cadence d'origine). Médianes classes / monstres : course 58 / 57, attaque 42 / 48, coup reçu 26 / 32, mort 48 / 51.
  La note ignore la vitesse : un sprite non re-timé paraît fluide parce qu'il joue 3 fois trop vite.
- Mesurer les vrais FPS : `/console` puis `/fps` en jeu (`MOD_DEBUG_CONSOLE`).

## Téléportation par la carte (native, compte maître de jeu)
Maj + double-clic (le double-clic seul = voyage à pied, `MOD_TRAVEL`) : `MapExplorer` envoie `BaMx,y`, Araknemu `GoToGeolocation`, si `PERMISSIONS` est non nul (`reset-db.sh` le met à 1 pour `test`, sinon `make gm`).
