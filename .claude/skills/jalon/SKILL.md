---
name: jalon
description: Clore un jalon de La Deuxième Flotte — vérifier (build, tests ciblés, smoke boot/login/jeu), contrôler que rien d'ignoré n'est commité, faire un commit Conventional Commits, mettre à jour la règle ou la doc concernée, fusionner et pousser `main`, mettre à jour le serveur en ligne et le zip des amis si besoin, puis s'arrêter avec une check-list de test manuel pour l'humain. À utiliser quand un jalon, un mod ou un correctif est terminé et doit être commité.
---

# Clore un jalon

Suivre les étapes dans l'ordre ; s'arrêter au premier échec et le diagnostiquer (preuves, pas d'hypothèse).

## 1. Vérifier
Selon ce qui a changé :

| Changement | Vérification minimale |
|---|---|
| Java (`server/src/**`) | `./scripts/test.sh 'ClasseTest1,ClasseTest2'` des classes touchées, puis `./scripts/build.sh -q` |
| Convertisseur / `mods/sql` | skill `reconstruire-donnees` (conversion + assertions + reset + boot) |
| Scripts / Makefile | exécuter le script ou la cible (sauf celles qui ouvrent le client : `make run`, `make client`, `make dofus`, `make flotte`, `make temporix`) |
| Confort, option, mod client, `flavors/**` | `make check-confort` ; feature testée dans **chaque** jeu (`dofus`, `flotte`, `temporix`…), tableau `docs/confort.md` à jour |
| Tout | `make restart` (ou `make smoke` serveur arrêté), puis `python3 -I scripts/smoke-login.py` et `python3 -I scripts/smoke-game.py` |

`make start` refuse de démarrer si les logs contiennent `FATAL` ou `Exception in thread` : lire `logs/server.log`.

## 2. Contrôler le contenu du commit
```bash
git status --short
git diff --stat
```
- Aucun chemin sous `client/`, `tools/`, `reference/`, `build/`, `logs/`, `server/target/`, `server/logs/`,
  ni `server/config.ini`, `*.db`, `*.zip`, `*.dmg`, `*.sol`. En cas de doute : `git check-ignore -v <chemin>`.
- Pas de secret, pas de mot de passe réel. Le compte `test`/`test` est local et documenté.
- `data/map-keys-recovered.csv` et `docs/conversion-report.md` **sont** versionnés : les inclure s'ils ont changé.

## 3. Documenter
- Nouveau piège : dans la règle du domaine (`.claude/rules/`, fichier ciblé par `paths:`), jamais dans `CLAUDE.md`.
- Feature, option ou clé de config : `docs/confort.md`, `docs/client-mods.md` ou `docs/flavors.md`. Commande : tête du script.
- `CLAUDE.md` : seulement ce qui sert à **toutes** les sessions (il est chargé en entier à chaque fois).
- Changement visible des joueurs ou de l'hébergeur (serveur, client, données, scripts d'hébergement) : une ligne `- …` en
  français simple sous `## À venir` de `CHANGELOG.md`, dans le commit du jalon. Pas pour la doc ou les règles d'agents seules.

## 4. Commiter
Un seul commit par jalon, message en anglais, Conventional Commits :
`feat(mod): …`, `feat(db): …`, `fix(db): …`, `docs: …`, `chore: …`. Corps : quoi + pourquoi + vérifications
faites. Terminer par la ligne d'attribution demandée par l'environnement. Puis `git log -1 --stat`.

Si `## À venir` a reçu une ligne, branche rebasée sur `main` : `./scripts/release.sh correctif|mineur|majeur` (règles en tête de `CHANGELOG.md` ; majeur
= personnages perdus ou anciens clients cassés : à éviter, demander avant). Il commite le numéro et pose le tag `vX.Y.Z`.

Puis, sans demander (`.claude/rules/01-fin-de-jalon-autonome.md`) : fusionner dans `main` en fast-forward et pousser
`git push origin main --follow-tags` (le tag crée la page de la version sur GitHub). Exception : un mod gameplay attend la
validation en jeu de l'humain **avant** la fusion et la version.

## 5. Mettre en ligne si besoin
Toujours vérifier, sans demander : `.claude/rules/03-portee-et-mise-en-ligne.md`, section 2 (version et jeu en ligne, déploiement, zip).

## 6. S'arrêter et rendre la main
Message à l'humain (en français) :
- ce qui est fait et **comment c'est vérifié** (sortie des tests/smoke, chiffres) ;
- ce qui **n'est pas** vérifiable sans client graphique ;
- l'état de `main` en une phrase (« `main` contient X ; rien en attente »), avec la version publiée ;
- les trois lignes **Jeux**, **Serveur en ligne**, **Zip des amis** (même règle, section 3) ;
- **en dernier, toujours**, une section « Comment tester » : étapes numérotées avec les commandes exactes
  (`make run` depuis le dossier du projet, compte `test`/`test`), carte/PNJ/monstre précis, gestes (clics,
  touches), résultat attendu, et comment revenir en arrière (cf. `.claude/rules/00-methode.md`) ;
- la question de validation avant le jalon suivant. **Aucun mod gameplay sans feu vert.**
