#!/usr/bin/env bash
# Installe JPEXS Free Flash Decompiler (ffdec) en version figée dans tools/ffdec/ (non versionné).
# Utilisé UNIQUEMENT comme compilateur AS2 en ligne de commande par scripts/patch-client-mods.py.
# Idempotent : ne retélécharge rien si le JAR attendu est déjà présent.
set -euo pipefail
source "$(dirname "$0")/env.sh"

VERSION="26.5.0"
JAR_SHA256="4aa43d8c486c3587a1358128e2b1d1ff1560a164507aabe1bcd044f82cfb4ed1"  # ffdec-cli.jar
DEST="$ROOT/tools/ffdec"
URL="https://github.com/jindrapetrik/jpexs-decompiler/releases/download/version${VERSION}/ffdec_${VERSION}.zip"

if [[ -f "$DEST/ffdec-cli.jar" && "$(shasum -a 256 "$DEST/ffdec-cli.jar" | awk '{print $1}')" == "$JAR_SHA256" ]]; then
    echo "ffdec $VERSION déjà installé : $DEST"
    exit 0
fi

mkdir -p "$DEST"
zip="$ROOT/tools/ffdec_${VERSION}.zip"
curl -fsSL -o "$zip" "$URL"
unzip -q -o "$zip" -d "$DEST"
rm -f "$zip"
got="$(shasum -a 256 "$DEST/ffdec-cli.jar" | awk '{print $1}')"
if [[ "$got" != "$JAR_SHA256" ]]; then
    echo "ERREUR : SHA-256 inattendu pour ffdec-cli.jar ($got)" >&2
    exit 1
fi
"$JAVA_HOME/bin/java" -jar "$DEST/ffdec-cli.jar" -help 2>/dev/null | head -1
echo "ffdec $VERSION installé : $DEST"
