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
LOADER="${CLIENT_DIR:-$ROOT/client}/loader.swf"   # client de la flavor active
LAST_FLAVOR_FILE="$ROOT/build/last-client-flavor"
SO_DIR="$HOME/Library/Preferences/Macromedia/Flash Player/#SharedObjects"

[[ -d "$APP" ]] || { echo "ERREUR: $APP absent (voir scripts/install-flash.sh)" >&2; exit 1; }
[[ -f "$LOADER" ]] || { echo "ERREUR: $LOADER absent (client non installé ; pour un autre jeu que dofus : make flavor-client)" >&2; exit 1; }

# Le cache de langue est commun à tous les clients locaux : changer de jeu impose de le vider.
if [[ "$(cat "$LAST_FLAVOR_FILE" 2>/dev/null)" != "$FLAVOR" ]]; then KEEP_FLASH_CACHE=0; fi

if [[ "${KEEP_FLASH_CACHE:-0}" != "1" && -d "$SO_DIR" ]]; then
    if pgrep -x "Flash Player" >/dev/null; then
        echo "Client déjà ouvert : cache de langue conservé (ferme-le avec Cmd+Q pour le vider)."
    else
        # Uniquement */localhost/ANKLANGSO.sol et */localhost/ANKXTRASO*.sol (pas les sauvegardes backup-*).
        count=$(find "$SO_DIR" -mindepth 3 -maxdepth 3 -path '*/localhost/*' \
            \( -name 'ANKLANGSO.sol' -o -name 'ANKXTRASO*.sol' \) -type f -print -delete | wc -l | tr -d ' ')
        echo "Cache de langue Flash vidé ($count fichiers) : premier chargement plus long."
    fi
fi

mkdir -p "$(dirname "$LAST_FLAVOR_FILE")"; echo "$FLAVOR" > "$LAST_FLAVOR_FILE"
echo "Jeu : $FLAVOR_TITLE"
# jeu.swf (patch-client-rightclick.py) ouvre loader.swf sans le menu du clic droit
GAME="$(dirname "$LOADER")/jeu.swf"; [[ -f "$GAME" ]] || GAME="$LOADER"
open -a "$APP" "$GAME"
