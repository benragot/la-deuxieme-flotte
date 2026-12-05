# Dossier de Design — La Canopée des Mâts Pendus (`canopee_des_mats_pendus`)

> **Tranche de niveaux :** 65–85 · **Préfixe :** `can_` · **Navire requis :** Grappin-Treuil à Poulies (île 5, objet 50417) · **Amélioration débloquée :** Éperon Brise-Glace (50517, île 7)

> Données jouables : `canopee-des-mats-pendus.json` (compilé par `scripts/build_flavor.py`).

## 1. Résumé

Des mangroves géantes ont avalé une flotte entière. Les **Vigies du Mauvais Sens**, matelots perchés depuis trois générations, sont convaincues que la mer est au-dessus d'elles. On débarque sur la plage, on traverse la mangrove, puis on se bat sur des passerelles suspendues au-dessus du vide, jusqu'à la Cale du Dessus de l'**Amiral Borgne-des-Deux-Yeux**. Les gouffres entre les ponts jouent le rôle de l'eau ; les troncs noueux et les cabines perchées, celui des obstacles.

## 2. Zones (53 cartes, x -25..-17, y -24..-10)

| Zone | Cartes d'origine | Groupe | Monstres (poids) |
| --- | --- | --- | --- |
| Plage des Cordes à Nœuds | 3 | Plage aux Perroquets (1–2) | Perroquet à Rallonge (1) |
| Mangrove du Grand Naufrage | 7 | Mangrove du Naufrage (1–2) | Perroquet à Rallonge (3), Vigie Verticale (2) |
| Passerelles du Vertige (bas) | 7 | Passerelles du Vertige (1–3) | Vigie Verticale (3), Gabier Manchot (2) |
| Passerelles du Vertige (haut) | 10 | Gréement Suspendu (1–3) | Vigie Verticale (1), Gabier Manchot (3), Rebouteuse des Racines (1) |
| Village des Mâts Pendus (centre) | 6 | Batterie des Mâts (1–4) | Gabier Manchot (2), Rebouteuse des Racines (1), Canonnier Tête-en-Bas (2) |
| Nid-de-Pie Amiral et passerelles nord | 5 | Nid-de-Pie Amiral (1–4) | Rebouteuse des Racines (1), Canonnier Tête-en-Bas (3), Tonneau de Quart (1) |
| Village des Mâts Pendus (nord-ouest) | 12 | Cabines du Quart (1–4) | Tonneau de Quart (3), Canonnier Tête-en-Bas (2), Rebouteuse des Racines (1) |

Sans monstres : arrivée (10739, Jean Poulie), Place du Hamac (11164, Gaspard Vertigo), entrée du donjon (11186, Caporale Têtenbas).

## 3. Bestiaire

| Monstre | Niv. | PV | PA/PM | XP | For/Int/Cha/Agi/Sag | Rés. % N/T/F/E/A | IA | Sorts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Perroquet à Rallonge | 66 | 870 | 8/5 | 4000 | 60/50/215/130/60 | 5/-15/0/20/10 | FERKITER | Bec à Rallonge, Rafale de Jacasseries |
| Vigie Verticale | 69 | 940 | 8/4 | 4700 | 60/50/90/222/60 | 5/0/-15/10/20 | FERKITER | Longue-Vue Contondante, Vertige Contagieux |
| Gabier Manchot | 72 | 1000 | 8/5 | 5500 | 235/50/70/110/60 | 10/20/5/-15/5 | FERRUSHER | Coup de Crochet, Bout de Ficelle |
| Rebouteuse des Racines | 75 | 1060 | 8/4 | 6300 | 70/245/70/60/90 | 0/10/20/-15/10 | FERHEALER | Cataplasme de Mousse, Crachat de Sève Bouillie, Pollen Lourd |
| Canonnier Tête-en-Bas | 77 | 1090 | 8/4 | 6800 | 90/252/60/80/70 | 5/10/20/-10/-5 | FERKITER | Boulet Remontant, Recul de Culasse |
| Tonneau de Quart | 80 | 1250 | 9/5 | 7500 | 262/60/70/90/80 | 15/20/5/10/-15 | FERTANK | Double Hachoir, Cerclage de Tonneau, Roulis |
| Amiral Borgne-des-Deux-Yeux | 85 | 2800 | 10/5 | 36000 | 220/180/325/280/120 | 15/15/-15/25/10 | CANAMIRAL | Harpon de Vergue, Mauvais Œil des Deux, Bâbord, Tribord, Pardon, La Mer est en Haut !, Branle-Bas Là-Haut |

Butin (taux de base avant ×50, seuil de prospection) :
- **Perroquet à Rallonge** : Plume de Jactance 65, Bec Rallongé 35, Bouteille de Rhum Renversé 2, Anneau du Funambule 1, Ceinture de Haubans 1, Arc à Poulie Folle 1, Amulette Jacassière 1
- **Vigie Verticale** : Perche de Vigie 60, Corde de Rappel 40, Bouteille de Rhum Renversé 2, Bottes Sans Fond 1, Chapeau du Gabier Funambule 1, Ailes de Voilure 1, Amulette Boussole Contrariée 1, Anneau de Corail Muté 1
- **Gabier Manchot** : Crochet de Main Gauche 50, Corde de Rappel 35, Planche de Passerelle 40, Clé de la Cale du Dessus 2, Ceinture à Serres 1, Huppe du Perroquet Muté 1, Cape Gouttière 1, Sabre de Gabier Assoiffé 1
- **Rebouteuse des Racines** : Carpelle Médicinale 62, Écorce de Grand-Mât 30, Lait de Palétuvier 2, Clé de la Cale du Dessus 2, Anneau Mèche-Courte 1, Ceinture de l'Artificier 1, Anneau de Palétuvier 1, Bâton de Rebouteuse 1
- **Canonnier Tête-en-Bas** : Poudre à Rebours 60, Planche de Passerelle 35, Lait de Palétuvier 2, Chapeau d'Étoupe Fumante 1, Cape de Trajectoire Inverse 1, Bottes de Recul 1 (4/12 : panoplie intelligence complète hors donjon)
- **Tonneau de Quart** : Tonneau de Fonction 55, Écorce de Grand-Mât 30, Galon d'Amiral Décousu 20 (110), Lait de Palétuvier 2, Amulette de la Souche 1, Ceinture de Bastingage 1, Casque du Tonneau de Quart 1, Cape-Hamac 1, Bottes du Plancher des Mâts 1, Hache d'Abordage Vertical 1, Masque de Planches 1
- **Amiral Borgne-des-Deux-Yeux** : Double Bandeau de l'Amiral 80, Galon d'Amiral Décousu 60, Éperon Brise-Glace 5, Fruit du Cordage 4 (100), Bottes de Recul 2 (120)

## 4. Sorts

| Sort | PA | Portée | Zone | Effets |
| --- | --- | --- | --- | --- |
| Bec à Rallonge | 3 | 2–5 | Pa | damage water 22 32 |
| Rafale de Jacasseries | 3 | 1–2 | Pa | damage air 16 23 + push 2 |
| Longue-Vue Contondante | 3 | 2–6 | Pa | damage air 22 31 |
| Vertige Contagieux | 3 | 1–5 | Pa | damage air 14 20 + pm_loss 1 1 |
| Coup de Crochet | 4 | 1–1 | Pa | damage earth 27 38 |
| Bout de Ficelle | 3 | 2–5 | Pa | damage neutral 15 21 + pull 3 |
| Cataplasme de Mousse | 4 | 0–5 | Pa | heal 24 30 |
| Crachat de Sève Bouillie | 3 | 1–5 | Pa | damage fire 22 31 |
| Pollen Lourd | 3 | 1–4 | Pa | damage fire 14 19 + pa_loss 1 1 |
| Boulet Remontant | 4 | 3–7 | Cb | damage fire 26 36 |
| Recul de Culasse | 3 | 1–2 | Pa | damage fire 17 24 + push 3 |
| Double Hachoir | 4 | 1–1 | Pa | damage earth 29 41 |
| Cerclage de Tonneau | 3 | 0–0 | Pa | shield 90 2 |
| Roulis | 3 | 1–3 | Pa | damage earth 17 24 + pm_loss 1 1 |
| Harpon de Vergue | 3 | 2–7 | Pa | damage water 20 28 + pull 5 |
| Mauvais Œil des Deux | 3 | 1–6 | Pa | damage air 20 28 + po_loss 2 2 |
| Bâbord, Tribord, Pardon | 4 | 1–1 | Pa | damage water 32 45 |
| La Mer est en Haut ! | 2 | 0–0 | Pa | damage_pct 25 3 + pm_bonus 1 3 |
| Branle-Bas Là-Haut | 4 | 1–3 | Pa | summon 5502 1 |

L'Amiral (`CanAmiral.groovy`) : La Mer est en Haut ! sous 80 % de vie, Branle-Bas Là-Haut s'il a moins de 2 alliés, Harpon de Vergue tant que personne n'est au contact, puis Bâbord, Tribord, Pardon. Faible au feu.

## 5. Panoplies

| Panoplie | Pièces | 2 | 3 | 4 | 5 |
| --- | --- | --- | --- | --- | --- |
| Panoplie du Gabier Funambule | Anneau du Funambule (niv. 65 : Agi 32–52, Ini 60–110) ; Ceinture de Haubans (niv. 66 : Agi 32–52, Vit 45–80, Esq. PM 3–6) ; Bottes Sans Fond (+1 PM, niv. 68 : Agi 33–53, Vit 46–82, Esq. PA 3–6) ; Chapeau du Gabier Funambule (niv. 70 : Agi 34–55, Vit 50–86, CC 2–4) ; Ailes de Voilure (niv. 72 : Agi 35–56, Vit 52–88, Dom 3–6) | Agi 30, Esq. PM 5 | Agi 50, Esq. PM 8, Esq. PA 8 | Agi 72, Esq. PM 12, Esq. PA 12, Vit 60 | Agi 100, Esq. PM 15, Esq. PA 15, Vit 100, PM 1 |
| Panoplie du Perroquet Muté | Amulette Jacassière (niv. 66 : +1 PA, Cha 32–52, Vit 45–80, CC 1–3) ; Anneau de Corail Muté (niv. 69 : Cha 33–53, Vit 46–82) ; Ceinture à Serres (niv. 72 : Cha 35–56, Vit 50–88, CC 1–3) ; Huppe du Perroquet Muté (niv. 73 : Cha 35–57, Agi 10–18, Vit 52–90) ; Cape Gouttière (niv. 74 : Cha 36–57, Vit 54–92, Dom 3–6) | Cha 30, CC 2 | Cha 48, Agi 15, CC 3 | Cha 70, Agi 25, CC 4, Vit 60 | Cha 95, Agi 40, CC 6, Vit 100, PA 1 |
| Panoplie du Tonneau de Quart | Amulette de la Souche (niv. 78 : +1 PA, For 37–59, Vit 58–97, %Dom 6–12) ; Ceinture de Bastingage (niv. 79 : For 38–60, Vit 60–99, Dom 3–6) ; Casque du Tonneau de Quart (niv. 80 : For 38–60, Vit 60–100, % Rés. neutre 2–4) ; Cape-Hamac (niv. 80 : For 38–60, Vit 60–100, Sag 10–20) ; Bottes du Plancher des Mâts (+1 PM, niv. 81 : For 38–61, Vit 60–100, Ini 70–120) | For 30, Vit 30 | For 50, Vit 60, Dom 4 | For 75, Vit 100, Dom 7 | For 105, Vit 150, Dom 10, PA 1 |
| Panoplie de la Poudre à Rebours | Anneau Mèche-Courte (niv. 74 : Int 36–57, Sag 12–22) ; Ceinture de l'Artificier (niv. 75 : Int 36–57, Vit 54–92, Dom 3–6) ; Chapeau d'Étoupe Fumante (niv. 76 : Int 37–58, Vit 56–94, CC 1–3) ; Cape de Trajectoire Inverse (niv. 77 : Int 37–58, Vit 56–95, Sag 12–22) ; Bottes de Recul (+1 PM, niv. 82 : Int 39–61, Vit 62–102, Soins 4–8) | Int 30, Sag 10 | Int 50, Sag 20, Dom 4 | Int 75, Sag 30, Dom 6, Vit 60 | Int 105, Sag 40, Dom 9, Vit 100, PM 1 |

Le Gabier Funambule et le Perroquet Muté viennent du tableau de l'humain ; le Tonneau de Quart (force) et la Poudre à Rebours (intelligence) complètent les éléments.

## 6. Armes et hors panoplie

- **Arc à Poulie Folle** (niv. 66, 4 PA, PO 2–7) : air 24–35 ; Agi 32–52, CC 2–4, Ini 80–140
- **Bâton de Rebouteuse** (niv. 75, 4 PA, PO 1–2) : fire 38–54 ; Int 36–57, Sag 18–30, Dom 4–7
- **Hache d'Abordage Vertical** (niv. 80, 4 PA, PO 1–1) : earth 32–45 + neutral 8–12 ; For 38–60, Vit 45–75, CC 2–4
- **Sabre de Gabier Assoiffé** (niv. 72, 4 PA, PO 1–1) : lifesteal_water 26–38 ; Cha 35–56, Vit 40–70, CC 2–3
- **Amulette Boussole Contrariée** (niv. 70) : +1 PA, Cha 24–38, Agi 24–38, Sag 15–25
- **Masque de Planches** (niv. 80) : For 38–60, PO 1–1, Vit 45–75
- **Anneau de Palétuvier** (niv. 76) : Int 25–40, For 25–40, Vit 50–85

## 7. Quêtes

- **Le Monde à l'Endroit** (Jean Poulie, niv. 66) : Vaincre des Vigies Verticales (Mangrove du Grand Naufrage et Passerelles du Vertige) et rapporter 5 Perches de Vigie ; Rapporter 4 Cordes de Rappel (Vigies Verticales et Gabiers Manchots) ; Montrer une Bouteille de Rhum Renversé (Perroquets à Rallonge et Vigies Verticales) ; Retourner voir Jean Poulie à la Plage des Cordes à Nœuds. Récompenses : 34000 XP, 1600 kamas, 1 × Clé de la Cale du Dessus, 2 × Lait de Palétuvier.
- **L'Amiral n'a rien vu venir** (Gaspard Vertigo, niv. 80) : Entrer dans la Cale du Dessus (Clé de la Cale du Dessus, Caporale Têtenbas, nord du Village des Mâts Pendus) et vaincre l'Amiral Borgne-des-Deux-Yeux dans la 4e salle ; Montrer le Double Bandeau de l'Amiral ; Montrer un Éperon Brise-Glace (l'Amiral le garde sur lui) ; Retourner voir Gaspard Vertigo à la Place du Hamac. Récompenses : 68000 XP, 3600 kamas, 1 × Amulette Boussole Contrariée.

## 8. Donjon : La Cale du Dessus

| Salle | Carte | Monstres |
| --- | --- | --- |
| L'Entrepont Retourné | 11072 | 2 Vigie Verticale, 1 Gabier Manchot |
| L'Infirmerie des Racines | 11071 | 2 Gabier Manchot, 1 Rebouteuse des Racines, 1 Canonnier Tête-en-Bas |
| La Sainte-Barbe à l'Envers | 11073 | 2 Canonnier Tête-en-Bas, 1 Tonneau de Quart, 1 Rebouteuse des Racines |
| La Cabine de l'Amiral Borgne-des-Deux-Yeux | 11069 | 1 Amiral Borgne-des-Deux-Yeux, 1 Rebouteuse des Racines, 1 Tonneau de Quart, 1 Canonnier Tête-en-Bas |

## 9. Fruit d'Écho et écarts d'adaptation

- **Fruit du Cordage** : pouvoir prévu = une fois par tour, bond par-dessus une case d'eau, en ligne ou en diagonale, pour 2 PM. Pas encore actif : seules ses caractéristiques comptent.
- **Harpon de Vergue** (sort du joueur prévu : se tracter vers un mur ou attirer une cible au bord du vide) : pour l'instant, seulement le sort d'attirance de l'Amiral.
- Le vol de vie du Perroquet Muté passe par le Sabre de Gabier Assoiffé : aucune caractéristique d'objet « vol de vie » dans le moteur. La panoplie donne chance, agilité et critiques.
- La portée du Gabier Funambule est donnée par l'Arc à Poulie Folle ; la panoplie donne agilité, esquives et +1 PM.
- Pas de craft : tout tombe des monstres.
- La carte 11165 (données de cases abîmées) est écartée ; le zaap de 11170 devient une caisse ficelée.
