#!/usr/bin/env bash
# Installe Real-ESRGAN (upscaling par IA, version figée) dans tools/realesrgan/ (non versionné).
# Utilisé UNIQUEMENT par scripts/patch-client-hd.py pour préparer les images Full HD ; le jeu n'en a pas besoin.
# Idempotent : ne retélécharge rien si l'archive attendue a déjà été installée.
set -euo pipefail
source "$(dirname "$0")/env.sh"

ZIP_SHA256="e0ad05580abfeb25f8d8fb55aaf7bedf552c375b5b4d9bd3c8d59764d2cc333a"
DEST="$ROOT/tools/realesrgan"
URL="https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.5.0/realesrgan-ncnn-vulkan-20220424-macos.zip"

if [[ -x "$DEST/realesrgan-ncnn-vulkan" ]]; then echo "Real-ESRGAN déjà installé : $DEST"; exit 0; fi
mkdir -p "$DEST"
zip="$DEST/download.zip"
curl -fsSL -o "$zip" "$URL"
got="$(shasum -a 256 "$zip" | awk '{print $1}')"
[[ "$got" == "$ZIP_SHA256" ]] || { rm -f "$zip"; echo "ERREUR : SHA-256 inattendu ($got)" >&2; exit 1; }
unzip -q -o "$zip" -d "$DEST"
rm -f "$zip"
chmod +x "$DEST/realesrgan-ncnn-vulkan"
echo "Real-ESRGAN installé : $DEST"
