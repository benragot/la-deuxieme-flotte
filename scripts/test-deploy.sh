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
if characters | grep -iE "maitre-du-jeu|Arbite"; then echo "ÉCHEC : le Maître du Jeu apparaît dans « comptes »" >&2; exit 1; fi
if $S "$HOST" compte maitre-du-jeu motdepasse1; then echo "ÉCHEC : compte du Maître du Jeu modifiable" >&2; exit 1; fi
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "Test du Gardien : l'arène à 21 h" -- \
    bash -c "$S $HOST en-ligne | grep -x Pierrot && $S $HOST annonce \"Test du Gardien : l'arène à 21 h\""
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "Pause café" -- $S "$HOST" expulser Pierrot Pause café
$S "$HOST" en-ligne | grep "^Joueurs connectés : 0"
echo "=== Comptes : bannir (joueur connecté expulsé), débannir, serveur arrêté, infos, supprimer"
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "Triche" -- $S "$HOST" bannir pierre 1h Triche
refused pierre motdepasse1; $S "$HOST" infos-compte pierre | grep "Triche"
$S "$HOST" debannir pierre; login pierre motdepasse1
$S "$HOST" stop; $S "$HOST" bannir pierre 1j12h "Pas sage, l'ami"; $S "$HOST" start; refused pierre motdepasse1
$S "$HOST" debannir pierre; login pierre motdepasse1; $S "$HOST" infos-compte pierre | grep Pierrot
$S "$HOST" compte paul motdepasse2
python3 -I -c 'import sys, time; sys.path.insert(0, "scripts"); from dofusbot import net
c = net.connect_game("paul", "motdepasse2", host="127.0.0.1"); net.select_or_create(c, "Paulo"); c.send("GC1"); c.wait("GDM"); time.sleep(90)' &
HOLD=$!; sleep 8
if $S "$HOST" supprimer-compte paul; then echo "ÉCHEC : compte supprimé alors que Paulo est connecté" >&2; exit 1; fi
$S "$HOST" supprimer-compte paul --expulser | grep "Paulo"; kill $HOLD 2>/dev/null || true
refused paul motdepasse2
if characters | grep Paulo; then echo "ÉCHEC : Paulo existe encore" >&2; exit 1; fi
characters | grep Pierrot
echo "=== Personnages : fiche, kamas, restaurer, donner, débloquer, renommer, vider, supprimer"
$S "$HOST" fiche Pierrot | grep Pierrot
$S "$HOST" kamas Pierrot +5000 | grep " 5000 kamas"
saved="$($S "$HOST" sauvegarde | sed -n 's|^Sauvegarde : .*/||p')"; $S "$HOST" sauvegardes | grep "$saved"
$S "$HOST" kamas Pierrot -999999 | grep " 0 kamas"
$S "$HOST" restaurer-perso Pierrot "$saved"; $S "$HOST" fiche Pierrot | grep -w 5000
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "OAKO" -- \
    bash -c "$S $HOST debloquer Pierrot | grep Teleport && $S $HOST donner Pierrot 39 2"
if $S "$HOST" donner Pierrot 39; then echo "ÉCHEC : objet donné hors ligne" >&2; exit 1; fi
$S "$HOST" debloquer Pierrot | grep "prochaine connexion"
$S "$HOST" fiche Pierrot | grep "Petite Amulette du Hibou"
$S "$HOST" vider-inventaire Pierrot | grep "supprimé"; $S "$HOST" vider-banque pierre
$S "$HOST" renommer Pierrot Pierrette; characters | grep Pierrette; $S "$HOST" renommer Pierrette Pierrot
python3 -I -c 'import sys; sys.path.insert(0, "scripts"); from dofusbot import net
net.select_or_create(net.connect_game("pierre", "motdepasse1", host="127.0.0.1"), "Pierrou")'
characters | grep Pierrou; $S "$HOST" supprimer-perso Pierrou
if characters | grep Pierrou; then echo "ÉCHEC : Pierrou existe encore" >&2; exit 1; fi
characters | grep Pierrot; $S "$HOST" journal | grep "supprimer-perso Pierrou"
$S "$HOST" mj pierre && characters | grep -i "pierre.*oui" && $S "$HOST" joueur pierre

echo "=== Redémarrage annoncé : annulé, puis mené à terme ; le joueur connecté est prévenu"
waitlog() { for _ in $(seq 1 240); do grep -q "$2" "$1" 2>/dev/null && break; sleep 1; done; cat "$1"; grep -q "$2" "$1"; }
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "redémarrage annulé" -- \
    bash -c "($S $HOST redemarrer 1 > annule.log 2>&1 || echo CODE \$? >> annule.log) & sleep 10; $S $HOST annuler-redemarrage"
waitlog annule.log "CODE 1"; grep -q "annulé" annule.log
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "Redémarrage du serveur dans 1 min" -- \
    bash -c "$S $HOST redemarrer 1 > redemarrer.log 2>&1 &"
waitlog redemarrer.log "prêt en"
python3 -I scripts/smoke-game.py pierre motdepasse1

echo "=== Mise à jour annoncée au joueur connecté : personnages et mot de passe conservés"
python3 -I scripts/test-annonce.py pierre motdepasse1 Pierrot "Mise à jour du serveur" -- bash -c "DELAI=1 $S $HOST > maj.log 2>&1 &"
waitlog maj.log "compte par joueur"
$S "$HOST" status | grep "^Version : [0-9a-fv]"   # version envoyée par deploy-server.sh
characters | grep Pierrot; python3 -I scripts/smoke-game.py pierre motdepasse1
ssh "$HOST" 'ls -l /var/backups/dofus /etc/dofus.env'

echo "=== Retour à la version précédente : personnages conservés"
$S "$HOST" retour-version 0
characters | grep Pierrot; python3 -I scripts/smoke-game.py pierre motdepasse1

echo "=== Sauvegardes : rapatriées sur le « Mac » et vérifiées, puis toute la base restaurée"
saved="$($S "$HOST" sauvegarde | sed -n 's|^Sauvegarde : .*/||p')"
$S "$HOST" compte temoin motdepasse3; login temoin motdepasse3
$S "$HOST" rapatrier | grep "copiée"; test -s "backups/online/$saved"
sudo ./scripts/check-backup.sh "backups/online/$saved"
$S "$HOST" restaurer "$saved" 0
refused temoin motdepasse3; login pierre motdepasse1; characters | grep Pierrot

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

echo "=== Maintenance : joueur prévenu puis déconnecté et refusé (AlEm), maître de jeu accepté, sans redémarrage"
python3 -I scripts/test-annonce.py pierre nouveau22 Pierrot "Maintenance dans 1 min" -- bash -c "$S maintenance on 1 > maint.log 2>&1 &"
waitlog maint.log "seuls les maîtres de jeu peuvent entrer"
if out="$(login pierre nouveau22 2>&1)"; then echo "ÉCHEC : joueur accepté en maintenance" >&2; exit 1; fi; grep AlEm <<<"$out"
$S compte chef motdepasse4; $S mj chef; login chef motdepasse4; $S maintenance | grep OUI
$S maintenance off; login pierre nouveau22

echo "=== Événement XP double : taux doublé dans le serveur, fin programmée, puis fin avant l'heure"
xp() { ssh "$HOST" 'tr "\0" "\n" < /proc/$(systemctl show -p MainPID --value dofus)/environ | grep ^RATE_XP=' | grep -x "RATE_XP=$1"; }
xp 15
$S xp-double 2 0 | grep "XP 30 au lieu de 15"; xp 30; $S xp-double | grep "XP double jusqu"
ssh "$HOST" systemctl list-timers dofus-event-end.timer | grep dofus-event-end
$S xp-double fin 0; xp 15
if ssh "$HOST" test -e /etc/systemd/system/dofus-event-end.timer; then echo "ÉCHEC : minuteur de fin resté" >&2; exit 1; fi

echo "=== Surveillance"
$S sante | tee sante.txt; grep "^Joueurs connectés : 0" sante.txt; grep "^Dernière sauvegarde : araknemu" sante.txt; grep "^Erreurs sur 24 h" sante.txt
$S bilan | grep Pierrot
$S logs-jeu Pierrot 5 | grep "player="

echo "=== Rien d'autre n'est ouvert : la base n'écoute que sur la machine"
if ssh "$HOST" ss -Hltn | awk '{print $4}' | grep ':3306$' | grep -vE '^(127\.0\.0\.1|\[::1\]):'; then echo "ÉCHEC : base ouverte au réseau" >&2; exit 1; fi
if ssh "$HOST" journalctl -u dofus | grep DB_PASSWORD; then echo "ÉCHEC : mot de passe de la base dans les logs" >&2; exit 1; fi
$S "$HOST" status
echo "OK : déploiement vérifié"
