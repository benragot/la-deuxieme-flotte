#!/usr/bin/env bash
# Lance le client Dofus 1.29.1 local. À EXÉCUTER MANUELLEMENT PAR L'HUMAIN UNIQUEMENT.
# (Les agents ne doivent jamais lancer ce script.)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/tools/Flash Player.app"
LOADER="$ROOT/client/loader.swf"

[[ -d "$APP" ]] || { echo "ERREUR: $APP absent (voir scripts/install-flash.sh)" >&2; exit 1; }
[[ -f "$LOADER" ]] || { echo "ERREUR: $LOADER absent (client 1.29.1 non installé)" >&2; exit 1; }

open -a "$APP" "$LOADER"
