# Dossier de Design — Le Bastion du Tampon Humide (`bastion_du_tampon_humide`)

> **Niveaux :** 45–65 · **Préfixe :** `bas_` · **Navire requis :** Pavillon de Complaisance (50217, île 3) · **Amélioration débloquée :** Blindage en Cuivre Ignifugé (50317, île 5)

> Données jouables : `bastion-du-tampon-humide.json` (compilé par `scripts/build_flavor.py`).

## 1. Résumé

Citadelle administrative en ruines : registres pétrifiés, guichets blindés, ponts-levis bloqués, douves royales et aqueducs éventrés. **La Garde du Cerfa-XIII** refuse de mourir tant que l'ennemi n'a pas visé le formulaire en triple exemplaire. À sa tête, le **Grand Huissier Thibault de la Tamponnière** a tout saisi, même le cuivre qu'il te faut pour la Caldeira des Forges Molles.

## 2. Cartes et progression

48 cartes en miroir, x -12..-3, y 9..19 : citadelle (château d'Amakna, sous-zone 180) à l'ouest, ville aux canaux (Bonta, 37 et 45) au sud-est. Seul passage : le pont-levis (220 ↔ 4177). Zones sans monstre : Falaise du Préavis (9466, arrivée), Place du Globe (9454), parvis du donjon (4221).

| Zone | Monstres | Taille max | Cartes |
|---|---|---|---|
| Cour aux Rats | Rat d'Archives | 2 | 3 |
| Cour du Contentieux | Rat d'Archives, Inspecteur en Imper | 3 | 5 |
| Remparts du Guichet | Inspecteur en Imper, Hallebardier du Guichet | 3 | 9 |
| Douves du Triplicata | Hallebardier du Guichet, Greffier des Feuilles Volantes | 4 | 13 |
| Quartier des Huissiers | Greffier des Feuilles Volantes, Chevalier du Cerfa-XIII | 4 | 15 |

## 3. Monstres

| Monstre | Niv. | PV | PA/PM | IA | Sorts | Drops (taux avant ×50) |
|---|---|---|---|---|---|---|
| Rat d'Archives | 46 | 540 | 8/4 | FERRUSHER | Grignotage de Dossier, Pièce Manquante | Rognure d'Archives 65, Éclat de Registre Pétrifié 25, Café de Guichet 2, Ceinture à Sacoches 1, Anneau du Pli Urgent 1, Anneau de Corail Taxé 1 |
| Inspecteur en Imper | 50 | 600 | 8/4 | FERKITER | Mise en Demeure, Passez Votre Chemin | Formulaire Cerfa-XIII 60, Lettre Recommandée 45, Flaque d'Encre Séchée 30, Café de Guichet 2, Casquette de l'Estafette 1, Ailes du Courrier Express 1, Bottes du Saute-Guichet 1, Arc à Accusé de Réception 1 |
| Hallebardier du Guichet | 54 | 660 | 8/4 | FERPUSHER | Crochet de Herse, Fermeture du Guichet, File d'Attente | Chaînon de Pont-Levis 58, Formulaire Cerfa-XIII 40, Cuivre de Gouttière 30, Collier de Gouttes Fiscales 1, Bottes d'Égoutier Assermenté 1, Tricorne du Percepteur 1, Cape des Douves 1, Pelle à Douves 1 |
| Greffier des Feuilles Volantes | 57 | 690 | 8/4 | FERHEALER | Cachet-Baume, Feuilles Volantes, Petites Lignes | Plume de Greffier 60, Cire à Cacheter 45, Flaque d'Encre Séchée 30, Clé des Archives Pétrifiées 2, Encre de Secours 2, Anneau de Papier Timbré 1, Amulette Plume-Blindée 1, Cape du Scribe Blindé 1, Anneau du Visa Définitif 1, Marteau Tampon-Encreur 1 |
| Chevalier du Cerfa-XIII | 61 | 800 | 8/4 | FERTANK | Charge de la Preuve, Armure en Triple Exemplaire, Formulaire Non Visé | Insigne du Cerfa-XIII 60, Livre d'Écrou 25, Registre Relié 30, Cuivre de Gouttière 40, Ceinture à Classeurs 1, Casque du Scribe Blindé 1, Médaille du Zèle 1, Ceinturon du Douanier 1, Bottes du Douanier Zélé 1, Pendule des Délais de Recours 1, Bardiche du Contentieux 1 |
| Grand Huissier Thibault de la Tamponnière | 65 | 1850 | 9/4 | BASTHIBAULT | Coup de Tampon Humide, Saisie Conservatoire, Averse de Formulaires, Majoration de Retard, Convocation d'Office | Grand Tampon Humide 80, Blindage en Cuivre Ignifugé 5, Fruit du Cadastre 4, Registre Relié 50, Livre d'Écrou 40, Melon du Douanier Zélé 2, Cape de la Fouille 2, Casque du Scribe Blindé 1, Cape du Scribe Blindé 1 |

Thibault : Majoration de Retard (+30 % dommages, bouclier 120) sous 80 % de vie, Convocation d'un Rat d'Archives s'il a moins de 2 alliés, puis frappe. Faible à l'eau.

## 4. Panoplies et armes

- **Panoplie du Scribe Blindé** : Anneau de Papier Timbré (55), Amulette Plume-Blindée (56), Cape du Scribe Blindé (57), Ceinture à Classeurs (58), Casque du Scribe Blindé (60). Bonus 5 pièces : {'intelligence': 85, 'wisdom': 50, 'vitality': 85, 'dodge_pa': 10, 'dodge_pm': 10, 'pa': 1}.
- **Panoplie du Douanier Zélé** : Médaille du Zèle (59), Ceinturon du Douanier (60), Bottes du Douanier Zélé (+1 PM, 61), Melon du Douanier Zélé (64), Cape de la Fouille (63). Bonus 5 pièces : {'strength': 85, 'agility': 35, 'vitality': 80, 'crit': 5, 'po': 1, 'pm': 1}.
- **Panoplie de l'Estafette Express** : Ceinture à Sacoches (47), Anneau du Pli Urgent (47), Casquette de l'Estafette (51), Ailes du Courrier Express (50), Bottes du Saute-Guichet (+1 PM, 52). Bonus 5 pièces : {'agility': 78, 'vitality': 70, 'crit': 4, 'initiative': 150, 'pm': 1}.
- **Panoplie du Percepteur des Douves** : Collier de Gouttes Fiscales (53), Anneau de Corail Taxé (48), Bottes d'Égoutier Assermenté (+1 PM, 54), Tricorne du Percepteur (55), Cape des Douves (54). Bonus 5 pièces : {'chance': 80, 'prospection': 40, 'vitality': 75, 'flatDamage': 6, 'pa': 1}.
- **Armes** : Marteau Tampon-Encreur (57, fire), Bardiche du Contentieux (61, earth), Arc à Accusé de Réception (50, air), Pelle à Douves (54, lifesteal_water).
- **Hors panoplie** : Anneau du Visa Définitif, Pendule des Délais de Recours.

Scribe Blindé = intelligence et sagesse ; Douanier Zélé = force (agilité, portée, critiques) ; Estafette Express (agilité) et Percepteur des Douves (chance) inventées pour couvrir les quatre éléments.

## 5. Donjon : Les Archives Pétrifiées

Entrée : Chevalier de Faction (4221), Clé des Archives Pétrifiées.

1. L'Allée des Guichets Fermés (9592) : 2 Rat d'Archives, 1 Inspecteur en Imper
2. La Réserve des Pages Cornées (9601) : 1 Rat d'Archives, 1 Inspecteur en Imper, 2 Hallebardier du Guichet
3. Le Scriptorium du Triplicata (9597) : 1 Hallebardier du Guichet, 1 Greffier des Feuilles Volantes, 2 Chevalier du Cerfa-XIII
4. Le Cabinet du Grand Huissier (9724) : 1 Grand Huissier Thibault de la Tamponnière, 1 Chevalier du Cerfa-XIII, 1 Greffier des Feuilles Volantes, 1 Inspecteur en Imper

## 6. PNJ et quêtes

- **Aimé Préavis** (9466, case 432) : Passeur, Falaise du Préavis (arrivée). Quête « Le Rat, le Café et le Formulaire » ; retour vers l'île 3 ; avec le Blindage en Cuivre Ignifugé, cap sur l'île 5.
- **Hector Arpent** (9454, case 328) : Géomètre à la retraite, Place du Globe (citadelle). Quête « Humide, mais Définitif » (après celle d'Aimé).
- **Chevalier de Faction** (4221, case 600) : Entrée du donjon « Les Archives Pétrifiées » : prend la Clé des Archives Pétrifiées et fait entrer.

**Le Rat, le Café et le Formulaire** — Aimé Préavis attend depuis trente ans un permis d'amarrage. Les rats en ont mangé la moitié, les inspecteurs gardent l'autre.
- Chasser des Rats d'Archives dans la Citadelle du Contentieux, à l'est de la falaise, et rapporter 5 Rognures d'Archives
- Rapporter 4 Formulaires Cerfa-XIII (Inspecteurs en Imper et Hallebardiers du Guichet, citadelle et remparts)
- Montrer 1 Café de Guichet (Rats et Inspecteurs en traînent)
- Revenir voir Aimé Préavis à la falaise de l'ouest
- Récompenses : 11500 XP, 1500 kamas, 1 × Clé des Archives Pétrifiées, 2 × Encre de Secours

**Humide, mais Définitif** — Hector Arpent veut que le Grand Huissier Thibault de la Tamponnière lâche son tampon, et que ton navire soit blindé pour la Caldeira.
- Entrer dans les Archives Pétrifiées (Chevalier de Faction, Quartier des Huissiers, à l'est) et vaincre le Grand Huissier Thibault dans la 4e salle
- Montrer le Grand Tampon Humide (il tombe de Thibault)
- Montrer le Blindage en Cuivre Ignifugé (il tombe de Thibault)
- Revenir voir Hector Arpent, Place du Globe, dans la citadelle
- Récompenses : 28000 XP, 3500 kamas, 1 × Anneau du Visa Définitif

## 7. Fruit du Cadastre (pouvoir pas encore actif)

- Passif : pose gratuitement 1 Borne Cadastrale par tour (obstacle destructible, 2 au plus) pour couper la ligne de vue.
- Sort signature **Expropriation** : échange de place avec une Borne ou un ennemi en ligne de vue et vole 1 PM.
- En attendant le moteur : vitalité, sagesse et esquive PM.

## 8. Écarts

- Le refus de mourir du Cerfa-XIII est traduit par un bouclier (Armure en Triple Exemplaire) et un retrait de PA (Formulaire Non Visé).
- Cartes 221 et 222 du château écartées : placements de combat hors d'atteinte, derrière la douve. Sous-zones 43 et 337 non utilisées.
