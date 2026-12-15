---
name: diagnostic-jeu
description: Diagnostiquer un problème signalé par l'humain en jeu (texte « undefined », carte noire, PNJ muet, sort ou action sans effet, déconnexion, valeur fausse) à partir des logs serveur, des paquets réseau réels et du code Java, sans jamais lancer le client graphique. À utiliser quand l'humain décrit un bug observé dans le client Dofus.
---

# Diagnostiquer un bug vu en jeu

Jamais de client graphique : c'est l'humain qui reproduit. Nous lisons les preuves.

## 1. Classer le symptôme (premières pistes, à confirmer)
| Symptôme | Piste prioritaire |
|---|---|
| Noms « undefined » (monstres, sorts, objets) | `patch-client-lang-versions.py --check`, puis fichier absent des `VERSIONS` d'`ANKXTRASO.sol` = bug de chargement client ; cache périmé en dernier (`.claude/rules/client-flash.md`) |
| Comportement d'interface bizarre (chat, fenêtres) | Bug du client 1.29.1 sous Flash Player 32 → `scripts/as2-dis.py` + méthode de `.claude/rules/client-flash.md` |
| « Vous ne possédez pas ce sort » | Sort affiché par le client mais absent de `PLAYER_SPELL` (`Im1169`) → `create-character.py --spells-only` |
| Carte noire / pas de chargement | Carte absente ou `mapData` incompatible → `docs/conversion-report.md`, skill `reconstruire-donnees` |
| Action sans effet, PNJ muet | Paquet non géré (`UndefinedPacketException`) ou réponse PNJ sans action |
| Déconnexion | Exception côté serveur dans `logs/server.log` ; aucune erreur à l'entrée en jeu = objet inconnu du client dans l'inventaire (`.claude/rules/conversion-donnees.md`) |
| Chiffre faux (XP, pods, drop) | Config (`Rates :` au démarrage, `flavors/<jeu>/flavor.env`), puis calcul Java |

Pièges déjà connus, à lire selon le symptôme : `client-flash.md`, `serveur-java.md`, `conversion-donnees.md`, `flavors.md`
(`.claude/rules/`).

## 2. Collecter les preuves
```bash
make status
grep -nE "ERROR|WARN|Exception" logs/server.log | tail -30
```
Paquets de jeu, combats compris : toujours enregistrés, lire `server/logs/game.log` du checkout principal autour du
moment (Recv `<<` = client, Send `>>` = serveur ; jours passés : `zgrep` sur `server/logs/AAAA-MM/game-*.log.gz`).
Ignorer les paquets bénins listés dans `CLAUDE.md` (`Ak0`, `Ag`, `CWJ`, `CWV`, `ScreenInfo`).

**Bug signalé par un ami sur le serveur en ligne** (skill `admin-en-ligne`) : mêmes preuves, lues à distance depuis le dossier du projet :
```bash
./scripts/deploy-server.sh sante                   # erreurs des 24 h (paquets bénins filtrés), mémoire, joueurs
./scripts/deploy-server.sh logs                    # sortie du serveur (journalctl)
./scripts/deploy-server.sh logs-jeu Pierrot 300    # paquets de ce joueur (server/logs/game.log du serveur)
./scripts/deploy-server.sh fiche Pierrot           # état du personnage en base
```
Le code est le même que sur le Mac : reproduire ensuite sur un serveur de test local (`test-server.sh`) avant de corriger.

## 3. Remonter au code
- Paquet entrant → parseur dans `server/src/main/java/fr/quatrevieux/araknemu/network/game/in/**`
  → handler dans `game/handler/**` → service métier.
- Donnée → requête SQL sur `araknemu_clean` et comparaison avec le dump StarLoco.
- Fichiers client (lecture seule autorisée) : `client/data/maps`, `client/data/lang` pour comparer.

## 4. Conclure
- Expliquer la cause avec la preuve (ligne de log, paquet, extrait de code) avant de corriger.
- Correctif serveur → skill `mod-gameplay` ou `reconstruire-donnees` ; correctif client → donner la
  procédure exacte à l'humain (client fermé), ne pas toucher aux fichiers pendant que Flash tourne.
- Reprendre le mode normal : `make restart` si on était en debug.
- Si c'est un nouveau piège, l'ajouter à la règle du domaine (`.claude/rules/`), pas à `CLAUDE.md`.
