#!/usr/bin/env bash
# Teste scripts/deploy-server.sh sur une machine JETABLE (GitHub Actions : .github/workflows/en-ligne.yml) : installation, comptes,
# mise à jour sans perte, redémarrage après un plantage. Crée des comptes et tue le serveur : jamais sur un vrai serveur.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ "${GITHUB_ACTIONS:-}" == true ]] || { echo "REFUS : seulement sur une machine jetable de GitHub Actions" >&2; exit 1; }
HOST="$1"; S="./scripts/deploy-server.sh"
login() { python3 -I scripts/smoke-login.py "$1" "$2"; }
refused() { if login "$1" "$2"; then echo "ÉCHEC : $1 / $2 accepté" >&2; exit 1; fi; }   # « ! commande » n'arrête pas un script -e
characters() { $S "$HOST" comptes; }

$S "$HOST"
$S "$HOST" status | grep "^Version : [0-9a-fv]"   # version envoyée par deploy-server.sh
refused test test                          # pas de compte maître de jeu connu de tous
$S "$HOST" compte pierre motdepasse1
login pierre motdepasse1
refused pierre mauvais1
python3 -I - <<'PY'
import sys; sys.path.insert(0, "scripts")
from dofusbot import net
print("personnage créé et en jeu :", net.select_or_create(net.connect_game("pierre", "motdepasse1"), "Pierrot")[0])
PY
characters | grep Pierrot
echo "=== Maître du Jeu : annonce reçue dans le chat d'un joueur, liste des joueurs, expulsion"
if characters | grep -i maitre; then echo "ÉCHEC : le Maître du Jeu apparaît dans « comptes »" >&2; exit 1; fi
if $S "$HOST" compte maitre-du-jeu motdepasse1; then echo "ÉCHEC : compte du Maître du Jeu modifiable" >&2; exit 1; fi
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "Test du Gardien : l'arène à 21 h" -- \
    bash -c "$S $HOST en-ligne | grep -x Pierrot && $S $HOST annonce \"Test du Gardien : l'arène à 21 h\""
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "Pause café" -- $S "$HOST" expulser Pierrot Pause café
$S "$HOST" en-ligne | grep "^Joueurs connectés : 0"
$S "$HOST" mj pierre && characters | grep -i "pierre.*oui" && $S "$HOST" joueur pierre

echo "=== Mise à jour : personnages et mot de passe conservés"
$S "$HOST"
$S "$HOST" status | grep "^Version : [0-9a-fv]"   # version envoyée par deploy-server.sh
characters | grep Pierrot; python3 -I scripts/smoke-game.py pierre motdepasse1
ssh "$HOST" 'ls -l /var/backups/dofus /etc/dofus.env'

echo "=== Plantage : le serveur revient seul"
ssh "$HOST" 'pkill -9 -u dofus java'; sleep 4
for _ in $(seq 1 90); do login pierre motdepasse1 2>/dev/null && break; sleep 1; done
login pierre motdepasse1
$S "$HOST" compte pierre nouveau22; login pierre nouveau22; refused pierre motdepasse1

echo "=== Utilisateur avec sudo au lieu de root (OVH, Infomaniak), puis adresse retenue"
$S "$USER@127.0.0.1" status | grep "^Version"
$S comptes | grep Pierrot
$S journal | grep "compte pierre$"
if $S journal | grep -E "motdepasse1|nouveau22"; then echo "ÉCHEC : mot de passe dans le journal" >&2; exit 1; fi

echo "=== Rien d'autre n'est ouvert : la base n'écoute que sur la machine"
if ssh "$HOST" ss -Hltn | awk '{print $4}' | grep ':3306$' | grep -vE '^(127\.0\.0\.1|\[::1\]):'; then echo "ÉCHEC : base ouverte au réseau" >&2; exit 1; fi
if ssh "$HOST" journalctl -u dofus | grep DB_PASSWORD; then echo "ÉCHEC : mot de passe de la base dans les logs" >&2; exit 1; fi
$S "$HOST" status
echo "OK : déploiement vérifié"
