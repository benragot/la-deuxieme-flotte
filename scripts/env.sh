# Variables communes, sourcé par les autres scripts.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export JAVA_HOME="${JAVA_HOME_17:-/opt/homebrew/opt/openjdk@17}"
export PATH="$JAVA_HOME/bin:$PATH"
SERVER="$ROOT/server"

# Flavor active (jeu joué) : variable FLAVOR, sinon fichier .flavor (écrit par `make use F=…`), sinon « dofus ».
# flavors/<nom>/flavor.env fixe la base, le dossier client et les réglages serveur (rates, options moteur).
# Une variable déjà définie dans l'environnement reste prioritaire (`RATE_XP=1 make start`).
if [[ -z "${FLAVOR:-}" && -f "$ROOT/.flavor" ]]; then FLAVOR="$(tr -d '[:space:]' < "$ROOT/.flavor")"; fi
FLAVOR="${FLAVOR:-dofus}"
FLAVOR_DIR="$ROOT/flavors/$FLAVOR"
if [[ ! -f "$FLAVOR_DIR/flavor.env" ]]; then
    echo "ERREUR : flavor inconnue « $FLAVOR » (attendu : $FLAVOR_DIR/flavor.env ; disponibles : $(ls "$ROOT/flavors" | tr '\n' ' '))" >&2
    return 1 2>/dev/null || exit 1
fi
# shellcheck source=/dev/null
source "$FLAVOR_DIR/flavor.env"
export FLAVOR FLAVOR_DIR

DB_NAME="${DB_NAME:-araknemu_clean}"
DB_USER="${DB_USER:-araknemu_clean}"
DB_PASSWORD="${DB_PASSWORD:-araknemu_clean}"
export DB_NAME
