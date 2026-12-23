# Fin de jalon autonome (git sans friction)

L'humain ne connaît pas git : ne jamais lui demander « merge ? », « push ? » ni quelle branche utiliser.

## Modèle mental (à expliquer en une phrase si besoin)
Chaque session travaille dans un worktree isolé (`.claude/worktrees/…`, branche `claude/…`). `main` est la
référence : ce qui y est fait partie du projet. Une branche non fusionnée est du travail « en attente ».

## À la fin de chaque jalon vérifié (skill `jalon`)
1. Commit sur la branche du worktree (Conventional Commits, anglais).
2. **Fusionner dans `main` sans demander**, en fast-forward si possible
   (`git -C <racine du dépôt> merge --ff-only <branche>` ; sinon rebaser la branche sur `main` d'abord).
   Exception : un mod gameplay attend la validation en jeu de l'humain **avant** la fusion.
3. Version (demande de l'humain, 15/12/2026) : ligne dans `CHANGELOG.md` puis `./scripts/release.sh <niveau>` avant la fusion
   (skill `jalon`). Pousser `git push origin main --follow-tags` (autorisé par l'humain le 29/11/2026, à chaque jalon).
4. Serveur en ligne et zip des amis : `03-portee-et-mise-en-ligne.md`, section 2, sans attendre qu'on le demande.
5. Terminer par un état unique, en français : « `main` contient X ; rien en attente » ou la liste de ce qui attend.

## Au démarrage d'une session
- `git fetch`, puis comparer la branche à `main` ; si elle est en retard, la rebaser avant de travailler.
- Si l'humain demande « où on en est » : donner ce qui est dans `main`, ce qui est en cours, ce qui est périmé
  (worktrees sans commit unique = candidats au ménage).

## Ménage
- Un worktree dont la branche est entièrement dans `main` peut être supprimé **après accord** de l'humain.
- Une branche avec des commits absents de `main` : montrer son contenu avant toute décision, ne jamais la supprimer seul.
