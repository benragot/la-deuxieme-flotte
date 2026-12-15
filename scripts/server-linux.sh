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
# Personnages : refus si le joueur est connecté, sauf --expulser (prévenu, déconnecté, puis modifié)
#   fiche <perso>                    compte, niveau, classe, kamas, position, inventaire
#   debloquer <perso>                renvoie à son point de sauvegarde (zaap, ou départ du jeu) ; connecté : téléporté
#   donner <perso> <id ou nom d'objet> [quantité]   par le jeu (jets normaux) : le joueur doit être connecté
#   kamas <perso> <+N|-N>            ajoute ou retire des kamas
#   vider-inventaire <perso>         supprime les objets non portés (sauvegarde avant)
#   vider-banque <compte>            vide la banque du compte, objets et kamas (sauvegarde avant)
#   renommer <perso> <nouveau nom>   règles de nom du jeu (Pierrot, Jean-Pierre…)
#   supprimer-perso <perso>          supprime le personnage et ses objets (sauvegarde avant)
#   restaurer-perso <perso> <sauvegarde>   remet ce seul personnage comme dans une sauvegarde (liste : sauvegardes)
#   sauvegardes                      liste des sauvegardes du serveur
#   restaurer <sauvegarde> [minutes] remet TOUTE la base comme dans la sauvegarde (état actuel sauvegardé avant ; annonce)
#   sante                            version, service, joueurs, mémoire, disque, dernière sauvegarde, erreurs des 24 h
#   bilan                            joueurs actifs sur 7 jours, niveaux, kamas, plus fortes hausses depuis la veille (triche, bug)
#   xp-double <heures> [minutes]     événement : XP de combat et de quête doublée pendant <heures>, fin automatique ; redémarrage
#                                    annoncé <minutes> avant (défaut 10). xp-double fin : arrêt avant l'heure. xp-double : état
#   maintenance on [minutes] | off   seuls les maîtres de jeu entrent ; les joueurs connectés sont prévenus puis déconnectés
#   logs-jeu [perso|texte] [lignes]  paquets échangés avec les joueurs (server/logs/game.log) : d'un personnage, ou contenant un texte
set -euo pipefail
ENV_FILE=/etc/dofus.env; BACKUPS=/var/backups/dofus; JOURNAL=/var/log/dofus-admin.log; CANCEL=/run/dofus-annule
EVENT_FILE=/etc/dofus-event.env; MAINTENANCE=/var/lib/dofus/maintenance   # événement XP : lu par systemd ; maintenance : par le realm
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
    apt-get install -y -qq "$java" mariadb-server argon2 lsof python3 fail2ban >/dev/null   # fail2ban : bannit les robots qui insistent sur SSH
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
MAINTENANCE_FILE=$MAINTENANCE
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
EnvironmentFile=-$EVENT_FILE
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
if [[ " status logs comptes journal en-ligne infos-compte fiche sauvegardes sante bilan logs-jeu " != *" $CMD "* && "$CMD $*" != "xp-double " && "$CMD $*" != "maintenance " ]]; then
    args="$*"; [[ "$CMD" == compte ]] && args="${1:-}"
    echo "$(date '+%F %T') ${SUDO_USER:-root} $CMD $args" >> "$JOURNAL"
fi

# --expulser, où qu'il soit : voir ensure_offline
EXPULSER=0; args=()
for a in "$@"; do if [[ "$a" == --expulser ]]; then EXPULSER=1; else args+=("$a"); fi; done
set -- "${args[@]}"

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
event_state() { if [[ -f "$EVENT_FILE" ]]; then echo "XP double jusqu'au $(sed -n 's/^EVENT_END=//p' "$EVENT_FILE")"; else echo "aucun"; fi; }
online_players() { if systemctl is-active -q dofus; then gm --joueurs; fi; }   # vide si le serveur est arrêté
sql() { mariadb -N "$DB_NAME" -e "$1"; }
account_id() { local id; id="$(sql "SELECT ACCOUNT_ID FROM ACCOUNT WHERE USERNAME = '$1'")"; [[ -n "$id" ]] || die "compte inconnu : $1"; echo "$id"; }
# Personnages encore connectés parmi ceux donnés : refus, ou avec --expulser (1er argument = 1) prévenus puis expulsés.
# Un personnage chargé en mémoire écraserait à sa déconnexion ce que l'on écrit en base.
ensure_offline() {
    local name connected=() online; online="$(online_players)"
    for name in "$@"; do grep -qxF "$name" <<<"$online" && connected+=("$name"); done
    [[ ${#connected[@]} -gt 0 ]] || return 0
    [[ "$EXPULSER" == 1 ]] || die "connecté en ce moment : ${connected[*]} (ajouter --expulser pour le déconnecter d'abord)"
    for name in "${connected[@]}"; do
        gm "@$name msg --color C10000 Le Maître du Jeu doit modifier ton compte : déconnexion dans 5 secondes." >/dev/null
    done
    sleep 5
    for name in "${connected[@]}"; do gm "@$name kick Modification par le Maître du Jeu, reconnecte-toi dans une minute." >/dev/null; done
    sleep 2   # écriture du personnage à la déconnexion
}
player_id() { local id; id="$(sql "SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = '$1'")"; [[ -n "$id" ]] || die "personnage inconnu : $1"; echo "$id"; }
is_online() { online_players | grep -qxF "$1"; }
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
    ensure_offline "${players[@]}"
    backup
    {   delete_players_sql "ACCOUNT_ID = $id"
        for t in $(sql "SELECT TABLE_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = '$DB_NAME' AND COLUMN_NAME = 'ACCOUNT_ID' AND TABLE_NAME NOT IN ('ACCOUNT', 'PLAYER')"); do
            echo "DELETE FROM \`$t\` WHERE ACCOUNT_ID = $id;"
        done
        echo "DELETE FROM ACCOUNT WHERE ACCOUNT_ID = $id; COMMIT;"
    } | mariadb "$DB_NAME"
    echo "Compte $name supprimé, avec ${#players[@]} personnage(s)${players[*]:+ : ${players[*]}}" ;;
fiche)
    player_name "${1:-}"; id="$(player_id "$1")"
    mariadb -t "$DB_NAME" -e "SELECT PLAYER_NAME personnage, USERNAME compte, PLAYER_LEVEL niveau, R.RACE_NAME classe, PLAYER_KAMAS kamas,
            CONCAT('[', M.MAP_X, ',', M.MAP_Y, '] carte ', P.MAP_ID, ' case ', P.CELL_ID) position,
            CONCAT('carte ', SAVED_MAP_ID, ' case ', SAVED_CELL_ID) point_de_sauvegarde
        FROM PLAYER P JOIN ACCOUNT A USING (ACCOUNT_ID) LEFT JOIN PLAYER_RACE R ON R.RACE_ID = P.RACE LEFT JOIN maps M ON M.id = P.MAP_ID
        WHERE PLAYER_ID = $id;
        SELECT I.ITEM_TEMPLATE_ID id, T.ITEM_NAME objet, QUANTITY quantite, IF(POSITION >= 0, 'porté', '') porte
        FROM PLAYER_ITEM I LEFT JOIN ITEM_TEMPLATE T USING (ITEM_TEMPLATE_ID) WHERE PLAYER_ID = $id ORDER BY POSITION < 0, T.ITEM_NAME"
    is_online "$1" && echo "(connecté : la base a l'état de sa dernière sauvegarde)" || true ;;
debloquer)
    player_name "${1:-}"; id="$(player_id "$1")"
    # Point de sauvegarde (zaap) ; à la création il vaut le départ du jeu (PLAYER_RACE, propre à chaque jeu)
    read -r map cell <<<"$(sql "SELECT IF(SAVED_MAP_ID > 0, SAVED_MAP_ID, R.MAP_ID), IF(SAVED_MAP_ID > 0, SAVED_CELL_ID, R.CELL_ID)
        FROM PLAYER P JOIN PLAYER_RACE R ON R.RACE_ID = P.RACE WHERE PLAYER_ID = $id")"
    if is_online "$1"; then gm "@$1 goto map $map cell $cell"
    else sql "UPDATE PLAYER SET MAP_ID = $map, CELL_ID = $cell WHERE PLAYER_ID = $id"; echo "$1 sera sur la carte $map à sa prochaine connexion"; fi ;;
donner)
    player_name "${1:-}"; player_id "$1" >/dev/null; quantity="${3:-1}"
    [[ "$quantity" =~ ^[0-9]+$ && "$quantity" -ge 1 && "$quantity" -le 1000 ]] || die "quantité : 1 à 1000"
    if [[ "${2:-}" =~ ^[0-9]+$ ]]; then item="$2"; name="$(sql "SELECT ITEM_NAME FROM ITEM_TEMPLATE WHERE ITEM_TEMPLATE_ID = $2")"
    else
        [[ "${2:-}" =~ ^[[:alnum:]\ \'-]+$ ]] || die "objet : son numéro ou son nom exact"
        mapfile -t found < <(sql "SELECT CONCAT(ITEM_TEMPLATE_ID, ' ', ITEM_NAME) FROM ITEM_TEMPLATE WHERE ITEM_NAME = '$(sed "s/'/''/g" <<<"$2")' LIMIT 10")
        [[ ${#found[@]} == 1 ]] || die "objet « $2 » : ${#found[@]} trouvé(s)${found[*]:+ (${found[*]})} ; donner son numéro"
        item="${found[0]%% *}"; name="${found[0]#* }"
    fi
    [[ -n "$name" ]] || die "objet inconnu : $2"
    # Création par le jeu (getitem) : jets tirés comme un vrai butin ; une ligne SQL écrite à la main n'en aurait pas
    is_online "$1" || die "$1 doit être connecté : l'objet est créé par le jeu"
    gm "@$1 getitem $item $quantity" && echo "$quantity × $name donné(s) à $1" ;;
kamas)
    player_name "${1:-}"; id="$(player_id "$1")"
    [[ "${2:-}" =~ ^[+-][0-9]{1,9}$ ]] || die "montant : +5000 ou -5000"
    ensure_offline "$1"
    sql "UPDATE PLAYER SET PLAYER_KAMAS = GREATEST(0, PLAYER_KAMAS + ($2)) WHERE PLAYER_ID = $id"
    echo "$1 a maintenant $(sql "SELECT PLAYER_KAMAS FROM PLAYER WHERE PLAYER_ID = $id") kamas" ;;
vider-inventaire)
    player_name "${1:-}"; id="$(player_id "$1")"; ensure_offline "$1"; backup
    echo "$(sql "SELECT COUNT(*) FROM PLAYER_ITEM WHERE PLAYER_ID = $id AND POSITION < 0") objet(s) supprimé(s) de l'inventaire de $1 (objets portés gardés)"
    sql "DELETE FROM PLAYER_ITEM WHERE PLAYER_ID = $id AND POSITION < 0" ;;
vider-banque)
    account_name "${1:-}"; id="$(account_id "$1")"
    mapfile -t players < <(sql "SELECT PLAYER_NAME FROM PLAYER WHERE ACCOUNT_ID = $id")
    ensure_offline "${players[@]}"; backup
    sql "DELETE FROM BANK_ITEM WHERE ACCOUNT_ID = $id; UPDATE BANK SET BANK_KAMAS = 0 WHERE ACCOUNT_ID = $id"
    echo "Banque du compte $1 vidée" ;;
renommer)
    player_name "${1:-}"; id="$(player_id "$1")"
    # Règle de création d'Araknemu (player.name.regex, longueur 2 à 20)
    [[ "${2:-}" =~ ^[A-Z][a-z]+(-[A-Z]?[a-z]+)?$ && ${#2} -le 20 ]] || die "nom : Pierrot, Jean-Pierre… (2 à 20 lettres, une majuscule au début)"
    [[ -z "$(sql "SELECT 1 FROM PLAYER WHERE PLAYER_NAME = '$2'")" ]] || die "le nom $2 est déjà pris"
    ensure_offline "$1"
    sql "UPDATE PLAYER SET PLAYER_NAME = '$2' WHERE PLAYER_ID = $id"; echo "$1 s'appelle maintenant $2" ;;
supprimer-perso)
    player_name "${1:-}"; id="$(player_id "$1")"; ensure_offline "$1"; backup
    { delete_players_sql "PLAYER_ID = $id"; echo "COMMIT;"; } | mariadb "$DB_NAME"; echo "$1 supprimé" ;;
restaurer-perso)
    player_name "${1:-}"; file="$BACKUPS/$(basename "${2:-}")"
    [[ -n "${2:-}" && -f "$file" ]] || die "sauvegarde inconnue : ${2:-} (liste : sauvegardes)"
    ensure_offline "$1"; backup
    "$ROOT/scripts/restore-player.sh" "$DB_NAME" "$file" "$1" ;;
restaurer)
    file="$BACKUPS/$(basename "${1:-}")"
    [[ -n "${1:-}" && -f "$file" ]] || die "sauvegarde inconnue : ${1:-} (liste : sauvegardes)"
    gzip -t "$file" || die "sauvegarde abîmée : $file"
    prepare_stop "${2:-10}" "Retour du serveur à la sauvegarde du $(date -r "$file" '+%d/%m à %H:%M')"
    systemctl stop dofus
    backup
    # Base recréée : une table ajoutée depuis (migrate-db.sh) ne garde pas de lignes plus récentes que la sauvegarde
    mariadb -e "DROP DATABASE \`$DB_NAME\`; CREATE DATABASE \`$DB_NAME\`"
    gzip -dc "$file" | mariadb "$DB_NAME"
    echo "Base remise comme dans $(basename "$file")"
    systemctl start dofus; wait_ready ;;
sante)
    echo "Version : $(cat "$ROOT/VERSION" 2>/dev/null || echo inconnue) ($FLAVOR)"
    echo "Événement : $(event_state) ; maintenance : $([[ -e "$MAINTENANCE" ]] && echo OUI || echo non)"
    if systemctl is-active -q dofus; then
        echo "Serveur : en marche depuis $(systemctl show -p ActiveEnterTimestamp --value dofus)"
        echo "Joueurs connectés : $(online_players | grep -c . || true)"
        echo "Mémoire du jeu : $(( $(ps -o rss= -p "$(systemctl show -p MainPID --value dofus)") / 1024 )) Mo"
    else echo "Serveur : ARRÊTÉ"; fi
    free -h | awk '/^Mem/ {print "Mémoire de la machine : " $3 " utilisés sur " $2}'
    df -h / | awk 'NR == 2 {print "Disque : " $3 " utilisés sur " $2 " (" $5 ")"}'
    last="$(ls -1t "$BACKUPS"/*.sql.gz 2>/dev/null | head -1)"
    if [[ -n "$last" ]]; then echo "Dernière sauvegarde : $(basename "$last"), il y a $(( ($(date +%s) - $(date -r "$last" +%s)) / 3600 )) h"
    else echo "Dernière sauvegarde : AUCUNE"; fi
    # Erreurs du jour et de la veille (errors.log tourne chaque jour), sans les paquets bénins du client 1.29.1 (CLAUDE.md)
    errors="$( { zcat "$SERVER/logs/$(date -d yesterday +%Y-%m)"/errors-"$(date -d yesterday +%m-%d-%Y)"-*.log.gz 2>/dev/null; cat "$SERVER/logs/errors.log" 2>/dev/null; } \
        | awk -v since="$(date -d '24 hours ago' '+%F %T')" '/^[0-9]{4}-/ && $1 " " $2 >= since' | grep -vE 'packet=(Ak0|Ag|CWJ|CWV|ScreenInfo)\]' || true)"
    echo "Erreurs sur 24 h : $(grep -c . <<<"$errors" || true)"
    [[ -z "$errors" ]] || sed -E 's/^[0-9-]+ [0-9:,]+ //; s/\[nioEventLoopGroup[^]]*\] //' <<<"$errors" | cut -c1-160 | sort | uniq -c | sort -rn | head -5 ;;
bilan)
    gm_filter="A.USERNAME <> '$GM_USER'"
    mariadb -t "$DB_NAME" -e "SELECT COUNT(DISTINCT C.PLAYER_ID) joueurs_actifs_7_jours FROM CONNECTION_LOG C JOIN ACCOUNT A USING (ACCOUNT_ID)
            WHERE $gm_filter AND C.START_DATE > UTC_TIMESTAMP() - INTERVAL 7 DAY;
        SELECT COUNT(*) personnages, IFNULL(MAX(PLAYER_LEVEL), 0) niveau_max, IFNULL(ROUND(AVG(PLAYER_LEVEL)), 0) niveau_moyen,
            IFNULL(SUM(PLAYER_KAMAS), 0) kamas_portes, (SELECT IFNULL(SUM(BANK_KAMAS), 0) FROM BANK) kamas_en_banque
        FROM PLAYER P JOIN ACCOUNT A USING (ACCOUNT_ID) WHERE $gm_filter;
        SELECT PLAYER_NAME personnage, PLAYER_LEVEL niveau, PLAYER_KAMAS kamas FROM PLAYER P JOIN ACCOUNT A USING (ACCOUNT_ID)
        WHERE $gm_filter ORDER BY PLAYER_LEVEL DESC, PLAYER_EXPERIENCE DESC LIMIT 10"
    # Hausses : comparaison avec la sauvegarde d'au moins 20 h la plus récente, chargée à part puis supprimée
    old="$(find "$BACKUPS" -name '*.sql.gz' -mmin +1200 -printf '%T@ %p\n' 2>/dev/null | sort -rn | head -1 | cut -d' ' -f2)"
    [[ -n "$old" ]] || { echo "Hausses : pas encore de sauvegarde de plus de 20 h"; exit 0; }
    tmp="${DB_NAME}_bilan"; trap 'mariadb -e "DROP DATABASE IF EXISTS \`$tmp\`"' EXIT
    mariadb -e "DROP DATABASE IF EXISTS \`$tmp\`; CREATE DATABASE \`$tmp\`"; gzip -dc "$old" | mariadb "$tmp"
    echo "Plus fortes hausses depuis $(basename "$old") (kamas portés + banque, objets, par compte) :"
    mariadb -t "$DB_NAME" -e "SELECT A.USERNAME compte, N.kamas - IFNULL(O.kamas, 0) kamas_gagnes, N.objets - IFNULL(O.objets, 0) objets_gagnes, N.kamas kamas
        FROM ACCOUNT A
        JOIN (SELECT ACCOUNT_ID, SUM(K) kamas, SUM(I) objets FROM (
                SELECT ACCOUNT_ID, PLAYER_KAMAS K, (SELECT IFNULL(SUM(QUANTITY), 0) FROM PLAYER_ITEM I WHERE I.PLAYER_ID = P.PLAYER_ID) I FROM PLAYER P
                UNION ALL SELECT ACCOUNT_ID, BANK_KAMAS, (SELECT IFNULL(SUM(QUANTITY), 0) FROM BANK_ITEM B WHERE B.ACCOUNT_ID = K.ACCOUNT_ID) FROM BANK K) X
            GROUP BY ACCOUNT_ID) N USING (ACCOUNT_ID)
        LEFT JOIN (SELECT ACCOUNT_ID, SUM(K) kamas, SUM(I) objets FROM (
                SELECT ACCOUNT_ID, PLAYER_KAMAS K, (SELECT IFNULL(SUM(QUANTITY), 0) FROM \`$tmp\`.PLAYER_ITEM I WHERE I.PLAYER_ID = P.PLAYER_ID) I FROM \`$tmp\`.PLAYER P
                UNION ALL SELECT ACCOUNT_ID, BANK_KAMAS, (SELECT IFNULL(SUM(QUANTITY), 0) FROM \`$tmp\`.BANK_ITEM B WHERE B.ACCOUNT_ID = K.ACCOUNT_ID) FROM \`$tmp\`.BANK K) X
            GROUP BY ACCOUNT_ID) O USING (ACCOUNT_ID)
        WHERE $gm_filter ORDER BY kamas_gagnes DESC LIMIT 5" ;;
xp-double)
    if [[ -z "${1:-}" ]]; then echo "Événement : $(event_state)"; exit 0; fi
    minutes="${2:-10}"
    if [[ "$1" == fin ]]; then
        [[ -f "$EVENT_FILE" ]] || die "aucun événement en cours"
        prepare_stop "$minutes" "Fin de l'événement XP double : redémarrage du serveur"
        rm -f "$EVENT_FILE"
        systemctl disable -q --now dofus-event-end.timer 2>/dev/null || true
        rm -f /etc/systemd/system/dofus-event-end.{service,timer}; systemctl daemon-reload
        systemctl restart dofus; wait_ready; echo "Événement terminé : XP normale" ; exit 0
    fi
    [[ "$1" =~ ^[0-9]+$ && "$1" -ge 1 && "$1" -le 336 ]] || die "durée en heures : 1 à 336 (2 semaines)"
    [[ ! -f "$EVENT_FILE" ]] || die "un événement est déjà en cours ($(event_state)) ; xp-double fin pour l'arrêter"
    # Taux du jeu (flavor.env) multipliés par 2 ; systemd les passe au serveur, prioritaires sur ceux du jeu (scripts/env.sh)
    end="$(date -d "+$1 hours +$minutes minutes" '+%Y-%m-%d %H:%M')"
    prepare_stop "$minutes" "Événement XP double pendant $1 h" "L'expérience des combats et des quêtes est doublée jusqu'au $end."
    (umask 022; printf 'RATE_XP=%s\nRATE_QUEST_XP=%s\nEVENT_END=%s\n' "$(awk -v r="$RATE_XP" 'BEGIN {print r * 2}')" \
        "$(awk -v r="${RATE_QUEST_XP:-1}" 'BEGIN {print r * 2}')" "$end" > "$EVENT_FILE")
    # Fin automatique, même après un redémarrage de la machine (Persistent=true rattrape une heure manquée)
    printf '[Unit]\nDescription=Fin de l événement XP double\n\n[Service]\nType=oneshot\nExecStart=%s xp-double fin\n' "$ROOT/scripts/server-linux.sh" \
        > /etc/systemd/system/dofus-event-end.service
    printf '[Unit]\nDescription=Fin de l événement XP double\n\n[Timer]\nOnCalendar=%s\nPersistent=true\n\n[Install]\nWantedBy=timers.target\n' "$end:00" \
        > /etc/systemd/system/dofus-event-end.timer
    systemctl daemon-reload; systemctl enable -q --now dofus-event-end.timer
    systemctl restart dofus; wait_ready
    echo "Événement en cours : XP $(sed -n 's/^RATE_XP=//p' "$EVENT_FILE") au lieu de $RATE_XP, jusqu'au $end" ;;
maintenance)
    case "${1:-}" in
    "") echo "Maintenance : $([[ -e "$MAINTENANCE" ]] && echo "OUI (seuls les maîtres de jeu entrent)" || echo non)" ;;
    on)
        minutes="${2:-5}"; [[ "$minutes" =~ ^[0-9]+$ ]] || die "délai en minutes : $minutes"
        mkdir -p -m 755 "$(dirname "$MAINTENANCE")"; touch "$MAINTENANCE"   # plus aucun joueur n'entre, dès maintenant
        mapfile -t players < <(online_players)
        kick=()
        for name in "${players[@]}"; do
            [[ "$(sql "SELECT PERMISSIONS FROM PLAYER JOIN ACCOUNT USING (ACCOUNT_ID) WHERE PLAYER_NAME = '$name'")" == 0 ]] && kick+=("$name")
        done
        if [[ ${#kick[@]} -gt 0 ]]; then
            rm -f "$CANCEL"
            gm "*msg --color C10000 **Maintenance dans $minutes min** : le serveur reste allumé mais seuls les maîtres de jeu pourront jouer. Finissez vos combats !" >/dev/null
            echo "${#kick[@]} joueur(s) prévenu(s), déconnectés dans $minutes min : ${kick[*]}. Pour annuler : maintenance off"
            for _ in $(seq 1 $((minutes * 60))); do [[ -e "$MAINTENANCE" ]] || die "annulé : maintenance coupée"; sleep 1; done
            for name in "${kick[@]}"; do gm "@$name kick Maintenance en cours, reviens un peu plus tard." >/dev/null 2>&1 || true; done
        fi
        echo "Maintenance : seuls les maîtres de jeu peuvent entrer (maintenance off pour rouvrir)" ;;
    off)
        rm -f "$MAINTENANCE"; echo "Maintenance finie : tout le monde peut entrer"
        if systemctl is-active -q dofus; then gm '*msg --color 009900 **Annonce :** fin de la maintenance, bon jeu !' >/dev/null || true; fi ;;
    *) die "maintenance on [minutes] | off" ;;
    esac ;;
logs-jeu)
    lines="${2:-100}"; [[ "$lines" =~ ^[0-9]+$ ]] || die "nombre de lignes : $lines"
    # Un nom de personnage devient son numéro : les lignes portent « player=<id>; », pas le nom
    text="${1:-}"; id="$([[ "$text" =~ ^[A-Za-z-]+$ ]] && sql "SELECT PLAYER_ID FROM PLAYER WHERE PLAYER_NAME = '$text'" || true)"
    [[ -z "$id" ]] || text="player=$id;"
    if [[ -n "$text" ]]; then grep -F -- "$text" "$SERVER/logs/game.log" | tail -n "$lines" || echo "Rien pour « $1 » aujourd'hui"
    else tail -n "$lines" "$SERVER/logs/game.log"; fi ;;
sauvegardes) ls -1sht "$BACKUPS" 2>/dev/null | tail -n +2 || echo "Aucune sauvegarde" ;;
journal) tail -n "${1:-30}" "$JOURNAL" 2>/dev/null || echo "Journal vide" ;;
*) sed -n '2,/^set -euo/p' "$0" | sed '$d'; exit 2 ;;
esac
