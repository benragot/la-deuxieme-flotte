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
| Îles par tranche de niveau | cartes 1.29 existantes, isolées, retournées en miroir, décor remplacé (`build_flavor.py`, `flavor_maps.py`) ; carte du monde dessinée (`build_flavor_worldmap.py`) | fait pour l'île 1 ; cartes dessinées de zéro = plus tard |
| Monstres, sorts, objets humoristiques | tables SQL + mod de textes client ; graphismes existants réutilisés | monstres et sorts faits pour l'île 1 ; objets à faire |
| Panoplies | natif | données |
| Donjons à clef (3-4 salles + boss) | `REM_OBJECT` + `TELEPORT` (déjà utilisé) | données ; boss = sorts/IA |
| Craft des clefs et équipements | à vérifier dans Araknemu | moteur, commun aux deux jeux |
| Navire-Base (banque, atelier, carte) | une carte + PNJ banquier (corrigé) | données ; atelier dépend du craft |
| Îles débloquées par améliorations du navire | conditions PNJ non évaluées | moteur : évaluer les conditions (commun) |
| Fruits d'Écho (passif + sort signature) | emplacements Dofus du 1.29 | moteur : effet « l'objet donne un sort » + passifs (option neutre) |

## Contenu d'un jeu : `scripts/build_flavor.py` (30/11)
Le contenu jouable est décrit en JSON dans `flavors/<jeu>/content/<île>.json` (le dossier de design d'origine,
en Markdown, est rangé à côté). `python3 -I scripts/build_flavor.py [--flavor flotte] [--check]` le compile en :

| Sortie (générée, versionnée) | Rôle |
|---|---|
| `flavors/<jeu>/sql/100-<île>.sql` | serveur : départ des classes (`PLAYER_RACE`, seule table `PLAYER*` permise), île isolée (sorties vers le monde Dofus coupées, conditions retirées, PNJ et monstres d'origine retirés), **liens manquants entre cartes voisines** (calculés sur les cases praticables), noms de zones, objets et panoplies, PNJ et dialogues, sorts, monstres, récompenses et drops, groupes |
| `flavors/<jeu>/client/as2/70-flavor-texts.as` | client : mod `MOD_FLAVOR_TEXTS` (activé dans `flavors/<jeu>/client.env`) qui répond à `DofusTranslator#getMonstersText`, `getSpellText`, `getItemUnicText`, `getItemSetText`, `getNonPlayableCharactersText`, `getDialogQuestionText`, `getDialogResponseText`, `getMapSubAreaText`, `getMapAreaText` pour les identifiants du jeu ; `getMapText` (coordonnées propres de l'île), `getMapAreaInfos` (super-zone du jeu → carte du monde), et retourne l'image de fond des cartes en miroir (`MapHandler#build`) |

Fichiers de carte et carte du monde (client du jeu seulement, jamais `client/`) :

| Outil | Rôle |
|---|---|
| `scripts/flavor_maps.py` | bibliothèque du miroir (cases, pentes `1 + coins O=1 N=2 E=4 S=8`, rotations/retournements des calques, placements de combat, directions) et du remplacement de décor ; en outil (`--flavor --client`, appelé par `patch-client.sh`), écrit `data/maps/<id>_<date>.swf` **en clair** à partir des lignes `UPDATE maps SET mapData` du SQL généré et de l'en-tête du fichier d'origine (`…X.swf` : fond, musique). Le serveur envoie une clé vide (`GDM|id|date|`) : le client charge le fichier sans « X » |
| `scripts/gfx_bounds.py` | taille (boîte englobante, ancrage sur la case) des objets de décor `clips/gfx/o*.swf`, lue dans les SWF sans rendu ; `python3 -I scripts/gfx_bounds.py --client client 111 1178` ; utilisée par le garde-fou `check_decor` |
| `scripts/build_flavor_worldmap.py` | dessine la carte du monde (Pillow : lancer **sans** `-I`) et l'écrit en `flavors/<jeu>/client/files/clips/maps/<super-zone>.swf` (versionné, copié dans le client par `patch-client.sh`) : symboles `i_j` = morceaux de 15 x 15 cartes, 600 x 345 px (40 x 23 par carte) ; `--preview fichier.png` |

Règles : identifiants propres au jeu (monstres et sorts 5001+, objets 50001+, panoplies 501+, PNJ 9001+, questions et
réponses 90101+, groupes 90001+) ; sprites et races empruntés à des monstres du client (`gfx_from`, `race_from`),
animations à des sorts existants (`sprite_from`), icônes à des objets (`icon_from`), apparences à des PNJ (`look_from`) ; IA = script Groovy
`server/scripts/ai/<Nom>.groovy` (nom = classe en majuscules, 12 caractères max), rechargé à chaque combat.
Les cartes et déclencheurs d'origine sont lus dans la base de référence `araknemu_clean` (`--source-db`) pour que la
sortie reste déterministe. Assertions : sorts/monstres/groupes référencés existants, IA présentes, groupes sur l'île.

Après une modification du contenu : `python3 -I scripts/build_flavor.py`, `python3 scripts/build_flavor_worldmap.py`
(si l'île change de forme ou de nom), puis (serveur de ce jeu arrêté) `FLAVOR=flotte make reload-data` ; le client
est mis à jour par `make flotte` (re-patch automatique dès qu'un fichier de `mods/client`, `flavors/<jeu>/client*`
ou `flavors/<jeu>/sql` est plus récent que son `loader.swf`).

### Île 1 : l'Île de la Ferraille (`content/ile-de-la-ferraille.json`)
- Cartes : l'ancienne île des Wabbits (sous-zone 161, 35 cartes), **retournée gauche-droite** (1/12) : chaque carte
  en miroir, l'île entière aussi, nouvelles coordonnées x -2..2 / y -4..4 (`origin` [24, -6] : x = 24 - x d'origine,
  y = y d'origine + 6). Décor rappelant les Wabbits remplacé (`decor` : statues -> tour à canon / épave, maison
  Wabbit -> maison, murets à oreilles -> rochers, carottes -> caisses / tonneaux, piliers -> fourneau de métal ;
  repérés par leur part d'usage dans les sous-zones Wabbit, choix vérifiés sur des planches ffdec). Les cases du
  JSON (départ, PNJ) sont celles des cartes finales. Départ et respawn : plage sud, carte 819 (0,3) case 175.
  73 liens d'origine + 39 liens générés (les cartes 803/804 étaient inaccessibles, le passage 831 -> 830 exigeait
  l'objet 960) ; vérifié : les 119 déclencheurs partent et arrivent sur des cases praticables, 35/35 cartes
  atteignables depuis le départ, bot 12/12 combats sur 33 cartes.
- Carte du monde : super-zone 10 « L'Archipel de la Coupure » (`AREA.SUPERAREA_ID` = 10 : la téléportation MJ par
  la carte cherche dans cette super-zone), `clips/maps/10.swf` dessiné (île, zones, épave, village, casse d'Yvon,
  îles inconnues dans la brume).
- Zones (sud -> nord) : village sans monstre (y -4..-2) ; Plage aux Pious (y -5, 1 Piou par groupe : un niveau 1
  gagne, deux Pious le battent) ; Dunes de la Casse (Pious + Rats) ; Cimetière des Coques (Rats, Crabes, Marmites) ;
  Parvis des Vis-Sans-Fin (Crabes, Marmites, Écrous-Batons) ; Yvon Rouiller et sa garde sur la carte 825 (pointe
  nord) en attendant le donjon.
- IA : `FerKiter` (Piou : tire puis recule), `FerRusher` (Rat : retrait PA puis morsure, ne recule pas), `FerTank`
  (Crabe : bouclier, se colle), `FerHealer` (Marmite : soigne sous 65 %, repousse au contact), `FerPusher`
  (Écrou-Baton : poussée, graissage), `FerYvon` (bouclier sous 90 %, invoque un Rat s'il a moins de 2 alliés).
- Objets (34, ids 50001-50034, extraits du dossier de design) : 12 ressources, 2 consommables (soin hors combat),
  la clef, les voiles, 4 armes, 13 équipements, 2 panoplies (501 Goudron-et-Plumes, 502 Brico-Lourd), le Fruit du
  Coup-de-Boulon (type Dofus, sans effet pour l'instant). Drops des monstres = taux et prospection du design.
- PNJ : Jean-Marteau de la Bricole (plage d'arrivée, 819 case 146) et Gertrude du Dégrippant (village, 832 case 256),
  répliques du design et texte d'introduction de leur quête.
- Panoplies (1/12, hors dossier de design) : Soudeur Fou (intelligence, niv. 11-14, pièces rouges du Piou Rouge,
  avec l'Amulette Louche-Chaude) et Marée Noire (chance, niv. 13-17, pièces bleues du Piou Bleu, avec l'Anneau
  Rondelle-du-Bonheur) ; +1 PA à 5 pièces. Pièces en drop sur Marmite, Écrou-Baton et Yvon.
- Décor remplacé : garde-fous de taille et de blocage dans `build_flavor.py` (`check_decor`, `unblock_paths`,
  `check_layout`), tailles des objets par `scripts/gfx_bounds.py`.
- Drops provisoires (1/12) : faute de craft, les 19 objets prévus par recette (équipements, armes, consommables,
  clé, voiles) tombent du monstre de leur niveau, à 1-5 % avant le ×20 (`_drops_sans_craft` du JSON). À retirer
  avec l'arrivée du craft.
- Pas encore faits : quêtes suivies (Araknemu ne gère pas les quêtes), craft (pas de métiers), conditions d'objets,
  donjon en 4 salles, mécanique « tôle cassée contre un mur », passif et sort du Fruit d'Écho, Navire-Base.
  Le fond (image `backgroundNum`) des cartes en miroir est retourné par le mod client : à vérifier en jeu.
