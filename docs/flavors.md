# Flavors : plusieurs jeux sur un seul moteur

Une *flavor* est un jeu complet construit sur le même moteur (serveur Araknemu + client Flash 1.29 patché) :
`dofus` (Dofus 1.29 moddé, par défaut) et `flotte` (La Deuxième Flotte, conversion totale post-apo maritime).

## Principe
- **Un seul code**, sur `main` : `server/` (Java), `mods/client/as2/`, `scripts/`. Pas de branche par jeu.
- **Un calque par jeu** dans `flavors/<jeu>/` : réglages, données SQL, surcharges des mods client
  (plus tard : textes du client et contenu écrit en YAML).
- **Une base et un client par jeu** : les personnages ne se mélangent jamais ; changer de jeu =
  `make dofus` ou `make flotte` (fenêtre du jeu fermée) : arrêt du serveur si c'est l'autre jeu, choix du jeu,
  client créé s'il manque, démarrage, ouverture du client. Briques séparées : `make stop`, `make use F=…`, `make start`.
- Toute nouvelle mécanique moteur est une option de config au **défaut neutre** ; chaque jeu l'active ou non
  dans son `flavor.env`. Une amélioration du moteur profite donc aux deux jeux.

## Contenu d'une flavor
| Fichier | Rôle |
|---|---|
| `flavor.env` | `DB_NAME`, `CLIENT_DIR`, `FLAVOR_TITLE`, rates et options moteur (`: "${VAR:=valeur}"`) |
| `client.env` | surcharges de `mods/client/mods.env` (`KEY=valeur`), appliquées par `patch-client.sh` |
| `sql/*.sql` | appliqués par `reset-db.sh` après le seed StarLoco et `mods/sql/` (idempotents, jamais ACCOUNT/PLAYER) |
| `content/`, `lang/` | réservés : contenu en YAML et textes du client (étapes suivantes) |

| Jeu | Base | Client |
|---|---|---|
| `dofus` | `araknemu_clean` | `client/` |
| `flotte` | `araknemu_flotte` | `build/clients/flotte/` (clone APFS de `client/`, quasi sans place disque) |

## Feuille de route de La Deuxième Flotte sur ce moteur
| Idée du pitch | Ce que le moteur sait déjà faire | Travail à prévoir |
|---|---|---|
| Combat PA/PM/PO/ligne de vue/poussée, IA | natif | données |
| Îles par tranche de niveau | cartes 1.29 existantes, renommées | données + textes du client ; nouvelles cartes graphiques = plus tard |
| Monstres, sorts, objets humoristiques | tables SQL + textes ; graphismes existants réutilisés | données + textes |
| Panoplies | natif | données |
| Donjons à clef (3-4 salles + boss) | `REM_OBJECT` + `TELEPORT` (déjà utilisé) | données ; boss = sorts/IA |
| Craft des clefs et équipements | à vérifier dans Araknemu | moteur, commun aux deux jeux |
| Navire-Base (banque, atelier, carte) | une carte + PNJ banquier (corrigé) | données ; atelier dépend du craft |
| Îles débloquées par améliorations du navire | conditions PNJ non évaluées | moteur : évaluer les conditions (commun) |
| Fruits d'Écho (passif + sort signature) | emplacements Dofus du 1.29 | moteur : effet « l'objet donne un sort » + passifs (option neutre) |

Prochaines briques d'outillage : `scripts/patch-client-lang.py` (textes du client par jeu : SWF de langue
régénérés avec un numéro de version propre + `versions.swf`), puis `scripts/build_flavor.py` (YAML -> SQL + textes,
avec les mêmes contrôles que `convert_starloco.py`).
