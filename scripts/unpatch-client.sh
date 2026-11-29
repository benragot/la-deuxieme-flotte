#!/usr/bin/env bash
# Restaure les SWF d'origine du client (SHA-256 de mods/client/originals.sha256), mods ET correctifs retirés.
# Pour garder seulement les correctifs : MOD_POC_BADGE=0 ... make patch-client (ou mettre les MOD_* à 0).
set -euo pipefail
source "$(dirname "$0")/env.sh"
source "$ROOT/scripts/client-files.sh"

ensure_backup
restore_originals

fail=0
while read -r hash rel; do
    if [[ "$(sha256 "$CLIENT_DIR/$rel")" == "$hash" ]]; then echo "  $rel : original (SHA-256 OK)"
    else echo "  $rel : DIFFÉRENT de l'original" >&2; fail=1; fi
done < <(originals)
[[ $fail == 0 ]] && echo "Client restauré à l'identique."
flash_warning
exit $fail
