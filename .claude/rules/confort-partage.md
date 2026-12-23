# Une feature de confort appartient à tous les jeux (toujours applicable)

Demande de l'humain (12/12/2026) : un confort ajouté dans un jeu (`dofus`, `flotte`, `temporix`, les suivants) doit
arriver dans **tous** les jeux, dans la même livraison, même si la demande ne cite qu'un seul jeu.

## Classer avant de coder
| Nature | Exemples | Où la mettre |
|---|---|---|
| **Confort** : moins de friction, meilleur affichage, correctif, rien à équilibrer | vie rendue après combat, tri des boutiques, bouton « - » du grimoire, plages de jets, raccourcis | socle commun, actif partout |
| **Règle ou équilibrage** propre à un jeu | taux d'XP, taux de drop, plafond de résistance | `flavors/<jeu>/`, étiquette `[jeu]` |
| **Contenu** d'un jeu | îles, fruits, objets rayonnants, textes | `flavors/<jeu>/`, étiquette `[jeu]` |

Doute, ou équilibrage demandé sans citer de jeu : socle commun, dans tous les jeux (`03-portee-et-mise-en-ligne.md`), et le dire en une
phrase dans la réponse. `[jeu]` seulement si la demande ou la nature de la chose le limite à un jeu.

## Où vit le socle commun
- Serveur : option Java au défaut neutre, lue par `server/config.ini.example`, valeur dans **`mods/server/mods.env`**
  (chargé après `flavor.env` ; l'export vers le serveur est automatique). Jamais copiée dans chaque `flavor.env`.
- Client : `mods/client/as2/`, flag à **1** dans **`mods/client/mods.env`**.
- Données : `mods/sql/` si le SQL est le même partout ; sinon un générateur commun, avec un emplacement par jeu
  (ex. marchand de parchemins).
- Un jeu ne redéfinit une option commune que pour s'en écarter : étiquette `[écart]` + raison sur la ligne.

## Vérifier
- `make check-confort` échoue si un réglage d'un jeu n'est pas classé, ou répète le socle commun.
- Un flag actif ne prouve rien : vérifier que les **données** dont il dépend existent dans chaque jeu
  (`MOD_ITEM_RANGES` était actif partout mais n'affichait rien hors flotte, faute de plages).
- Le contrôle ne voit ni les données ni le SQL : pour un PNJ, un objet ou un texte de confort, le test réel est à
  faire dans chaque jeu. Noter la feature dans le tableau de `docs/confort.md`.
- Un jeu encore sur une branche (pas dans `main`) : le porter aussi sur cette branche, ou le dire clairement.
