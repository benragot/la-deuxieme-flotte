# Dossier de Design — L'Œil de la Coupure (`oeil_de_la_coupure`)

> **Niveaux :** 85–100 · **Préfixe :** `oei_` · **Navire requis :** Quille d'Ancre-Écho (île 7, objet 50617) · **Île finale** : pas de traversée suivante.

Données jouables : `oeil-de-la-coupure.json` (compilé par `scripts/build_flavor.py`). Thème, clan, boss, deux premières
panoplies et Fruit : demande de l'humain (2/12/2026) ; le reste est inventé pour compléter.

## 1. L'île
Des lambeaux de l'ancien royaume et un anneau de ruines flottent autour du trou où la mer tombe depuis mille ans.
**Le Conseil de Ceux qui Savaient**, descendant des seigneurs qui ont triché aux dés royaux, veut « relancer la manche ».
Son chef, **Souverain Aldéric le Mauvais-Perdant**, n'a jamais perdu : il annule les parties avant la fin.

Parcours : Débarcadère (ouest) → Perron du Monde → Lambeaux de l'Ancien Monde → corniche nord **ou** falaises sud →
passerelles → Ruines de l'Anneau (5 x 5 cartes autour du vide) → jetée du côté ouest de l'anneau → Table des Dés (centre, donjon).

## 2. Monstres

| Monstre | Niv. | PV | PA/PM | XP | IA | Sorts |
|---|---|---|---|---|---|---|
| Écho de Tricheur | 86 | 1300 | 9/5 | 9000 | `OEITRICHEUR` | Dé Lancé à la Figure, Passe-Passe |
| Horloge en Retard de Phase | 90 | 1400 | 9/5 | 10500 | `FERKITER` | Minute Perdue, Retard de Phase |
| Monolithe Mal Léché | 92 | 1550 | 9/4 | 11500 | `FERPUSHER` | Pavé dans la Mare, Argument de Poids |
| Croupier du Conseil | 95 | 1500 | 10/5 | 13000 | `FERHEALER` | Rendre la Main, Mise au Feu, Rien ne va Plus |
| Momie-nistre d'État | 98 | 1750 | 10/5 | 14500 | `FERTANK` | Décret Bandelette, Immunité Ministérielle, Motion de Censure |
| Souverain Aldéric le Mauvais-Perdant | 100 | 3750 | 11/5 | 60000 | `OEIALDERIC` | Relance Royale, Rembobinage de Mauvaise Foi, Coup Annulé, Colère du Mauvais Perdant, Rappel des Échos |

Zones :
- **Lambeaux des Tricheurs** (4 cartes, 2 max) : Écho de Tricheur
- **Prairies en Suspens** (5 cartes, 3 max) : Écho de Tricheur, Horloge en Retard de Phase
- **Corniche en Retard** (2 cartes, 3 max) : Horloge en Retard de Phase, Monolithe Mal Léché
- **Falaises des Perdants** (6 cartes, 3 max) : Horloge en Retard de Phase, Monolithe Mal Léché
- **Vigie des Passerelles** (4 cartes, 1 max) : Monolithe Mal Léché, Horloge en Retard de Phase
- **Ruines de l'Anneau Est** (10 cartes, 4 max) : Horloge en Retard de Phase, Monolithe Mal Léché, Croupier du Conseil
- **Salons du Conseil** (8 cartes, 4 max) : Monolithe Mal Léché, Croupier du Conseil, Momie-nistre d'État

## 3. Objets (tous tombent des monstres)

| Objet | Niv. | Panoplie | Source (taux % avant ×50) |
|---|---|---|---|
| Dé à Sept Faces | 1 | — | Écho de Tricheur 70 |
| Carte de Manche | 1 | — | Écho de Tricheur 40 |
| Aiguille Têtue | 1 | — | Horloge en Retard de Phase 65 |
| Poussière de Minute | 1 | — | Horloge en Retard de Phase 35 |
| Éclat de Monolithe | 1 | — | Monolithe Mal Léché 65 |
| Cristal de Faille | 1 | — | Monolithe Mal Léché 35 |
| Jeton du Conseil | 1 | — | Croupier du Conseil 62 |
| Larme d'Éther | 1 | — | Croupier du Conseil 32 |
| Bandelette Officielle | 1 | — | Momie-nistre d'État 62 |
| Intelligence d'État | 1 | — | Momie-nistre d'État 32 |
| Dossier Très Lourd | 1 | — | Momie-nistre d'État 15 |
| Pied de Trône Bancal | 1 | — | Souverain Aldéric le Mauvais-Perdant 50 |
| Couronne Fêlée d'Aldéric | 1 | — | Souverain Aldéric le Mauvais-Perdant 80 |
| Tisane du Beau Joueur | 1 | — | Écho de Tricheur 2 |
| Cordial de Consolation | 1 | — | Horloge en Retard de Phase 2 |
| Clé du Dernier Lancer | 1 | — | Croupier du Conseil 2 |
| Dé Royal Pipé | 1 | — | Souverain Aldéric le Mauvais-Perdant 5 |
| Fruit de la Coupure | 100 | — | Momie-nistre d'État 1, Souverain Aldéric le Mauvais-Perdant 4 |
| Glaive du « Pardon ? » | 92 | — | Monolithe Mal Léché 1 |
| Dagues du Double-Fond | 88 | — | Écho de Tricheur 1 |
| Baguette du Croupier Pressé | 91 | — | Horloge en Retard de Phase 1 |
| Sceptre de Séance Levée | 98 | — | Momie-nistre d'État 1 |
| Capuche de la Faille | 100 | Panoplie de la Faille Souveraine | Croupier du Conseil 1, Souverain Aldéric le Mauvais-Perdant 2 |
| Cape de la Faille | 98 | Panoplie de la Faille Souveraine | Croupier du Conseil 1 |
| Collier Souverain du Vide | 99 | Panoplie de la Faille Souveraine | Momie-nistre d'État 1 |
| Ceinture de l'Horizon Serré | 98 | Panoplie de la Faille Souveraine | Momie-nistre d'État 1 |
| Bottes du Pas de Côté | 100 | Panoplie de la Faille Souveraine | Momie-nistre d'État 1, Souverain Aldéric le Mauvais-Perdant 2 |
| Galurin à Double Fond | 88 | Panoplie du Tricheur de l'Écho | Écho de Tricheur 1 |
| Cape aux Mille Manches | 87 | Panoplie du Tricheur de l'Écho | Écho de Tricheur 1 |
| Anneau du Coup de Bol | 86 | Panoplie du Tricheur de l'Écho | Écho de Tricheur 1 |
| Ceinture à Dés Couverts | 87 | Panoplie du Tricheur de l'Écho | Écho de Tricheur 1 |
| Souliers de Fuite Honorable | 94 | Panoplie du Tricheur de l'Écho | Croupier du Conseil 1 |
| Anneau de la Paume Moite | 87 | — | Écho de Tricheur 1 |
| Sifflet de Dame Pioche | 94 | — | Monolithe Mal Léché 1 |
| Cape du Grand Débarras | 95 | — | Croupier du Conseil 1 |
| Couronne du Trône Bancal | 95 | Panoplie du Trône Bancal | Monolithe Mal Léché 1, Souverain Aldéric le Mauvais-Perdant 2 |
| Bracelet d'Accoudoir | 90 | Panoplie du Trône Bancal | Horloge en Retard de Phase 1 |
| Collier de Cale-Pied | 91 | Panoplie du Trône Bancal | Monolithe Mal Léché 1 |
| Ceinture d'Assise | 92 | Panoplie du Trône Bancal | Monolithe Mal Léché 1 |
| Sandales de Marche du Trône | 93 | Panoplie du Trône Bancal | Monolithe Mal Léché 1 |
| Voile de Maelström | 89 | Panoplie du Maelström Apprivoisé | Horloge en Retard de Phase 1 |
| Anneau de Siphon | 88 | Panoplie du Maelström Apprivoisé | Horloge en Retard de Phase 1 |
| Bottes d'Eau Debout | 91 | Panoplie du Maelström Apprivoisé | Horloge en Retard de Phase 1 |
| Pendentif Œil-du-Cyclone | 95 | Panoplie du Maelström Apprivoisé | Croupier du Conseil 1 |
| Coiffe de Haute Marée | 97 | Panoplie du Maelström Apprivoisé | Croupier du Conseil 1, Souverain Aldéric le Mauvais-Perdant 2 |

Panoplies (5 pièces) : **Faille Souveraine** (les 4 éléments ; 5e : +1 PA, +1 PO), **Tricheur de l'Écho** (agilité, critiques,
dommages fixes (+12 au complet, +5 critiques) ; % dommages des pièces plafonné à 20 % au total ; 5e : +1 PA), **Trône Bancal** (force, vitalité ; 5e : +1 PA), **Maelström Apprivoisé**
(intelligence et chance, sagesse, soins ; 5e : +1 PM).

**Fruit de la Coupure** — passif prévu : 1 fois par tour, le prochain sort ignore la ligne de vue pour 1 PM. Sort prévu :
*Rembobinage Tactique* (marque une cible ; au tour suivant elle revient sur sa case initiale et subit des dégâts selon la distance).

## 4. Donjon : Le Palais du Dernier Lancer

1. **Le Jardin des Mises** (11973) : 2 Écho de Tricheur, 1 Horloge en Retard de Phase
2. **Le Belvédère des Regrets** (11972) : 1 Horloge en Retard de Phase, 2 Monolithe Mal Léché, 1 Croupier du Conseil
3. **Le Parvis des Réclamations** (11974) : 1 Monolithe Mal Léché, 1 Croupier du Conseil, 2 Momie-nistre d'État
4. **La Salle du Dernier Lancer** (11976) : 1 Souverain Aldéric le Mauvais-Perdant, 1 Croupier du Conseil, 1 Momie-nistre d'État, 1 Écho de Tricheur

## 5. PNJ et quêtes

- **Cap'taine Haut-le-Cœur** : Passeur, Débarcadère (arrivée). Quête « La Main dans le Sac » ; ramène vers la Banquise des Chroniques.
- **Dame Pioche, arbitre à la retraite** : Dernière arbitre des dés royaux, Perron du Monde (carte voisine du débarcadère). Quête finale « La Dernière Manche » (après celle du passeur).
- **Huissier du Vide** : Entrée du donjon « Le Palais du Dernier Lancer », Table des Dés (centre de l'anneau).

**La Main dans le Sac** (niv. 86) — Battre des Échos de Tricheur sur les Lambeaux de l'Ancien Monde, autour du Perron du Monde, et rapporter 6 Dés à Sept Faces ; Battre des Horloges en Retard de Phase sur la corniche nord ou les falaises du sud et rapporter 4 Aiguilles Têtues ; Retourner voir le Cap'taine Haut-le-Cœur (débarcadère). Récompenses : 66000 XP, 3500 kamas, 1 × Clé du Dernier Lancer, 3 × Cordial de Consolation.

**La Dernière Manche** (niv. 96) — Entrer dans le Palais du Dernier Lancer (Clé du Dernier Lancer, Huissier du Vide, au centre des Ruines de l'Anneau) et vaincre Souverain Aldéric dans la 4e salle ; Obtenir la Couronne Fêlée d'Aldéric ; Obtenir le Dé Royal Pipé, caché dans la manche du Souverain ; Montrer les deux à Dame Pioche (Perron du Monde). Récompenses : 150000 XP, 12000 kamas, 1 × Sifflet de Dame Pioche.

**Chute de l'histoire** : il n'y a pas eu de cri au tricheur. Le croupier a tendu des cartes au roi en disant « À vous de couper. »
Le roi, qui jouait aux dés, n'a pas osé demander, et avait une très grande épée. La « manche » à refaire est une manche décousue :
c'est de là que tombait le dé.

## 6. Adaptation au moteur
- Cartes : îles flottantes de la zone 45 et pourtour du labyrinthe (sous-zone 210) ; donjon dans la sous-zone 497. Décor remplacé (voir `_maps`).
- Passerelles 10324, 10328, 10330, 10331 : une seule case de placement pour la 2e équipe, donc un monstre seul.
- Pouvoirs du Fruit pas encore actifs ; le « Rembobinage » du boss est une attirance avec dégâts.
- IA propres : `OeiAlderic` (boss), `OeiTricheur` ; les autres monstres reprennent les IA `Fer*`.
