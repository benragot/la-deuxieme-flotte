#!/usr/bin/env bash
# Applique les correctifs et mods client activés dans mods/client/mods.env.
# Repart TOUJOURS des SWF d'origine (build/client-orig/) : idempotent, rejouable à volonté.
# Ne lance jamais le client. Variables : CLIENT_DIR, CLIENT_BACKUP_DIR, FFDEC_JAR, flags de mods.env.
set -euo pipefail
source "$(dirname "$0")/env.sh"
source "$ROOT/scripts/client-files.sh"

ensure_backup
restore_originals

if flag FIX_LANG_VERSIONS; then python3 -I "$ROOT/scripts/patch-client-lang-versions.py" --client "$CLIENT_DIR"; fi
if flag FIX_CHAT_SCROLL;   then python3 -I "$ROOT/scripts/patch-client-chat-scroll.py"   --client "$CLIENT_DIR"; fi
python3 -I "$ROOT/scripts/patch-client-mods.py" --client "$CLIENT_DIR" --env "$MODS_ENV"

echo "Client patché :"
while read -r hash rel; do
    now="$(sha256 "$CLIENT_DIR/$rel")"
    if [[ "$now" == "$hash" ]]; then state="original"; else state="patché"; fi
    printf '  %-24s %s  %s\n' "$rel" "${now:0:16}" "$state"
done < <(originals)
flash_warning
