#!/usr/bin/env bash
# Prépare le client du jeu actif (flavor) : make flavor-client.
#   - flavor dont le client est client/ (« dofus ») : configure-client.sh + patch-client.sh, rien d'autre ;
#   - autre flavor : clone APFS instantané de client/ (cp -c : aucune place disque tant que rien ne change)
#     vers CLIENT_DIR si absent, puis configure-client.sh + patch-client.sh sur ce clone.
# Idempotent. Ne lance jamais le client. Le clone existant n'est jamais écrasé : pour repartir de zéro,
# supprimer son dossier à la main (client fermé) puis relancer.
# Variables : FLAVOR, BASE_CLIENT (client source, défaut client/), CLIENT_BACKUP_DIR, FFDEC_JAR, TRUST_FILE.
set -euo pipefail
source "$(dirname "$0")/env.sh"

BASE_CLIENT="${BASE_CLIENT:-$ROOT/client}"
[[ -n "${CLIENT_DIR:-}" ]] || { echo "ERREUR : CLIENT_DIR absent de flavors/$FLAVOR/flavor.env" >&2; exit 1; }
echo "==> Jeu $FLAVOR ($FLAVOR_TITLE) : client $CLIENT_DIR"
[[ -f "$BASE_CLIENT/loader.swf" || -f "$CLIENT_DIR/loader.swf" ]] || {
    echo "ERREUR : client source introuvable : $BASE_CLIENT (lancer depuis le dossier du projet, où se trouve client/)" >&2; exit 1; }

if [[ "$(cd "$BASE_CLIENT" 2>/dev/null && pwd -P)" != "$(cd "$CLIENT_DIR" 2>/dev/null && pwd -P)" ]]; then
    if [[ -f "$CLIENT_DIR/loader.swf" ]]; then
        echo "Clone déjà présent (conservé)."
    else
        [[ -f "$BASE_CLIENT/loader.swf" ]] || { echo "ERREUR : client source introuvable : $BASE_CLIENT" >&2; exit 1; }
        [[ ! -e "$CLIENT_DIR" ]] || { echo "ERREUR : $CLIENT_DIR existe sans loader.swf : le vider à la main d'abord" >&2; exit 1; }
        mkdir -p "$(dirname "$CLIENT_DIR")"
        echo "Clone APFS : $BASE_CLIENT -> $CLIENT_DIR"
        # Chemin réel : si client/ est un lien (worktree), cp -R copierait le lien, et les mods de ce jeu
        # seraient appliqués au client de « dofus » (arrivé le 12/12)
        cp -cR "$(cd "$BASE_CLIENT" && pwd -P)" "$CLIENT_DIR"
    fi
    if [[ -L "$CLIENT_DIR" || "$(cd "$BASE_CLIENT" 2>/dev/null && pwd -P)" == "$(cd "$CLIENT_DIR" && pwd -P)" ]]; then
        echo "ERREUR : $CLIENT_DIR est un lien, pas une copie : le supprimer puis relancer" >&2; exit 1; fi
fi

export CLIENT_DIR
"$ROOT/scripts/configure-client.sh"
"$ROOT/scripts/patch-client.sh"
echo "OK : client du jeu $FLAVOR prêt ($CLIENT_DIR)"
