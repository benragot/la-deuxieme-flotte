# Variables communes, sourcé par les autres scripts.
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export JAVA_HOME="${JAVA_HOME_17:-/opt/homebrew/opt/openjdk@17}"
export PATH="$JAVA_HOME/bin:$PATH"
SERVER="$ROOT/server"

# Flavor active (jeu joué) : variable FLAVOR, sinon fichier .flavor (écrit par `make use F=…`), sinon « dofus ».
# flavors/<nom>/flavor.env fixe la base, le dossier client et les réglages serveur (rates, options moteur).
# mods/server/mods.env ajoute le confort commun à tous les jeux (un jeu peut le redéfinir).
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
# Confort commun à tous les jeux : après flavor.env, pour qu'un jeu puisse garder sa propre valeur
# shellcheck source=/dev/null
source "$ROOT/mods/server/mods.env"
export FLAVOR FLAVOR_DIR

DB_NAME="${DB_NAME:-araknemu_clean}"
DB_USER="${DB_USER:-araknemu_clean}"
DB_PASSWORD="${DB_PASSWORD:-araknemu_clean}"
export DB_NAME

# Exporte vers le serveur toutes les variables lues par config.ini (${VAR:-défaut}), sans liste à tenir à jour : une option
# oubliée était ignorée sans erreur (TURN_READY_TIMEOUT, du 4/12 au 12/12). Non définie = défaut neutre de config.ini.
export_server_options() {
    local var
    SERVER_OPTIONS=""
    for var in $(sed -n -E 's/^[^;#]*=.*\$\{([A-Z_]+):-.*/\1/p' "$SERVER/config.ini.example" | sort -u); do
        [[ -n "${!var+x}" ]] || continue
        export "${var?}"
        [[ "$var" == DB_PASSWORD ]] || SERVER_OPTIONS+=" $var=${!var}"   # affichées dans les logs
    done
}

# Empreinte des sources des données de jeu : notée dans la base par reset-db.sh (commentaire de la table maps), comparée au lancement.
# Le contenu, pas les dates : git les change à chaque mise à jour.
data_sources_id() {
    (cd "$ROOT"; find mods/sql "flavors/$FLAVOR/sql" scripts/convert_starloco.py server/resources/db data -type f ! -name '.*' 2>/dev/null || true) \
        | LC_ALL=C sort | (cd "$ROOT"; xargs cat) | cksum | tr ' ' -
}
warn_old_data() {
    local loaded
    loaded="$(mariadb -N -e "SELECT TABLE_COMMENT FROM information_schema.TABLES WHERE TABLE_SCHEMA = '$DB_NAME' AND TABLE_NAME = 'maps'")" || return 0
    [[ "$loaded" == "$(data_sources_id)" ]] || cat <<TXT

ATTENTION : les données de jeu de « $FLAVOR » (objets, marchands, sorts, cartes…) ne sont pas à jour : des nouveautés peuvent manquer.
Ferme le client, puis recharge-les avec cette commande (personnages gardés) :
  cd $ROOT && make stop && FLAVOR=$FLAVOR make reload-data

TXT
}

# Version du projet (CHANGELOG.md) : tag git le plus proche (« v1.2.0-3-gabc1234 » = 3 commits après v1.2.0, « -dirty » = modifié),
# ou fichier VERSION posé par deploy-server.sh sur le serveur en ligne, qui n'a pas git.
project_version() {
    git -C "$ROOT" describe --tags --match 'v[0-9]*' --always --dirty 2>/dev/null || cat "$ROOT/VERSION" 2>/dev/null || echo inconnue
}
