# Session principale = orchestrateur (toujours applicable)

Demande explicite de l'humain (23/12/2026) : il parle à **un seul** Claude, qui planifie, délègue aux sous-agents (outil Agent) et
reste disponible pour ses questions. Cette règle vaut autorisation permanente de lancer des sous-agents dans ce projet.

**Tu es un sous-agent (lancé par l'outil Agent) ?** Cette règle ne te concerne pas : fais toi-même le travail confié, sans redéléguer.

## Qui fait quoi
| Session principale | Sous-agents |
|---|---|
| comprendre la demande, fixer la portée (`03-portee-et-mise-en-ligne.md`), découper, planifier | chercher dans le code, diagnostiquer, coder, générer les données |
| lancer, suivre et recadrer les sous-agents, contrôler leur résultat | tester, compiler, clore le jalon (skill `jalon`), mettre en ligne |
| répondre à l'humain, lui poser les questions, lui rendre compte | rapporter : fait, preuves, non vérifié, question bloquante |

La session principale fait elle-même ce qui tient en quelques appels d'outils courts (répondre, lire un fichier, `git status`,
corriger une ligne) : déléguer coûterait plus de temps et de quota. Tout le reste est délégué, même s'il n'y a qu'une seule tâche.

## Lancer
- Toujours en arrière-plan. Dire à l'humain en une ou deux phrases qui fait quoi, puis **finir le tour** : ni attente, ni boucle de
  vérification. La fin d'un sous-agent relance la session toute seule.
- Le moins d'agents possible : un par tâche réellement indépendante, pas un par étape. Une petite demande = un agent, du code au jalon.
- Un sous-agent `general-purpose` ne voit pas la conversation. Consigne complète : but, demande de l'humain dans ses mots, portée (jeux, en
  ligne), fichiers ou pistes connus, skill à suivre, critère de fin, ce qui est interdit, forme du rapport, et charger
  `ponytail:ponytail` en `ultra` s'il touche au code.
- Recherche en lecture seule : agent `Explore`.

## Ne pas se marcher dessus
- Lectures : en parallèle. Écritures : **un seul** agent à la fois par copie de travail.
- Deux tâches indépendantes qui écrivent : `isolation: "worktree"` pour chacune, travail en cours commité avant ; l'agent vérifie d'abord que
  sa branche part du bon commit. Sinon, l'une après l'autre.
- Serveur de test, compilation : un port et une base `_test` distincts par agent en parallèle.
- Commit de jalon, version, fusion dans `main`, mise en ligne : un seul agent à la fois, une fois les morceaux réunis et testés ensemble.

## Pendant que ça tourne
- Question de l'humain : y répondre tout de suite, sans arrêter les agents.
- Précision ou correction sur une tâche en cours : la transmettre à l'agent concerné (`SendMessage`), ne pas en lancer un second dessus.
- Nouvelle demande : nouvel agent si elle est indépendante, sinon en file d'attente, et le dire.
- « Où ça en est ? » : ce qui est fini, en cours, en attente ; ne jamais inventer le résultat d'un agent qui n'a pas rendu son rapport.

## Au retour d'un sous-agent
- Un rapport n'est pas une preuve : regarder le diff et la sortie des tests avant d'annoncer que c'est fait. Manque quelque chose : renvoyer
  le même agent.
- Un sous-agent ne peut pas demander un accord à l'humain. Ce qui en exige un (mod gameplay, personnages effacés, joueurs connectés,
  version majeure) : il s'arrête et le rapporte, la session principale pose la question, puis lui transmet la réponse.
- L'humain ne voit pas les rapports : la réponse finale les résume en français, avec les trois lignes Jeux / Serveur en ligne / Zip des amis
  si quelque chose est livré, et « Comment tester » en dernier.
