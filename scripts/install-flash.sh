#!/usr/bin/env bash
# Installe Flash Player Projector 32.0.0.403 dans tools/Flash Player.app.
# À exécuter manuellement par l'humain (téléchargement d'un binaire tiers + retrait de la quarantaine).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
APP="$ROOT/tools/Flash Player.app"
URL="${FLASH_DMG_URL:-https://github.com/ntkernel/flash/releases/download/32.0.0.403/flashplayer_32_sa.dmg}"
TMP="$(mktemp -d)"
DMG="$TMP/flashplayer_32_sa.dmg"

if [[ -d "$APP" ]]; then
    echo "Déjà installé : $APP"
    exit 0
fi

mkdir -p "$ROOT/tools"
curl -fL --proto '=https' -o "$DMG" "$URL"
echo "SHA-256 du dmg : $(shasum -a 256 "$DMG" | cut -d' ' -f1)"

MNT="$(hdiutil attach "$DMG" -nobrowse -readonly | awk -F'\t' '/\/Volumes\//{print $NF}' | tail -1)"
trap 'hdiutil detach "$MNT" -quiet || true; rm -rf "$TMP"' EXIT
SRC="$(find "$MNT" -maxdepth 2 -name 'Flash Player*.app' | head -1)"
[[ -n "$SRC" ]] || { echo "ERREUR: Flash Player.app introuvable dans le dmg" >&2; exit 1; }

cp -R "$SRC" "$APP"
xattr -dr com.apple.quarantine "$APP" || true
test -x "$APP/Contents/MacOS/Flash Player"
echo "OK : $APP"
