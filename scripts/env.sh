# Variables communes, sourcé par les autres scripts.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export JAVA_HOME="${JAVA_HOME_17:-/opt/homebrew/opt/openjdk@17}"
export PATH="$JAVA_HOME/bin:$PATH"
SERVER="$ROOT/server"
DB_NAME="${DB_NAME:-araknemu_clean}"
DB_USER="${DB_USER:-araknemu_clean}"
DB_PASSWORD="${DB_PASSWORD:-araknemu_clean}"
