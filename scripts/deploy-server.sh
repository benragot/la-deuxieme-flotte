#!/usr/bin/env bash
# Installe, met à jour et pilote depuis ce Mac le serveur en ligne (Linux, accès SSH en root, ou ubuntu@… avec sudo). Guide : docs/en-ligne.md
#   ./scripts/deploy-server.sh ubuntu@203.0.113.7                installe, ou met à jour sans toucher aux personnages
#   ./scripts/deploy-server.sh ubuntu@203.0.113.7 compte pierre  toute commande de scripts/server-linux.sh
#   ./scripts/deploy-server.sh compte pierre                     même chose avec l'adresse retenue (.online-host, jamais commité)
#   ./scripts/deploy-server.sh rapatrier                         copie les nouvelles sauvegardes du serveur dans backups/online/
# Jeu envoyé : le jeu actif, ou FLAVOR=<jeu>. SERVER_IP : adresse donnée aux joueurs si elle diffère de celle de la connexion.
# Mise à jour avec des joueurs connectés : prévenus dans le chat, arrêt 10 min après l'envoi (DELAI=<minutes>, 0 = tout de suite).
# --package <fichier.tgz> au lieu de l'adresse : prépare seulement l'archive.
set -euo pipefail
source "$(dirname "$0")/env.sh"
# Adresse retenue dans le checkout principal (les worktrees la partagent), hors du dépôt public
HOST_FILE="$(cd "$(git -C "$ROOT" rev-parse --path-format=absolute --git-common-dir 2>/dev/null || echo "$ROOT/.git")/.." && pwd)/.online-host"
if [[ "${1:-}" == *@* ]]; then
    HOST="$1"; shift
    [[ "$(cat "$HOST_FILE" 2>/dev/null)" == "$HOST" ]] || { echo "$HOST" > "$HOST_FILE"; echo "(adresse retenue : $HOST)"; }
elif [[ "${1:-}" == --package ]]; then HOST=--package; shift
elif [[ -s "$HOST_FILE" ]]; then HOST="$(cat "$HOST_FILE")"
else sed -n '2,9p' "$0"; exit 2; fi
# OVH, Infomaniak… : pas de root direct, l'utilisateur fourni a sudo sans mot de passe
SUDO=""; [[ "$HOST" == --package || "$(ssh -G "$HOST" | awk '$1 == "user" {print $2}')" == root ]] || SUDO="sudo -n"
SEED="${SEED:-$ROOT/build/seed-araknemu.sql}"

package() {   # archive sur la sortie standard : uniquement ce que le serveur exécute
    local jar
    jar="$(cd "$ROOT" && ls -1t server/target/araknemu-*-jar-with-dependencies.jar 2>/dev/null | head -1)"
    [[ -n "$jar" ]] || { echo "JAR absent : ./scripts/build.sh" >&2; return 1; }
    [[ -f "$SEED" ]] || { echo "Données de jeu absentes : $SEED (python3 -I scripts/convert_starloco.py)" >&2; return 1; }
    # Sans COPYFILE_DISABLE, macOS ajoute des fichiers « ._x.sql » que reset-db.sh exécuterait
    (cd "$ROOT" && COPYFILE_DISABLE=1 tar --no-xattrs -czf - "$jar" server/config.ini.example server/scripts server/resources/db \
        scripts/*.sh scripts/gm.py scripts/dofusbot/__init__.py scripts/dofusbot/net.py mods/sql mods/server flavors/*/flavor.env flavors/*/sql -C "$(dirname "$SEED")" "$(basename "$SEED")")
}

if [[ "$HOST" == --package ]]; then package > "$1"; exit; fi
if [[ "${1:-}" == rapatrier ]]; then   # sur ce Mac : l'hébergeur peut perdre le serveur et ses sauvegardes
    DEST="$(dirname "$HOST_FILE")/backups/online"; mkdir -p -m 700 "$DEST"; n=0
    for f in $(ssh "$HOST" "$SUDO ls /var/backups/dofus"); do
        [[ "$f" =~ ^[A-Za-z0-9_.-]+[.]sql[.]gz$ && ! -s "$DEST/$f" ]] || continue
        (umask 077; ssh "$HOST" "$SUDO cat /var/backups/dofus/$f" > "$DEST/$f.part") && mv "$DEST/$f.part" "$DEST/$f"; n=$((n + 1))
    done
    echo "$n nouvelle(s) sauvegarde(s) copiée(s) dans $DEST ($(ls "$DEST" | grep -c 'sql.gz$') au total)"
    echo "Vérifier la plus récente : ./scripts/check-backup.sh \"$DEST/$(ls -1t "$DEST" | head -1)\""
    exit
fi
if [[ $# -gt 0 ]]; then
    exec ssh "$HOST" "$SUDO /opt/dofus/scripts/server-linux.sh$(printf ' %q' "$@")"
fi
remote() { ssh "$HOST" "$SUDO bash -c $(printf %q "$1")"; }

SERVER_IP="${SERVER_IP:-$(ssh -G "$HOST" | awk '$1 == "hostname" {print $2}')}"
VERSION="$(project_version)"
echo "==> Envoi du jeu $FLAVOR ($FLAVOR_TITLE), version $VERSION, vers $HOST (environ 60 Mo)"
TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT
package > "$TMP"
# Nouveau dossier complet avant l'échange : un envoi coupé laisse l'ancienne version intacte. Les logs suivent.
remote 'set -e; rm -rf /opt/dofus.new; mkdir -p /opt/dofus.new/build; tar xzf - --no-same-owner -C /opt/dofus.new; mv /opt/dofus.new/*.sql /opt/dofus.new/build/seed-araknemu.sql' < "$TMP"
remote "echo $(printf %q "$VERSION") > /opt/dofus.new/VERSION"   # le serveur n'a pas git : status lit ce fichier
# Joueurs prévenus seulement une fois l'envoi réussi ; script de la nouvelle version (l'ancienne peut ne pas l'avoir)
ZIP_NOTE=""
if awk -v v="## ${VERSION%%-*} " 'index($0, v) == 1 {f=1; next} /^## /{f=0} f' "$ROOT/CHANGELOG.md" | grep -q "zip des amis : \*\*à refaire"; then
    ZIP_NOTE="Nouveau client à récupérer auprès de l'hôte."
fi
remote "if [ -f /etc/dofus.env ] && systemctl is-active -q dofus; then /opt/dofus.new/scripts/server-linux.sh prevenir-arret ${DELAI:-10} $(printf %q "Mise à jour du serveur ($VERSION)") $(printf %q "$ZIP_NOTE"); fi"
remote "set -e; systemctl stop dofus 2>/dev/null || true
if [ -d /opt/dofus/server/logs ]; then mv /opt/dofus/server/logs /opt/dofus.new/server/logs; fi
rm -rf /opt/dofus.old; if [ -d /opt/dofus ]; then mv /opt/dofus /opt/dofus.old; fi; mv /opt/dofus.new /opt/dofus
FLAVOR=$(printf %q "$FLAVOR") SERVER_IP=$(printf %q "$SERVER_IP") /opt/dofus/scripts/server-linux.sh install"
cat <<MSG

Crée maintenant un compte par joueur :
  ./scripts/deploy-server.sh compte pierre
Puis le client à leur donner :
  ./scripts/package-client.sh $SERVER_IP
MSG
