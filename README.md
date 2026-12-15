# La Deuxième Flotte

Serveur Dofus 1.29 privé et modifié, pour jouer entre amis. Trois jeux au choix : `dofus`, `flotte`, `temporix`.

## Tu as été invité ? Installe et joue

1. Demande à la personne qui t'invite : le **fichier zip** du jeu, un **nom de compte** et un **mot de passe**.
2. Décompresse le zip entièrement (Windows : clic droit, *Extraire tout*).
3. Lance le jeu :

| Ton ordinateur | Ce qu'il faut faire |
|---|---|
| **Windows** | double-clic sur `Jouer.bat` |
| **Mac** | ouvre le Terminal, tape `sh ` (avec l'espace), fais glisser `jouer.sh` dedans, Entrée |
| **Linux** | dans un terminal, depuis le dossier : `sh jouer.sh` |

4. Connecte-toi. Le premier lancement télécharge un petit lecteur (10 à 16 Mo) ; les suivants sont directs.

Écran bleu « Windows a protégé votre ordinateur » : *Informations complémentaires*, puis *Exécuter quand même*.

## Tu héberges ? Trois commandes

Il faut un petit serveur Linux loué (Ubuntu 24.04, 2 Go de mémoire) et son adresse, ici `203.0.113.7`.
Dans le dossier du projet, sur ton Mac :

```bash
./scripts/deploy-server.sh root@203.0.113.7                  # installe et démarre (relancer = mettre à jour)
./scripts/deploy-server.sh root@203.0.113.7 compte pierre    # crée un compte et affiche son mot de passe
./scripts/package-client.sh 203.0.113.7                      # prépare le zip à donner aux amis (dossier build/)
```

Arrêter, sauvegarder, voir qui joue, dépannage : [docs/en-ligne.md](docs/en-ligne.md).

## Jouer seul sur ce Mac

```bash
make temporix     # ou : make dofus, make flotte
```

Nouveautés de chaque version et quoi refaire pour mettre à jour : [CHANGELOG.md](CHANGELOG.md) · Réglages et confort : [docs/confort.md](docs/confort.md) · Mods du client : [docs/client-mods.md](docs/client-mods.md) · Les trois jeux : [docs/flavors.md](docs/flavors.md)

Le client Dofus appartient à Ankama : il n'est pas dans ce dépôt et ne doit pas être publié. Serveur basé sur [Araknemu](https://github.com/Arakne/Araknemu).
