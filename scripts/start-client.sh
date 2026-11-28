#!/usr/bin/env bash
# Lance le client Dofus 1.29.1 local. À EXÉCUTER MANUELLEMENT PAR L'HUMAIN UNIQUEMENT.
# (Les agents ne doivent jamais lancer ce script.)
#
# Avant le lancement, vide le cache de langue Flash (ANKLANGSO.sol, ANKXTRASO*.sol) : ce n'est
# qu'une copie de client/data/lang, reconstruite par le client au démarrage. Un cache périmé ou
# réécrit pendant un plantage donne des textes « undefined » ou un écran de sélection cassé.
# Options, raccourcis et affichages par personnage (autres .sol) sont conservés.
# KEEP_FLASH_CACHE=1 ./scripts/start-client.sh   -> garde le cache.
set -euo pipefail
source "$(dirname "$0")/env.sh"

APP="$ROOT/tools/Flash Player.app"
LOADER="$ROOT/client/loader.swf"
SO_DIR="$HOME/Library/Preferences/Macromedia/Flash Player/#SharedObjects"

[[ -d "$APP" ]] || { echo "ERREUR: $APP absent (voir scripts/install-flash.sh)" >&2; exit 1; }
[[ -f "$LOADER" ]] || { echo "ERREUR: $LOADER absent (client 1.29.1 non installé)" >&2; exit 1; }

if [[ "${KEEP_FLASH_CACHE:-0}" != "1" && -d "$SO_DIR" ]]; then
    if pgrep -f "Flash Player.app/Contents/MacOS/Flash Player" >/dev/null; then
        echo "Client déjà ouvert : cache de langue conservé (ferme-le avec Cmd+Q pour le vider)."
    else
        # Uniquement */localhost/ANKLANGSO.sol et */localhost/ANKXTRASO*.sol (pas les sauvegardes backup-*).
        count=$(find "$SO_DIR" -mindepth 3 -maxdepth 3 -path '*/localhost/*' \
            \( -name 'ANKLANGSO.sol' -o -name 'ANKXTRASO*.sol' \) -type f -print -delete | wc -l | tr -d ' ')
        echo "Cache de langue Flash vidé ($count fichiers) : premier chargement plus long."
    fi
fi

open -a "$APP" "$LOADER"
