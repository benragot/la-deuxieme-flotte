#!/usr/bin/env bash
# Numérote une version (règles en tête de CHANGELOG.md) à partir de la section « ## À venir » de CHANGELOG.md :
#   ./scripts/release.sh correctif|mineur|majeur
# Ajoute le titre « ## vX.Y.Z — date » et la ligne « zip des amis » (à refaire si le client a changé depuis la version
# précédente), commite « chore(release): vX.Y.Z » et pose le tag. Ensuite, depuis main : git push origin main --follow-tags ;
# GitHub crée alors la page de la version (.github/workflows/release.yml). Aucun fichier joint : le client d'Ankama et le seed
# ne se publient pas.
set -euo pipefail
source "$(dirname "$0")/env.sh"
cd "$ROOT"
die() { echo "ERREUR : $*" >&2; exit 1; }
LEVEL="${1:-}"
[[ "$LEVEL" =~ ^(correctif|mineur|majeur)$ ]] || { sed -n '2,3p' "$0"; exit 2; }
[[ -z "$(git status --porcelain --untracked-files=no)" ]] || die "modifications non commitées"
upcoming() { awk '/^## À venir/{f=1; next} /^## /{f=0} f' CHANGELOG.md; }
upcoming | grep -q '^- ' || die "rien sous « ## À venir » dans CHANGELOG.md (une ligne « - … » par changement)"

git fetch -q --tags origin 2>/dev/null || true
LAST="$(git tag -l 'v[0-9]*' --sort=-v:refname | head -1)"
IFS=. read -r MA MI CO <<<"${LAST:-v0.0.0}"; MA="${MA#v}"
case "$LEVEL" in
    majeur) NEW="v$((MA + 1)).0.0" ;;
    mineur) NEW="v$MA.$((MI + 1)).0" ;;
    correctif) NEW="v$MA.$MI.$((CO + 1))" ;;
esac
# Ce dont dépend le zip des amis (scripts/package-client.sh) ; large exprès : un zip refait pour rien vaut mieux qu'un oublié
if [[ -n "$LAST" ]] && git diff --quiet "$LAST" HEAD -- mods/client flavors 'scripts/*client*' scripts/swf.py scripts/flavor_maps.py; then
    ZIP="inchangé, les amis gardent le leur"
else
    ZIP="**à refaire** (\`./scripts/package-client.sh <adresse>\`) et à redonner"
fi
awk -v head="## $NEW — $(date +%F)" -v zip="Pour mettre à jour : relancer \`./scripts/deploy-server.sh root@…\` ; zip des amis : $ZIP." \
    '/^## À venir/ {print; print ""; print head; print ""; print zip; next} {print}' CHANGELOG.md > CHANGELOG.md.new
mv CHANGELOG.md.new CHANGELOG.md
git commit -q -m "chore(release): $NEW" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -- CHANGELOG.md
git tag -a "$NEW" -m "$NEW"
echo "OK : $NEW (après ${LAST:-aucune}) ; zip des amis : $ZIP"
