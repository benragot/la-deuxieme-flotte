#!/usr/bin/env bash
# Fixe les permissions Araknemu d'un compte (ACCOUNT.PERMISSIONS, masque de bits de
# fr.quatrevieux.araknemu.common.account.Permission : ACCESS=1, SUPER_ADMIN=2, MANAGE_PLAYER=4,
# MANAGE_ACCOUNT=8, DEBUG=16). Toute permission non nulle = « maître de jeu » :
#   - le realm envoie le niveau MJ au client (GMLevel) -> Player.isAuthorized ;
#   - carte du monde : Maj + double-clic = téléportation (client MapExplorer -> BaM x,y -> GoToGeolocation),
#     hors combat et hors donjon ; console admin du client (Ctrl+²) ; canal de chat admin.
# Idempotent. Effet à la prochaine connexion du compte. Ne touche aucun autre compte ni personnage.
#   ./scripts/set-account-permissions.sh [compte] [masque]     (défauts : test 1)
set -euo pipefail
source "$(dirname "$0")/env.sh"

USER_NAME="${1:-test}"
MASK="${2:-1}"
[[ "$MASK" =~ ^[0-9]+$ && "$MASK" -le 31 ]] || { echo "masque invalide : $MASK (0 à 31)" >&2; exit 2; }
[[ "$USER_NAME" =~ ^[A-Za-z0-9_-]+$ ]] || { echo "nom de compte invalide : $USER_NAME" >&2; exit 2; }

id="$(mariadb -N "$DB_NAME" -e "SELECT ACCOUNT_ID FROM ACCOUNT WHERE USERNAME = '$USER_NAME'")"
[[ -n "$id" ]] || { echo "compte '$USER_NAME' introuvable dans $DB_NAME" >&2; exit 1; }
mariadb "$DB_NAME" -e "UPDATE ACCOUNT SET PERMISSIONS = $MASK WHERE ACCOUNT_ID = $id"
echo "Compte '$USER_NAME' (id $id) : PERMISSIONS = $(mariadb -N "$DB_NAME" -e "SELECT PERMISSIONS FROM ACCOUNT WHERE ACCOUNT_ID = $id")"
echo "Effet à la prochaine connexion (se déconnecter / reconnecter)."
