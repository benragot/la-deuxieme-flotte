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
set -euo pipefail
ENV_FILE=/etc/dofus.env; BACKUPS=/var/backups/dofus; JOURNAL=/var/log/dofus-admin.log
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
GM_PASSWORD=${gm_password:-$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')}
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
if [[ " status logs comptes journal en-ligne " != *" $CMD "* ]]; then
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
online_players() { systemctl is-active -q dofus && gm --joueurs; }   # vide si le serveur est arrêté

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
    [[ "$password" =~ ^[A-Za-z0-9_.-]{6,50}$ ]] || die "mot de passe : 6 à 50 lettres, chiffres, . - ou _"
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
journal) tail -n "${1:-30}" "$JOURNAL" 2>/dev/null || echo "Journal vide" ;;
*) sed -n '2,15p' "$0"; exit 2 ;;
esac
