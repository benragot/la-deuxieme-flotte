#!/usr/bin/env bash
# Configure le client Dofus 1.29.1 local pour pointer vers le serveur Araknemu local.
# Idempotent : régénère toujours <client>/config.xml à partir de <client>/config.xml.bak.
# <client> = CLIENT_DIR de la flavor active (client/ pour « dofus »).
# Ne lance JAMAIS le client.
set -euo pipefail
source "$(dirname "$0")/env.sh"

CLIENT="${CLIENT_DIR:-$ROOT/client}"   # client de la flavor active (flavors/<nom>/flavor.env)
CONF="$CLIENT/config.xml"
BAK="$CLIENT/config.xml.bak"
TRUST_DIR="$HOME/Library/Preferences/Macromedia/Flash Player/#Security/FlashPlayerTrust"
TRUST_FILE="${TRUST_FILE:-$TRUST_DIR/dofus-local.cfg}"
AUTH_IP="${AUTH_IP:-127.0.0.1}"
AUTH_PORT="${AUTH_PORT:-4444}"

if [[ ! -f "$CONF" && ! -f "$BAK" ]]; then
    echo "ERREUR: $CONF introuvable. Dépose d'abord le client 1.29.1 dans client/." >&2
    exit 1
fi

# 1. Sauvegarde de l'original (une seule fois)
if [[ ! -f "$BAK" ]]; then
    cp "$CONF" "$BAK"
    echo "Sauvegarde créée : $BAK"
fi

# 2. Génération depuis la sauvegarde
python3 -I - "$BAK" "$CONF" "$AUTH_IP" "$AUTH_PORT" <<'PY'
import re, sys
src, dst, ip, port = sys.argv[1:5]
raw = open(src, "rb").read()
text = raw.decode("utf-8", errors="surrogateescape")

# Supprime tous les <connserver .../> existants (distants) et tout <server .../> racine
text = re.sub(r"[ \t]*<connserver\b[^>]*/>[ \t]*\r?\n?", "", text)
text = re.sub(r"[ \t]*<server\b[^>]*/>[ \t]*\r?\n?", "", text)

m = re.search(r"<conf\b[^>]*>", text)
if not m:
    sys.exit("ERREUR: bloc <conf> introuvable dans config.xml")
local = f'\n\t\t<connserver name="Local" ip="{ip}" port="{port}" />'
text = text[:m.end()] + local + text[m.end():]

if '<dataserver url="data/" type="local"' not in text:
    sys.exit('ERREUR: <dataserver url="data/" type="local" .../> absent de config.xml (attendu dans le client 1.29.1)')

open(dst, "wb").write(text.encode("utf-8", errors="surrogateescape"))
PY

# 3. Validation XML
xmllint --noout "$CONF"
echo "config.xml valide : connserver Local -> $AUTH_IP:$AUTH_PORT"

# 4. FlashPlayerTrust
mkdir -p "$TRUST_DIR"
# Une ligne par client (un par flavor) : on ajoute, sans retirer les autres.
if ! grep -qxF "$CLIENT/" "$TRUST_FILE" 2>/dev/null; then
    printf '%s/\n' "$CLIENT" >> "$TRUST_FILE"
fi
echo "FlashPlayerTrust :"; sed 's/^/  /' "$TRUST_FILE"

# 5. versions.swf : le client saute le dernier fichier de langue de la liste locale (monstres)
python3 -I "$ROOT/scripts/patch-client-lang-versions.py" --client "$CLIENT"

# 6. Chat : rester en bas à l'arrivée de nouvelles lignes (bug ChatArea avec Flash Player 32)
python3 -I "$ROOT/scripts/patch-client-chat-scroll.py" --client "$CLIENT"
