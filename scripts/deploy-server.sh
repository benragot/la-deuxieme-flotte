#!/usr/bin/env bash
# Installe, met à jour et pilote depuis ce Mac le serveur en ligne (Linux, accès SSH en root). Guide : docs/en-ligne.md
#   ./scripts/deploy-server.sh root@203.0.113.7                  installe, ou met à jour sans toucher aux personnages
#   ./scripts/deploy-server.sh root@203.0.113.7 compte pierre    toute commande de scripts/server-linux.sh
# Jeu envoyé : le jeu actif, ou FLAVOR=<jeu>. SERVER_IP : adresse donnée aux joueurs si elle diffère de celle de la connexion.
# --package <fichier.tgz> au lieu de l'adresse : prépare seulement l'archive.
set -euo pipefail
source "$(dirname "$0")/env.sh"
HOST="${1:-}"; [[ -n "$HOST" ]] || { sed -n '2,6p' "$0"; exit 2; }
SEED="${SEED:-$ROOT/build/seed-araknemu.sql}"

package() {   # archive sur la sortie standard : uniquement ce que le serveur exécute
    local jar
    jar="$(cd "$ROOT" && ls -1t server/target/araknemu-*-jar-with-dependencies.jar 2>/dev/null | head -1)"
    [[ -n "$jar" ]] || { echo "JAR absent : ./scripts/build.sh" >&2; return 1; }
    [[ -f "$SEED" ]] || { echo "Données de jeu absentes : $SEED (python3 -I scripts/convert_starloco.py)" >&2; return 1; }
    # Sans COPYFILE_DISABLE, macOS ajoute des fichiers « ._x.sql » que reset-db.sh exécuterait
    (cd "$ROOT" && COPYFILE_DISABLE=1 tar --no-xattrs -czf - "$jar" server/config.ini.example server/scripts server/resources/db \
        scripts/*.sh mods/sql mods/server flavors/*/flavor.env flavors/*/sql -C "$(dirname "$SEED")" "$(basename "$SEED")")
}

if [[ "$HOST" == --package ]]; then package > "$2"; exit; fi
shift
if [[ $# -gt 0 ]]; then
    exec ssh "$HOST" "/opt/dofus/scripts/server-linux.sh$(printf ' %q' "$@")"
fi

SERVER_IP="${SERVER_IP:-$(ssh -G "$HOST" | awk '$1 == "hostname" {print $2}')}"
VERSION="$(project_version)"
echo "==> Envoi du jeu $FLAVOR ($FLAVOR_TITLE), version $VERSION, vers $HOST (environ 60 Mo)"
TMP="$(mktemp)"; trap 'rm -f "$TMP"' EXIT
package > "$TMP"
# Nouveau dossier complet avant l'échange : un envoi coupé laisse l'ancienne version intacte. Les logs suivent.
ssh "$HOST" 'set -e; rm -rf /opt/dofus.new; mkdir -p /opt/dofus.new/build; tar xzf - --no-same-owner -C /opt/dofus.new; mv /opt/dofus.new/*.sql /opt/dofus.new/build/seed-araknemu.sql' < "$TMP"
ssh "$HOST" "echo $(printf %q "$VERSION") > /opt/dofus.new/VERSION"   # le serveur n'a pas git : status lit ce fichier
ssh "$HOST" "set -e; systemctl stop dofus 2>/dev/null || true
if [ -d /opt/dofus/server/logs ]; then mv /opt/dofus/server/logs /opt/dofus.new/server/logs; fi
rm -rf /opt/dofus.old; if [ -d /opt/dofus ]; then mv /opt/dofus /opt/dofus.old; fi; mv /opt/dofus.new /opt/dofus
FLAVOR=$(printf %q "$FLAVOR") SERVER_IP=$(printf %q "$SERVER_IP") /opt/dofus/scripts/server-linux.sh install"
cat <<MSG

Crée maintenant un compte par joueur :
  ./scripts/deploy-server.sh $HOST compte pierre
Puis le client à leur donner :
  ./scripts/package-client.sh $SERVER_IP
MSG
