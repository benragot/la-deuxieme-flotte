# Dossier de Design : La Banquise des Chroniques (`banquise_des_chroniques`)

> **Niveaux :** 75 à 92 · **Île 7** · **Navire requis :** Éperon Brise-Glace (50517) · **Amélioration :** Quille d'Ancre-Écho (50617, ouvre l'Œil de la Coupure)
> Données jouables : `banquise-des-chroniques.json`. IA du boss : `server/scripts/ai/BanGodefroy.groovy`.

## 1. Résumé
Un glacier dérivant a figé des tavernes et des bibliothèques d'avant La Coupure, avec leurs livres, leurs tonneaux et
leurs chevaliers. L'Académie des Historiens Amnésiques y prend des passoires pour des couronnes et s'étripe sur des
notes de bas de page, sous l'autorité de l'Archiviste Godefroy le Hors-Sujet.

## 2. Zones
Quai de la Virgule (arrivée, 9979), Bibliothèque du Pont (9955) et îlot de la grotte (9946) : sans monstres.

| Zone | Cartes | Monstres | Groupe max |
|---|---|---|---|
| Quai de la Virgule | 6 | Goutte d'Encre Sympathique | 2 |
| Marges Flottantes | 9 | Goutte d'Encre Sympathique, Coquille Volante | 3 |
| Amphithéâtre des Oublis | 10 | Coquille Volante, Professeur Honoris Causette | 3 |
| Taverne des Chevaliers | 9 | Professeur Honoris Causette, Chevalier Congelé | 4 |
| Bas de Page Abyssal | 16 | Chevalier Congelé, Abominable Note de Bas de Page | 4 |

## 3. Bestiaire

| Monstre | Niv. | PV | PA/PM | IA | Sorts | Butin |
|---|---|---|---|---|---|---|
| Goutte d'Encre Sympathique | 76 | 1060 | 9/5 | FERRUSHER | Tache Indélébile, Bavure en Marge | Page Blanche de Peur, Éclat de Verglas, Tonneau de Bière en Bloc, Chope de Bière Frappée, Anneau-Chope Givré, Ceinture de l'Ardoise, Cape de l'As dans la Manche, Chapeau du Joueur Refroidi, Bottines de Sortie de Bar, Pic à Glaçons |
| Coquille Volante | 79 | 1080 | 9/5 | FERKITER | Plume en Piqué, Coup de Vent d'Archives | Plume de Marge, Griffe de Relecture, Éclat de Verglas, Anneau de Carottage, Ceinture à Piolets Perdus, Cape de Stalactites, Bottes Fourrées du Glaciologue, Coiffe Nord-Nord-Nord, Arc-Boutant de Cristal |
| Professeur Honoris Causette | 82 | 1150 | 9/4 | FERHEALER | Cours Magistral, Débat Enflammé, Trou de Mémoire | Moustache de Professeur, Loupe Embuée, Clé-Plume de l'Académie, Bol de Soupe aux Lettres Figées, Chapeau de Docteur ès Oublis, Pendule des Retards Justifiés, Cape du Cadran Arrêté, Ceinture à Coupe-Papiers, Charentaises de Salle de Lecture, Passoire du Sacre, Canne de Professeur |
| Chevalier Congelé | 86 | 1330 | 9/4 | FERTANK | Hallebarde Engourdie, Armure de Givre, Tacle Verglacé | Heaume Cabossé par l'Attente, Pommeau Figé, Tonneau de Bière en Bloc, Gantelet à l'Anneau Coincé, Collier de la Herse, Ceinture de Plates Glacées, Bottes de Fer Froid, Hache Engourdie |
| Abominable Note de Bas de Page | 89 | 1420 | 9/5 | FERPUSHER | Gifle de Bas de Page, Renvoi en Note, Rugissement Référencé | Touffe d'Abominable, Parchemin du Renvoi Introuvable, Tome Hors-Sujet, Heaume aux Cornes de Givre, Anneau de la Note 42, Marteau à Ponctuer, Bol de Soupe aux Lettres Figées |
| Archiviste Godefroy le Hors-Sujet | 92 | 3280 | 11/5 | BANGODEFROY | Passoire Contondante, Hors-Sujet, Je Développe..., Convocation du Stagiaire, Note Assassine | Couronne-Passoire, Quille d'Ancre-Écho, Fruit du Verglas, Tome Hors-Sujet, Clé-Plume de l'Académie, Passoire du Sacre, Heaume aux Cornes de Givre, Charentaises de Salle de Lecture |

Godefroy : sous 80 % de vie il développe (+25 % de dégâts, bouclier), convoque une Goutte s'il a moins de 2 alliés, ouvre des parenthèses glacées (glyphe 2 tours). Faiblesse : feu.

## 4. Panoplies (5 pièces, une par élément)

- **Panoplie du Glaciologue Égaré** : Anneau de Carottage, Ceinture à Piolets Perdus, Cape de Stalactites, Bottes Fourrées du Glaciologue, Coiffe Nord-Nord-Nord. Bonus complet : chance 95, vitality 140, wisdom 40, flatDamage 10, pa 1.
- **Panoplie du Chevalier Congelé** : Gantelet à l'Anneau Coincé, Collier de la Herse, Ceinture de Plates Glacées, Bottes de Fer Froid, Heaume aux Cornes de Givre. Bonus complet : strength 95, vitality 140, res_earth 10, res_neutral 10, dodge_pm 15, pm 1.
- **Panoplie du Docteur Casse-Tête** : Chapeau de Docteur ès Oublis, Pendule des Retards Justifiés, Cape du Cadran Arrêté, Ceinture à Coupe-Papiers, Charentaises de Salle de Lecture. Bonus complet : intelligence 95, vitality 140, wisdom 40, heal 12, pa 1.
- **Panoplie du Pilier de Comptoir Givré** : Anneau-Chope Givré, Ceinture de l'Ardoise, Cape de l'As dans la Manche, Chapeau du Joueur Refroidi, Bottines de Sortie de Bar. Bonus complet : agility 95, vitality 140, crit 5, initiative 300, pm 1.

Hors panoplie : Passoire du Sacre, Anneau de la Note 42. Armes : Pic à Glaçons, Arc-Boutant de Cristal, Canne de Professeur, Hache Engourdie, Marteau à Ponctuer.

## 5. Donjon : L'Académie sous la Glace (Clé-Plume de l'Académie)

1. Le Vestiaire des Écharpes : 2 Goutte d'Encre Sympathique, 1 Coquille Volante
2. La Salle des Périodiques Périmés : 2 Coquille Volante, 1 Professeur Honoris Causette, 1 Chevalier Congelé
3. La Réserve des Chevaliers : 1 Professeur Honoris Causette, 2 Chevalier Congelé, 1 Abominable Note de Bas de Page
4. Le Bureau de Godefroy : 1 Archiviste Godefroy le Hors-Sujet, 1 Professeur Honoris Causette, 1 Chevalier Congelé, 1 Abominable Note de Bas de Page

## 6. PNJ et quêtes

- **Capitaine Anatole Glagla** : Passeur du Quai de la Virgule. Quête « Page Blanche et Nuits Blanches » ; ramène à la Canopée, mène à l'Œil de la Coupure avec la Quille d'Ancre-Écho.
- **Mamie Palimpseste** : Dernière bibliothécaire qui se souvient de tout, Bibliothèque du Pont. Quête « Sept Trophées sous la Quille » (après celle du Capitaine).
- **Sire Garde-Page** : Entrée du donjon « L'Académie sous la Glace » : prend la Clé-Plume et fait entrer.

**Page Blanche et Nuits Blanches** (niv. 76) : Le Capitaine Anatole Glagla doit écrire son journal de bord, mais tout gèle ici, même les mots. Aide-le et il te donnera la clé de l'Académie sous la Glace.
- Vaincre des Gouttes d'Encre Sympathique (autour du Quai de la Virgule) et rapporter 6 Pages Blanches de Peur
- Vaincre des Coquilles Volantes (Marges Flottantes, un peu plus à l'est) et rapporter 4 Plumes de Marge
- Rapporter une Chope de Bière Frappée (les Gouttes d'Encre en gardent au frais)
- Retourner voir le Capitaine Anatole Glagla, au Quai de la Virgule

**Sept Trophées sous la Quille** (niv. 90) : Mamie Palimpseste sait assembler la Quille d'Ancre-Écho : il faut montrer les trophées des sept chefs de l'archipel, dont les échos s'accordent dans l'ancre. Tu gardes tout.
- Entrer dans l'Académie sous la Glace (Clé-Plume, Sire Garde-Page, îlot après le pont) et vaincre l'Archiviste Godefroy dans la 4e salle
- Prendre à Godefroy sa Couronne-Passoire et la Quille d'Ancre-Écho
- Réunir les trophées des six autres chefs, d'Yvon Rouiller (Île de la Ferraille) à celui de la Canopée des Mâts Pendus : chacun tombe du chef du donjon de son île
- Montrer les sept trophées et la Quille à Mamie Palimpseste (Bibliothèque du Pont)

## 7. Fruit d'Écho : Fruit du Verglas
Passif prévu : toute poussée ou attirance appliquée par le porteur fait glisser la cible de 2 cases de plus. Sort prévu,
**Fracture Glaciaire** : ligne de 5 cases, gèle les cases d'eau touchées en sol praticable pendant 1 tour.

## 8. Écarts d'adaptation
- Le pouvoir du Fruit, la glace praticable et les crevasses de combat ne sont pas codés : seules les caractéristiques du Fruit agissent.
- Le retrait de PA du Glaciologue passe par la sagesse ; l'armure du Chevalier, par des résistances fixes et de l'esquive PM (pas de statistique de tacle).
- Cartes : île enneigée recyclée en miroir ; sapins décorés, paquets, luges et statues d'oiseau remplacés. Les sapins nus restent. Dans le donjon, le décor n'est pas remplaçable : deux salles gardent une statue d'oiseau de glace.
- Tout objet tombe d'un monstre (pas de craft). La quête 2 montre les sept trophées et la Quille sans les consommer.
