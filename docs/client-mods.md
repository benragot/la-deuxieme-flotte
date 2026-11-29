# Mods du client Flash 1.29.1.2

Mods de confort pour le client Dofus 1.29.1.2, appliqués par script et entièrement réversibles.
Aucun SWF ni code décompilé n'est versionné : seuls les sources AS2 (`mods/client/as2/`), la configuration
(`mods/client/mods.env`) et les scripts le sont.

## Commandes

| Commande | Effet |
|---|---|
| `make install-ffdec` | installe JPEXS ffdec 26.5.0 dans `tools/ffdec/` (compilateur AS2, SHA-256 vérifié) |
| `make patch-client` | repart des SWF d'origine (`build/client-orig/`), applique les correctifs `FIX_*` puis les mods `MOD_*` ; rejouable |
| `make unpatch-client` | remet les 3 SWF d'origine (SHA-256 de `mods/client/originals.sha256` vérifiés) |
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
| `MOD_POC_BADGE` | 1 | petit texte gris « [Modded] LDDF … » en haut à gauche (liste des mods actifs) |
| `MOD_FIGHT_FAST_MOVE` / `FIGHT_MOVE_SPEED` | 1 / 3 | déplacements ×N **en combat seulement** (1 à 5) ; poussées inchangées |
| `MOD_FIGHT_FAST_ANIM` / `FIGHT_ANIM_MAX_MS` | 1 / 400 | la file d'actions de combat n'attend pas plus de N ms par animation (sort, attaque, mort) |
| `MOD_TACTICAL` / `TACTICAL_AUTO` | 1 / 1 | damier neutre + décors masqués en combat ; `TACTICAL_AUTO=0` : seulement via la touche |
| `MOD_FAST_RESULT` / `FIGHT_RESULT_AUTOCLOSE_S` | 1 / 0 | Entrée/Espace ferment l'écran de fin de combat ; fermeture auto après N s (0 = jamais) |
| `MOD_KEYS` | 1 | raccourcis ci-dessous |

## Touches (inactives quand un champ texte a le focus : chat, login, recherche, popups)

| Touche (code) | Flag | Action |
|---|---|---|
| Espace (32) | `KEY_END_TURN` | combat : fin de tour si c'est mon tour ; placement : Prêt / Pas prêt. Hors combat : comportement natif |
| T (84) | `KEY_TACTICAL` | active / désactive le mode tactique (message dans le chat) |
| X (88) | `KEY_CREATURE` | mode créature forcé / automatique (hors combat) |
| Entrée, Espace | `MOD_FAST_RESULT` | ferment l'écran de fin de combat |
| Échap | natif | ferme aussi l'écran de fin de combat |
| Ctrl+Fin | natif | fin de tour (raccourci d'origine, conservé) |

Une touche déjà liée à un raccourci natif sans modificateur (y compris un raccourci personnalisé) reste au client
(sauf Espace en combat). Codes = `Key.getCode()` (ex. F1 = 112, F2 = 113).

## Fonctionnement technique

1. `scripts/patch-client-mods.py` concatène les fichiers `as2/*.as` activés (1re ligne `// @always` ou
   `// @flag MOD_X`) après un prélude `_global.LDDF_CFG = {…}` (toutes les valeurs de `mods.env`), les compile
   avec `ffdec -importScript` dans un SWF minimal, puis insère le DoAction obtenu dans `loader.swf` juste avant
   `dofus.DofusLoader.main(this)`. Aucun bytecode existant n'est modifié et le FPS (20) reste inchangé.
2. `00-core.as` emballe `DofusLoader.prototype.initCore` : une fois `core.swf` chargé, chaque mod s'installe
   (monkey-patching de prototypes) dans un try/catch ; le journal est dans `_global.LDDF.log`.
3. Points d'accroche :
   - déplacement : `ank.battlefield.mc.Sprite.moveToCell` (tables `WALK/RUN/MOUNT_SPEEDS` ×N pendant l'appel) ;
   - animations : `ank.utils.Timer.setTimer` (délai « sequencer » plafonné pour `setAnim`, `setSpriteAnim`,
     `addEffect`), `Sequencer.onActionTimeOut`, `MovieClip.prototype.end`, `GlobalSpriteHandler.applyEnd` ;
   - mode tactique : calques d'`ExternalContainer` (sol/Object1/tuiles Object2 masqués, damier à la profondeur 250),
     ticker par frame qui restaure tout en sortie de combat ou au changement de carte ;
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
make unpatch-client     # SWF d'origine, SHA-256 vérifiés (retire aussi les correctifs FIX_*)
```

Garder seulement les correctifs : mettre tous les `MOD_*` à 0 puis `make patch-client` (résultat identique octet pour
octet au client « correctifs seuls »). En dernier recours : copier à la main `build/client-orig/*` dans `client/`.
