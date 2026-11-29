---
paths:
  - "scripts/convert_starloco.py"
  - "scripts/recover_map_keys.py"
  - "scripts/reset-db.sh"
  - "data/**"
  - "mods/sql/**"
  - "docs/conversion-report.md"
---

# Conversion StarLoco (1.39.8) → Araknemu (1.29.1)

## Principes du convertisseur
- **Pur et déterministe** : mêmes entrées → même `build/seed-araknemu.sql` octet pour octet (tri explicite,
  pas de `set` itéré sans `sorted`, pas d'horodatage dans le SQL). Vérifier avec `shasum` sur deux runs.
- Chaque règle de nettoyage **compte** ce qu'elle écarte/corrige (`stats.drop(...)`, `stats.fix(...)`) et
  apparaît dans le rapport. Toute nouvelle règle ajoute une **assertion** d'intégrité (45 à ce jour) ;
  la conversion échoue si une assertion échoue.
- Les listes d'IDs valides viennent **du code Araknemu**, jamais d'une liste recopiée :
  `data/constant/Effect.java` (effets d'items), `game/fight/module/*.java` (`.register(N,` effets de combat),
  `GameDataSet.java` (PLAYER_XP, ITEM_TYPE, PLAYER_RACE de base).
- Écarter > réparer à l'aveugle, mais réparer quand c'est sûr (ex. `min > max` → échange ; arrivée de
  téléport sur case bloquée → case praticable la plus proche).

## Formats Araknemu (vérifiés, à ne pas redécouvrir)
- Effets d'items : hex `id#min#max#special#texte`, séparés par `,`. `Effect.byId` lève
  `NoSuchElementException` sur un ID inconnu (ex. `945`/`0x3b1`) → tout le preload casse.
- Niveaux de sorts : **20 champs** `|` ; effets `;`, paramètres `,` ; nombre de zones == effets + effets
  critiques ; types de zone `PCDLXTO` (`R` inutilisable) ; portée `min <= max` ; `SPELL_TARGET` VARCHAR(32)
  indexé **par position d'effet** → ne jamais supprimer un effet sans handler (décalerait les cibles).
  StarLoco a des listes d'états multi-champs (`[..]`, virgules) à fusionner pour retomber à 20 champs.
- Caractéristiques de monstre : `grade@id:val;` en base 32, `id = ordinal + 8`
  (PA 8, PM 9, Force 10, Sagesse 12, Chance 13, Agi 14, Intel 15, résist. % neutre 31 / terre 35 / eau 39 /
  air 43 / feu 47, esquive PA/PM 28/29).
- `maps.monsters` StarLoco : `id,NIVEAU` (pas un grade) ; garder si le niveau correspond à un grade.
  Groupes : `id,minLvl,maxLvl xN` ; `MAX_SIZE <= 0` = composition fixe ; cellule `-1` = spawn aléatoire.
  Un groupe n'est valide que sur une carte dont les places de combat sont praticables **pour les deux équipes**
  (sinon « No spawn position available on map … » au boot).
- IA : noms de classes `AiFactory` en majuscules (AGGRESSIVE, RUNAWAY, SUPPORT, FIXED, …).
- Drops : `MONSTER_REWARD_ITEM.RATE` entier (pourcentage) borné `[1, 100]` ; monstre 0 (drops globaux)
  et drops conditionnels ignorés.
- PNJ : items de boutique dédoublonnés (sinon clé dupliquée → FATAL au preload) ; seule la question initiale
  est assignée ; conditions non évaluées par Araknemu.
- Déclencheurs de cartes : seule l'action 0 (téléport `map,cellule`) est convertie.
- Le parseur des dumps gère les deux styles de guillemets (`'` et `"`) et les échappements MySQL.

## Sorts (le client fait foi)
- Niveaux et noms de sorts viennent de `client/data/lang/swf/spells_fr_<version max>.swf` (mêmes 20 champs
  qu'Araknemu ; effet client `[id, min, max, spécial, durée, proba, dés]`), sorts de classe de `classes_fr`.
  StarLoco (1.39) ne sert que pour le sprite, `SPELL_TARGET` (si mêmes effets) et les sorts absents du client.
- Fichiers de langue : `swf_lang_globals()` évalue les DoAction (Push/InitArray/InitObject/SetMember) ; à
  réutiliser pour toute autre donnée du client (monstres, objets, PNJ…) plutôt que ffdec.

## Cartes (le client fait foi)
- Une carte n'est gardée que si `client/data/maps/{id}_{date}X.swf` existe ; date et `mapData` viennent du
  client, déchiffrées par la clé StarLoco puis par `data/map-keys-recovered.csv`. Sinon : écartée (elle
  s'afficherait en noir). Lancer la conversion **après** installation du client.
- Crypto 1.29 : clé = urlunquote(hex) ; offset = 2 × (Σ ord(c) % 16 mod 16) ;
  `plain[i] = cipher[i] XOR key[(i/2 + offset) % L]` puis urlunquote ; contrôle par checksum.
- Cellules : nb = w·h + (w−1)(h−1) ; `active = (d0 & 32) >> 5`, `movement = (d2 & 56) >> 3` ;
  coordonnées : `line = c // (2w−1)`, `col = c − line·(2w−1)`, `y = line − col % w`, `x = (c − (w−1)·y) // w`.
- Ne pas modifier `data/map-keys-recovered.csv` à la main : le régénérer avec `scripts/recover_map_keys.py`
  (sans `-I`, ~15 min, arrière-plan). Le seuil `MIN_MARGIN = 20` et la vérification par vrai déchiffrement
  évitent les fausses clés ; ne pas les relâcher sans benchmark (`--benchmark N`).

## mods/sql
- Scripts **idempotents** (`INSERT … ON DUPLICATE KEY UPDATE`, `DELETE … WHERE` ciblé), rejoués après le seed
  par `reset-db.sh`, qui refuse tout script mentionnant `ACCOUNT` ou `PLAYER`.
- Préfixer par un numéro d'ordre : `mods/sql/010-nom.sql`.
