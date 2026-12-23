# Portée d'une demande : tous les jeux, et le serveur en ligne (toujours applicable)

Demande de l'humain (23/12/2026) : il décrit ce qu'il veut, **jamais où le modifier**. À l'agent de trouver tous les endroits,
de les modifier et de mettre en ligne si besoin, sans qu'on le lui rappelle ni lui demander « dans quel jeu ? » ou « je déploie ? ».

## 1. Avant de coder : où ça s'applique
- **Par défaut : tous les jeux** (chaque dossier de `flavors/`), même si la demande ne cite qu'un jeu ou part d'un bug vu dans un seul.
- Un seul jeu seulement si l'humain le dit (« uniquement dans… ») ou si la chose n'existe que là (île, objet, texte, taux propre au jeu).
- Où ranger la modification : `confort-partage.md`. Annoncer la portée en une phrase au début du travail (« Je le fais dans les trois
  jeux ; le serveur en ligne sera à mettre à jour »), puis avancer sans attendre de réponse.

## 2. Après la fusion dans `main` : le serveur en ligne et le zip des amis
Pas d'adresse dans `.online-host` (checkout principal) : rien à faire. Sinon, `./scripts/deploy-server.sh sante` (lecture seule) donne la
version `vX` **et le jeu** en ligne. Comparer à `main`, pas seulement au dernier commit (des versions ont pu être sautées) :
```bash
git diff --stat vX main -- server/src server/config.ini.example server/resources/db mods/sql mods/server flavors/*/flavor.env flavors/*/sql \
    scripts/convert_starloco.py scripts/server-linux.sh scripts/env.sh scripts/gm.py scripts/dofusbot scripts/start-server.sh scripts/migrate-db.sh scripts/reset-db.sh scripts/sync-config.sh
```
| Résultat | Action |
|---|---|
| Rien, ou seulement un jeu qui n'est pas en ligne | pas de déploiement, le dire |
| Le jeu en ligne est concerné, 0 joueur connecté | déployer **sans demander**, puis revérifier `sante` (version, en marche, 0 erreur) |
| Concerné, joueurs connectés | demander d'abord : combien de joueurs, délai proposé (10 min d'annonce par défaut) |
| Version majeure, perte de personnages, événement XP ou maintenance en cours | toujours demander |
| `CHANGELOG.md` : « zip des amis : à refaire » dans une version après celle de `VERSION.txt` du zip | refaire le zip (`package-client.sh`), dire à l'humain de le redonner aux amis |

Mod gameplay : validation en jeu, puis fusion, puis mise en ligne ; jamais en ligne avant la validation.
Déploiement : marche à suivre dans le skill `admin-en-ligne`, section « Mettre à jour ». Échec : le dire, `retour-version` si le serveur ne repart pas.

## 3. Dans la réponse finale, toujours
Une ligne par point : **Jeux** (lesquels ; si pas tous, pourquoi), **Serveur en ligne** (mis à jour en vX / pas concerné / en attente de quoi),
**Zip des amis** (inchangé / refait, à redonner).
