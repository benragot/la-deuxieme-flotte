---
paths:
  - "scripts/configure-client.sh"
  - "scripts/start-client.sh"
  - "scripts/install-flash.sh"
  - "scripts/patch-client-*.py"
  - "scripts/as2-dis.py"
  - "client/**"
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

Tous appliqués par `scripts/configure-client.sh` (idempotents, sauvegarde `*.orig` à côté du fichier) et par
`make patch-client` (flags `FIX_*` de `mods/client/mods.env`, à partir des originaux de `build/client-orig/`).
Après une réinstallation du client : relancer `./scripts/configure-client.sh`. Contrôle : `--check`.

| Symptôme | Cause (code client) | Patch |
|---|---|---|
| Noms de monstres « undefined » | `DofusLoader#updateNextXtra` : `if (!(_aXtraList.length > 0 && cur[2])) continue;` saute toujours le **dernier** fichier. En local la liste = `for (k in VERSIONS.fr)` de `data/lang/versions.swf` (ordre inverse d'insertion) → `monsters` jamais chargé | `patch-client-lang-versions.py` : entrée factice `zzLastSkipped` énumérée en dernier |
| Chat qui remonte tout en haut à chaque message | `ank.gapi.controls.ChatArea#setTextFieldProperties` réécrit tout l'historique ; Flash Player 32 remet `scroll` à 1 avant le test « lecteur près du bas » d'`addScrollBar` | `patch-client-chat-scroll.py` : sauve/restaure `scroll` autour de la réécriture, dans `loader.swf` **et** `modules/core.swf` |
| ASNaN / mauvais personnage à la sélection | Code « DCS » de `ChooseCharacterSprite` : id envoyé = `id + parseInt(reverse(ticket),16) % (2*serverId+1)` | Côté **serveur** : `TokenService` (ticket finissant par `[g-z]0`) |

Leçons :
- **Vider le cache Flash ne corrige aucun de ces bugs** (on l'a cru pour les noms « undefined » : faux).
  Avant d'accuser le cache, comparer les clés de `ANKXTRASO.sol` (`VERSIONS`) aux fichiers de `versions.swf` :
  un fichier absent des VERSIONS = jamais chargé (bug de chargement), pas un cache périmé.
- Cache de langue Flash : `#SharedObjects/*/localhost/ANKLANGSO.sol` et `ANKXTRASO*.sol` (un SO par clé de
  données : `M`, `MR`, `MSR` pour les monstres…). `scripts/start-client.sh` les vide à chaque lancement
  (client fermé ; `KEEP_FLASH_CACHE=1` pour garder) : inoffensif, mais pas un correctif.
- Un écran du client qui affiche un sort/objet ne prouve pas que le serveur le connaît : le grimoire montre tous
  les sorts de la classe (ex. Dopeul Sacrieur 1911 → `Im1169` « vous ne le possédez pas » au lancement).

## Méthode pour un bug côté client (sans lancer Flash)

1. Prouver que le serveur est correct (`network-debug.log`, scripts protocole). Sinon ce n'est pas le client.
2. Trouver la classe : `python3 -I scripts/as2-dis.py client/loader.swf --find <nom>` (chercher aussi dans
   `client/modules/core.swf` ; une classe définie dans les deux → celle de `loader.swf` gagne, patcher les deux).
3. Lister/désassembler : `as2-dis.py <swf> <Classe>` puis `as2-dis.py <swf> <Classe> <méthode>`.
4. Patch = script versionné idempotent `scripts/patch-client-*.py` (marqueur, sauvegarde `.orig`), appelé par
   `configure-client.sh`. Insertion de bytecode : réutiliser `insert_code()` de `patch-client-chat-scroll.py`
   (recalcule If/Jump, tailles DefineFunction2, longueur du tag et de l'en-tête SWF). Vérifier sur une **copie**
   que chaque saut/fin de fonction pointe la même instruction qu'avant, puis demander le test en jeu.
5. Les fichiers SWF peuvent être patchés pendant que Flash tourne : pris en compte au prochain lancement.

## Mods client (AS2 injecté, `make patch-client` / `make unpatch-client`)

- Code des mods = AS2 lisible dans `mods/client/as2/`, compilé par ffdec ; installation au runtime via le hook
  `DofusLoader.initCore` (`00-core.as`). Préférer le monkey-patching de prototypes au patch de bytecode.
- Un mod doit être neutre quand son flag est à 0 et ne jamais casser le client s'il lève (try/catch du noyau).
- Combat : le `GKK<id>` part du `sequencer` du joueur (`aks.GameActions.onActionsFinish` → `actionAck`)
  une fois les actions précédentes terminées : tout raccourci d'animation doit appeler le callback de fin.
- Ne jamais modifier le FPS du header SWF (la largeur du RECT est modifiée par `MOD_WIDESCREEN`, rien d'autre).
- Écran large (`MOD_WIDESCREEN`) : scène `noScale`, `_root` mis à l'échelle (hauteur remplie) et décalé de la largeur
  de colonne restante (variable selon la fenêtre) ; tout code natif qui place un clip dans `_root` avec `localToGlobal`
  sans `globalToLocal` est décalé (corrigé : ComboBox ; restent : `Gapi#showFixedTooltip`, `TipsManager#point*`) ; un élément ajouté
  dans la colonne de gauche a des x négatifs dans le repère du bandeau. Le clip `MASK` du cœur couvre tout ce qui
  sort de 0-742 : le mod masque sa partie gauche.
