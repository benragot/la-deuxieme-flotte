#!/usr/bin/env bash
# Prépare le zip du jeu à donner aux amis (Windows, Mac, Linux), réglé sur le serveur en ligne. Guide : docs/en-ligne.md
#   ./scripts/package-client.sh 203.0.113.7      -> build/<jeu>-client.zip
# Travaille sur une copie du client : celui de ce Mac reste réglé sur le serveur local. Jeu : le jeu actif, ou FLAVOR=<jeu>.
# Le zip contient le client d'Ankama : le donner de la main à la main, ne jamais le publier.
set -euo pipefail
source "$(dirname "$0")/env.sh"
HOST="${1:-}"; [[ "$HOST" =~ ^[A-Za-z0-9.-]+$ ]] || { sed -n '2,6p' "$0"; exit 2; }
[[ -f "$CLIENT_DIR/loader.swf" ]] || { echo "Client absent : $CLIENT_DIR (make flavor-client)" >&2; exit 1; }
OUT="${OUT:-$ROOT/build/$FLAVOR-client.zip}"; mkdir -p "$(dirname "$OUT")"
NAME="$(tr -c 'A-Za-z0-9\n' '-' <<<"$FLAVOR_TITLE" | sed 's/[^A-Za-z0-9]*$//')"
STAGE="$(mktemp -d "$(dirname "$OUT")/package.XXXXXX")"; trap 'rm -rf "$STAGE"' EXIT
mkdir "$STAGE/$NAME"
cp -cR "$(cd "$CLIENT_DIR" && pwd -P)" "$STAGE/$NAME/client"
export CLIENT_DIR="$STAGE/$NAME/client"
echo "==> Réglage sur $HOST et mods à jour"
AUTH_IP="$HOST" TRUST_FILE="$STAGE/trust.cfg" "$ROOT/scripts/configure-client.sh" >/dev/null
"$ROOT/scripts/patch-client.sh" >/dev/null
sed -i '' "s/<connserver name=\"Local\"/<connserver name=\"$NAME\"/" "$CLIENT_DIR/config.xml"
cp "$ROOT"/mods/client/launcher/* "$STAGE/$NAME/"
project_version > "$STAGE/$NAME/VERSION.txt"   # à comparer à CHANGELOG.md : zip à refaire ou non
echo "==> Compression"
rm -f "$OUT"
# Sans les sauvegardes des correctifs ni les anciens lanceurs d'origine, qui n'utilisent pas le bon lecteur
(cd "$STAGE" && COPYFILE_DISABLE=1 zip -qrX "$OUT" "$NAME" -x '*/clips.fps-orig/*' '*/clips.hd-orig/*' '*.orig' '*.bak' '*/.DS_Store' \
    "$NAME/client/Dofus" "$NAME/client/Dofus.exe" "$NAME/client/dofus.dll" "$NAME/client/Dofus.html")
echo "OK : $OUT, version $(project_version) ($(du -h "$OUT" | cut -f1 | tr -d ' ')), à donner à chaque joueur avec son compte"
