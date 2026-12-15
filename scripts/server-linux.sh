#!/usr/bin/env bash
# Serveur en ligne (Debian 12+ ou Ubuntu 22.04+, 2 Go de mémoire). S'exécute SUR le serveur, en root ; depuis le Mac, tout
# passe par scripts/deploy-server.sh, qui envoie le projet dans /opt/dofus et lance ces mêmes commandes.
#   install                          installe ou met à jour (comptes et personnages conservés) et démarre
#   start | stop | restart | status | logs
#   compte <nom> [mot de passe]      crée un compte, ou change son mot de passe (aléatoire si absent)
#   comptes                          liste des comptes
#   mj <nom> | joueur <nom>          donne ou retire les droits de maître de jeu
#   sauvegarde                       sauvegarde la base (faite aussi chaque nuit ; 14 gardées dans /var/backups/dofus)
#   journal                          dernières actions d'administration (/var/log/dofus-admin.log)
#   annonce "texte"                  message du Maître du Jeu à tous les joueurs connectés, dans leur chat
#   en-ligne                         joueurs connectés
#   expulser <perso> [raison]        déconnecte un joueur (il voit la raison)
#   redemarrer [minutes|--maintenant] redémarre ; joueurs connectés : prévenus (défaut 10 min, rappels à 5 et 1 min)
#   annuler-redemarrage              annule un redémarrage ou une mise à jour annoncés (les joueurs sont prévenus)
#   retour-version [minutes]         remet la version précédente (/opt/dofus.old), personnages conservés
#   bannir <compte> <durée> <raison> bannit (durée : 30m, 12h, 3j, 1j12h…) ; expulsé s'il est connecté
#   debannir <compte>                lève le bannissement
#   infos-compte <compte>            personnages, niveaux, dernière connexion, banni ou non, maître de jeu ou non
#   supprimer-compte <compte> [--expulser]   supprime le compte et tout ce qui lui appartient (sauvegarde avant)
set -euo pipefail
ENV_FILE=/etc/dofus.env; BACKUPS=/var/backups/dofus; JOURNAL=/var/log/dofus-admin.log; CANCEL=/run/dofus-annule
GM_USER=maitre-du-jeu   # compte réservé du Maître du Jeu (scripts/gm.py), créé à l'installation, absent de « comptes »
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
die() { echo "ERREUR : $*" >&2; exit 1; }
[[ "$(uname -s)" == Linux && $EUID == 0 ]] || die "à lancer en root sur le serveur Linux (depuis le Mac : scripts/deploy-server.sh)"
CMD="${1:-}"; shift || true

install_packages() {
    command -v apt-get >/dev/null || die "système non géré : il faut Debian ou Ubuntu"
    export DEBIAN_FRONTEND=noninteractive
    apt-get update -qq
    local java=openjdk-17-jre-headless
    [[ -n "$(apt-cache policy $java | sed -n 's/.*Candidate: [^(]/&/p')" ]] || java=openjdk-21-jre-headless   # Debian 13
    apt-get install -y -qq "$java" mariadb-server argon2 lsof python3 >/dev/null
    systemctl enable -q --now mariadb
}

write_env() {
    [[ "${SERVER_IP:-}" =~ ^[A-Za-z0-9.-]+$ ]] || die "SERVER_IP (adresse publique du serveur) absente ou invalide"
    [[ "${FLAVOR:-}" =~ ^[a-z0-9-]+$ && -f "$ROOT/flavors/$FLAVOR/flavor.env" ]] || die "jeu inconnu : ${FLAVOR:-}"
    local password gm_password
    password="$(sed -n 's/^DB_PASSWORD=//p' "$ENV_FILE" 2>/dev/null || true)"
    gm_password="$(sed -n 's/^GM_PASSWORD=//p' "$ENV_FILE" 2>/dev/null || true)"
    (umask 077; cat > "$ENV_FILE.new" <<ENV
FLAVOR=$FLAVOR
SERVER_IP=$SERVER_IP
DB_PASSWORD=${password:-$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')}
GM_PASSWORD=${gm_password:-$(od -An -N12 -tx1 /dev/urandom | tr -d ' \n')}
JAVA_MEMORY=-Xms256m -Xmx1g -XX:+ExitOnOutOfMemoryError
ENV
    )
    mv "$ENV_FILE.new" "$ENV_FILE"
}

write_units() {
    # Java installé ci-dessus, pas une version plus ancienne déjà présente sur la machine
    local java_home; java_home=$(ls -d /usr/lib/jvm/java-{17,21}-openjdk-* 2>/dev/null | head -1 || true)
    [[ -x "$java_home/bin/java" ]] || die "Java introuvable dans /usr/lib/jvm"
    cat > /etc/systemd/system/dofus.service <<UNIT
[Unit]
Description=Serveur Dofus
After=network-online.target mariadb.service
Wants=network-online.target
Requires=mariadb.service

[Service]
User=dofus
EnvironmentFile=$ENV_FILE
Environment=JAVA_HOME_17=$java_home
ExecStart=$ROOT/scripts/start-server.sh
Restart=always
RestartSec=5
SuccessExitStatus=143
NoNewPrivileges=yes
ProtectSystem=full
ProtectHome=yes
PrivateTmp=yes

[Install]
WantedBy=multi-user.target
UNIT
    cat > /etc/systemd/system/dofus-backup.service <<UNIT
[Unit]
Description=Sauvegarde du serveur Dofus

[Service]
Type=oneshot
ExecStart=$ROOT/scripts/server-linux.sh sauvegarde
UNIT
    cat > /etc/systemd/system/dofus-backup.timer <<UNIT
[Unit]
Description=Sauvegarde du serveur Dofus chaque nuit

[Timer]
OnCalendar=*-*-* 05:00:00
Persistent=true

[Install]
WantedBy=timers.target
UNIT
    systemctl daemon-reload
    systemctl enable -q dofus.service
    systemctl enable -q --now dofus-backup.timer
}

wait_ready() {
    echo -n "Démarrage"
    for i in $(seq 1 180); do
        if systemctl is-active -q dofus && lsof -nP -iTCP:4444 -sTCP:LISTEN >/dev/null && lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null; then
            echo " OK : serveur prêt en $i s sur $SERVER_IP (ports 4444 et 5555)"; return; fi
        echo -n .; sleep 1
    done
    echo; journalctl -u dofus -n 30 --no-pager >&2; die "le serveur n'a pas démarré"
}

backup() {
    mkdir -p -m 700 "$BACKUPS"
    local file; file="$BACKUPS/$DB_NAME-$(date +%Y%m%d-%H%M%S).sql.gz"
    (umask 077; mariadb-dump --single-transaction "$DB_NAME" | gzip > "$file.tmp")
    mv "$file.tmp" "$file"
    ls -1t "$BACKUPS/$DB_NAME"-*.sql.gz | tail -n +15 | xargs -r rm --
    find "$ROOT/server/logs" -name '*.gz' -mtime +7 -delete 2>/dev/null || true
    echo "Sauvegarde : $file"
}

if [[ "$CMD" == install ]]; then
    install_packages
    write_env
else
    [[ -f "$ENV_FILE" ]] || die "serveur pas encore installé"
fi
# Lu ligne par ligne, comme systemd : JAVA_MEMORY contient des espaces
while IFS='=' read -r key value; do export "$key=$value"; done < "$ENV_FILE"
# shellcheck source=/dev/null
source "$ROOT/scripts/env.sh"

# Règle d'administration : toute commande qui change quelque chose laisse une ligne (jamais de mot de passe)
if [[ " status logs comptes journal en-ligne infos-compte " != *" $CMD "* ]]; then
    args="$*"; [[ "$CMD" == compte ]] && args="${1:-}"
    echo "$(date '+%F %T') ${SUDO_USER:-root} $CMD $args" >> "$JOURNAL"
fi

account_name() {
    [[ "${1:-}" =~ ^[A-Za-z0-9_-]{3,20}$ ]] || die "nom de compte : 3 à 20 lettres, chiffres, - ou _"
    [[ "$1" != "$GM_USER" ]] || die "$GM_USER est le compte réservé du Maître du Jeu"
}
player_name() { [[ "${1:-}" =~ ^[A-Za-z][A-Za-z-]{1,19}$ ]] || die "nom de personnage invalide : ${1:-}"; }
# Crée le compte (mot de passe haché argon2), ou change son mot de passe ; permissions : bits de set-account-permissions.sh
set_account() {
    local hash
    hash="$(printf %s "$2" | argon2 "$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')" -id -t 4 -k 65536 -p 8 -e)"
    mariadb "$DB_NAME" -e "INSERT INTO ACCOUNT (USERNAME, PASSWORD, PSEUDO, PERMISSIONS, QUESTION, ANSWER)
        VALUES ('$1', '$hash', '${3:-$1}', ${4:-0}, 'DELETE?', 'DELETE') ON DUPLICATE KEY UPDATE PASSWORD = '$hash'"
}
gm() { GM_USER=$GM_USER python3 -I "$ROOT/scripts/gm.py" "$@"; }
# Prévient les joueurs connectés puis laisse Araknemu s'arrêter seul au bout de $1 minutes (*shutdown : rappels à 5 et 1 min,
# personnages écrits) et empêche systemd de le relancer ; personne en ligne : rien à attendre. $2 : quoi, $3 : phrase en plus.
prepare_stop() {
    local minutes="$1" what="$2" extra="${3:-}" n pid
    [[ "$minutes" =~ ^[0-9]+$ ]] || die "délai en minutes : $minutes"
    rm -f "$CANCEL"
    n="$(online_players | grep -c . || true)"
    [[ "$n" -gt 0 ]] || return 0
    if [[ "$minutes" == 0 ]]; then
        gm "*msg --color C10000 **$what maintenant** : à tout de suite ! $extra" '*save' >/dev/null; sleep 3; return
    fi
    pid="$(systemctl show -p MainPID --value dofus)"
    # +2 s : les rappels d'Araknemu tombent sur la minute (« 5 min » et non « 4 min »)
    gm "*msg --color C10000 **$what dans $minutes min** : finissez vos combats, le serveur revient juste après. $extra" \
        '*save' "*shutdown in ${minutes}m2s" >/dev/null
    echo "$n joueur(s) prévenu(s) ; arrêt dans $minutes min. Pour annuler : annuler-redemarrage"
    for _ in $(seq 1 $((minutes * 60 + 120))); do
        [[ ! -e "$CANCEL" ]] || { rm -f "$CANCEL"; die "annulé, rien n'a changé"; }
        if [[ "$(systemctl show -p MainPID --value dofus)" != "$pid" ]]; then systemctl stop dofus; return; fi
        sleep 1
    done
    die "le serveur ne s'est pas arrêté à l'heure"
}
online_players() { if systemctl is-active -q dofus; then gm --joueurs; fi; }   # vide si le serveur est arrêté
sql() { mariadb -N "$DB_NAME" -e "$1"; }
account_id() { local id; id="$(sql "SELECT ACCOUNT_ID FROM ACCOUNT WHERE USERNAME = '$1'")"; [[ -n "$id" ]] || die "compte inconnu : $1"; echo "$id"; }
# Personnages encore connectés parmi ceux donnés : refus, ou avec --expulser (1er argument = 1) prévenus puis expulsés.
# Un personnage chargé en mémoire écraserait à sa déconnexion ce que l'on écrit en base.
ensure_offline() {
    local kick="$1" name connected=()
    shift
    local online; online="$(online_players)"
    for name in "$@"; do grep -qxF "$name" <<<"$online" && connected+=("$name"); done
    [[ ${#connected[@]} -gt 0 ]] || return 0
    [[ "$kick" == 1 ]] || die "connecté en ce moment : ${connected[*]} (ajouter --expulser pour le déconnecter d'abord)"
    for name in "${connected[@]}"; do
        gm "@$name msg --color C10000 Le Maître du Jeu doit modifier ton compte : déconnexion dans 5 secondes." >/dev/null
    done
    sleep 5
    for name in "${connected[@]}"; do gm "@$name kick Modification par le Maître du Jeu, reconnecte-toi dans une minute." >/dev/null; done
    sleep 2   # écriture du personnage à la déconnexion
}
# Supprime en une transaction les personnages qui vérifient la condition (sur PLAYER) et tout ce qui leur appartient :
# chaque table qui a une colonne PLAYER_ID, lue dans la base (une table ajoutée plus tard est couverte d'office).
delete_players_sql() {
    local t out="START TRANSACTION;"
    for t in $(sql "SELECT TABLE_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = '$DB_NAME' AND COLUMN_NAME = 'PLAYER_ID' AND TABLE_NAME <> 'PLAYER'"); do
        out+=" DELETE FROM \`$t\` WHERE PLAYER_ID IN (SELECT PLAYER_ID FROM PLAYER WHERE $1);"
    done
    echo "$out DELETE FROM PLAYER WHERE $1;"
}
# Durée lisible (30m, 12h, 3j, 1j12h) -> format d'Araknemu (30m, 12h, 3d, 1dT12h)
ban_duration() {
    [[ "${1:-}" =~ ^([0-9]+j)?([0-9]+h)?([0-9]+m)?$ && -n "$1" ]] || die "durée : 30m, 12h, 3j, 1j12h…"
    local d="${1/j/d}"; [[ "$d" != *d?* ]] || d="${d/d/dT}"; echo "$d"
}

case "$CMD" in
install)
    id -u dofus >/dev/null 2>&1 || useradd --system --no-create-home --shell /usr/sbin/nologin dofus
    mkdir -p "$SERVER/logs"; chown -R dofus: "$SERVER/logs"
    # start-server.sh complète config.ini (sync-config.sh) : le fichier et son dossier restent à root, déjà complets
    cp "$SERVER/config.ini.example" "$SERVER/config.ini"
    systemctl stop dofus 2>/dev/null || true
    # Aucun compte = base neuve, ou première installation interrompue : on repart de zéro sans rien perdre
    if [[ "$(mariadb -N "$DB_NAME" -e 'SELECT COUNT(*) FROM ACCOUNT' 2>/dev/null || echo 0)" -gt 0 ]]; then
        backup
        "$ROOT/scripts/reset-db.sh" --no-convert --keep-players >/dev/null
    else
        TEST_USER= "$ROOT/scripts/reset-db.sh" --no-convert >/dev/null
    fi
    # Connexion locale sans mot de passe de l'utilisateur système « dofus », pour migrate-db.sh au démarrage
    mariadb -e "CREATE USER IF NOT EXISTS 'dofus'@'localhost' IDENTIFIED VIA unix_socket; GRANT ALL ON \`$DB_NAME\`.* TO 'dofus'@'localhost'"
    # Maître du Jeu : messages (msg), joueurs (online, kick, save), comptes (ban), arrêt (shutdown) = bits 1+2+4+8
    set_account "$GM_USER" "$GM_PASSWORD" Maitre-du-Jeu 15
    write_units
    if command -v ufw >/dev/null && ufw status | grep -q '^Status: active'; then ufw allow 4444/tcp >/dev/null; ufw allow 5555/tcp >/dev/null; fi
    systemctl restart dofus
    wait_ready
    gm '*online' >/dev/null ;;   # crée le personnage du Maître du Jeu à la première installation
start|restart) systemctl "$CMD" dofus; wait_ready ;;
stop) systemctl stop dofus; echo "Serveur arrêté" ;;
status)
    echo "Version : $(cat "$ROOT/VERSION" 2>/dev/null || echo inconnue)"
    systemctl --no-pager -n 0 status dofus || true
    echo "Joueurs connectés : $(online_players | grep -c . || true)"
    free -h | head -2 ;;
logs) journalctl -u dofus -n 100 --no-pager ;;
compte)
    account_name "${1:-}"; password="${2:-$(od -An -N5 -tx1 /dev/urandom | tr -d ' \n')}"
    # 32 au plus : le protocole chiffre chaque caractère avec un caractère de la clé du realm (ConnectionKey, 32 caractères)
    [[ "$password" =~ ^[A-Za-z0-9_.-]{6,32}$ ]] || die "mot de passe : 6 à 32 lettres, chiffres, . - ou _"
    set_account "$1" "$password"
    echo "Compte prêt : $1 / $password" ;;
comptes) mariadb -t "$DB_NAME" -e "SELECT USERNAME compte, IF(PERMISSIONS, 'oui', '') maitre_de_jeu,
        (SELECT GROUP_CONCAT(PLAYER_NAME) FROM PLAYER P WHERE P.ACCOUNT_ID = A.ACCOUNT_ID) personnages FROM ACCOUNT A
        WHERE USERNAME <> '$GM_USER'" ;;
mj) account_name "${1:-}"; "$ROOT/scripts/set-account-permissions.sh" "$1" 1 ;;
joueur) account_name "${1:-}"; "$ROOT/scripts/set-account-permissions.sh" "$1" 0 ;;
sauvegarde) backup ;;
annonce)
    [[ -n "${*:-}" ]] || die "texte de l'annonce manquant"
    gm "*msg --color DD7700 **Annonce :** $*" && echo "Annonce envoyée : $*" ;;
en-ligne)
    players="$(online_players)" || die "serveur arrêté"
    echo "Joueurs connectés : $(grep -c . <<<"$players" || true)"; [[ -z "$players" ]] || echo "$players" ;;
expulser)
    player_name "${1:-}"; name="$1"; shift
    gm "@$name kick ${*:-Expulsé par le Maître du Jeu}" && echo "$name expulsé" ;;
redemarrer)
    minutes="${1:-10}"; [[ "$minutes" != --maintenant ]] || minutes=0
    prepare_stop "$minutes" "Redémarrage du serveur"
    systemctl restart dofus; wait_ready ;;
prevenir-arret) prepare_stop "$@" ;;   # deploy-server.sh, avant une mise à jour
annuler-redemarrage)
    touch "$CANCEL"
    gm '*shutdown cancel' '*msg --color 009900 **Annonce :** redémarrage annulé, bonne partie !' ;;
retour-version)
    [[ -d /opt/dofus.old ]] || die "aucune version précédente dans /opt/dofus.old"
    echo "Version actuelle : $(cat "$ROOT/VERSION" 2>/dev/null) ; précédente : $(cat /opt/dofus.old/VERSION 2>/dev/null)"
    prepare_stop "${1:-10}" "Retour à la version précédente du serveur"
    systemctl stop dofus
    # Les tables ajoutées par migrate-db.sh sont ignorées par une version plus ancienne : personnages conservés, sauvegarde faite par install
    if [[ -d "$ROOT/server/logs" ]]; then rm -rf /opt/dofus.old/server/logs; mv "$ROOT/server/logs" /opt/dofus.old/server/logs; fi
    mv /opt/dofus /opt/dofus.swap; mv /opt/dofus.old /opt/dofus; mv /opt/dofus.swap /opt/dofus.old
    exec /opt/dofus/scripts/server-linux.sh install ;;
bannir)
    account_name "${1:-}"; name="$1"; id="$(account_id "$1")"; duration="$(ban_duration "${2:-}")"; shift 2 || true
    [[ -n "${*:-}" ]] || die "raison du bannissement manquante"
    if systemctl is-active -q dofus; then gm "#$(sql "SELECT PSEUDO FROM ACCOUNT WHERE ACCOUNT_ID = $id") ban for $duration $*"
    else   # serveur arrêté : même ligne que BanishmentService, dates en UTC comme Araknemu
        interval="$(sed -E 's/T//; s/([0-9]+)d/+ INTERVAL \1 DAY /; s/([0-9]+)h/+ INTERVAL \1 HOUR /; s/([0-9]+)m/+ INTERVAL \1 MINUTE /' <<<"$duration")"
        cause="$*"; [[ "$cause" != *\\* ]] || die "raison : sans barre oblique inverse"
        sql "INSERT INTO BANISHMENT (ACCOUNT_ID, START_DATE, END_DATE, CAUSE) VALUES ($id, UTC_TIMESTAMP(), UTC_TIMESTAMP() $interval, '$(sed "s/'/''/g" <<<"$cause")')"
        echo "Compte $name banni (serveur arrêté : pris en compte au démarrage)"
    fi ;;
debannir)
    account_name "${1:-}"; id="$(account_id "$1")"
    sql "DELETE FROM BANISHMENT WHERE ACCOUNT_ID = $id AND UTC_TIMESTAMP() BETWEEN START_DATE AND END_DATE"
    echo "Compte $1 débanni" ;;
infos-compte)
    account_name "${1:-}"; id="$(account_id "$1")"
    mariadb -t "$DB_NAME" -e "SELECT USERNAME compte, IF(PERMISSIONS, 'oui', 'non') maitre_de_jeu,
        IFNULL((SELECT CONCAT('jusqu''au ', MAX(END_DATE), ' UTC : ', MAX(CAUSE)) FROM BANISHMENT B WHERE B.ACCOUNT_ID = A.ACCOUNT_ID
            AND UTC_TIMESTAMP() BETWEEN START_DATE AND END_DATE), 'non') banni,
        (SELECT MAX(START_DATE) FROM CONNECTION_LOG C WHERE C.ACCOUNT_ID = A.ACCOUNT_ID) derniere_connexion_utc
        FROM ACCOUNT A WHERE ACCOUNT_ID = $id;
        SELECT PLAYER_NAME personnage, PLAYER_LEVEL niveau, R.RACE_NAME classe, PLAYER_KAMAS kamas,
            (SELECT MAX(START_DATE) FROM CONNECTION_LOG C WHERE C.PLAYER_ID = P.PLAYER_ID) derniere_connexion_utc
        FROM PLAYER P LEFT JOIN PLAYER_RACE R ON R.RACE_ID = P.RACE WHERE ACCOUNT_ID = $id ORDER BY PLAYER_LEVEL DESC" ;;
supprimer-compte)
    account_name "${1:-}"; name="$1"; id="$(account_id "$1")"
    mapfile -t players < <(sql "SELECT PLAYER_NAME FROM PLAYER WHERE ACCOUNT_ID = $id")
    ensure_offline "$([[ "${2:-}" == --expulser ]] && echo 1 || echo 0)" "${players[@]}"
    backup
    {   delete_players_sql "ACCOUNT_ID = $id"
        for t in $(sql "SELECT TABLE_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = '$DB_NAME' AND COLUMN_NAME = 'ACCOUNT_ID' AND TABLE_NAME NOT IN ('ACCOUNT', 'PLAYER')"); do
            echo "DELETE FROM \`$t\` WHERE ACCOUNT_ID = $id;"
        done
        echo "DELETE FROM ACCOUNT WHERE ACCOUNT_ID = $id; COMMIT;"
    } | mariadb "$DB_NAME"
    echo "Compte $name supprimé, avec ${#players[@]} personnage(s)${players[*]:+ : ${players[*]}}" ;;
journal) tail -n "${1:-30}" "$JOURNAL" 2>/dev/null || echo "Journal vide" ;;
*) sed -n '2,22p' "$0"; exit 2 ;;
esac
