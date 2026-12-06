# Dossier de design — Les Clochers Engloutis (`clochers_engloutis`)

> Niveaux 30-50 · préfixe `clo_` · accès : Coque en Chêne-et-en-Os (50117, île 2) · ouvre l'île 4 : Pavillon de Complaisance (50217)
> Données jouables : `clochers-engloutis.json` (compilé par `scripts/build_flavor.py`).

## 1. L'île

Une cathédrale a coulé, ses moines ne s'en sont pas aperçus. Les **Sonneurs de Vêpres Tardives**, sourds comme des enclumes, déclarent la guerre à quiconque arrive en retard à un office qui n'existe pas. **Père Fulgence le Carillonneur** sonne le rappel depuis les cryptes.

Trajet : ponton pourri du **Détroit des Cloches Sonnées** (est), tourbière noyée et squelette de baleine, puis **Les Clochers Engloutis** (ouest : beffrois brûlés, piliers, gargouilles, grande tour au centre) ; **Le Cloître aux Douves** au sud-ouest.

Cartes : 55 (sous-zones d'origine 457, 471 et 71), assemblées par `blocks`, en miroir, x 10..20, y 10..19. Sans monstres : 10790 (arrivée, Capitaine Brumaire), 10791, 10680 (Frère Dimanche), 4908 (tour, Portier). Décor d'origine (fougères, arches de peau, arbres d'automne, statue d'oiseau) remplacé par piliers, gargouilles, stèles et tombes ; arche 10719/10825/10669 et porte 10700 écartées.

## 2. Monstres

| Monstre | Niv. | PV | PA/PM | IA | Apparence | Sorts |
| --- | --- | --- | --- | --- | --- | --- |
| Corbeau du Mauvais Quart d'Heure | 32 | 360 | 7/4 | `FERKITER` | 281 | Croassement de Rappel, Coup de Vent d'Est |
| Frère Tire-la-Corde | 36 | 410 | 7/4 | `FERKITER` | 291 | Flèche de Carême, Nœud de Cloche |
| Gargouille Moussue | 42 | 510 | 7/4 | `FERTANK` | 498 | Crachat de Gouttière, Chute de Pierre, Peau de Granit |
| Choriste Évaporé | 40 | 440 | 8/4 | `FERHEALER` | 378 | Cantique Tiède, Fausse Note, Minute de Silence |
| Bedeau à Hallebarde | 46 | 550 | 8/4 | `FERPUSHER` | 290 | Hallebarde Protocolaire, Crochet de Quête, Tour d'Encensoir |
| Père Fulgence le Carillonneur | 50 | 1300 | 9/4 | `CLOFULGENCE` | 124 | Volée de Bourdon, Coup de Battant, Rappel à l'Ordre, Vêpres Tardives, Appel au Clocher |

Boss (`CloFulgence.groovy`) : bouclier et +20 % de dommages sous 70 % de vie, un corbeau s'il a moins de 2 alliés, Coup de Battant au contact, sinon Volée de Bourdon (attire de 3 cases). Faiblesse : eau.

## 3. Sorts

| Sort | PA | Portée | Zone | Effets |
| --- | --- | --- | --- | --- |
| Croassement de Rappel | 3 | 2-5 | Pa | damage air 15 21 |
| Coup de Vent d'Est | 3 | 1-2 | Pa | damage air 12 17 ; push 2 |
| Flèche de Carême | 3 | 2-6 | Pa | damage water 16 22 |
| Nœud de Cloche | 3 | 1-4 | Pa | damage water 12 16 ; pm_loss 1 1 |
| Crachat de Gouttière | 3 | 1-4 | Pa | damage water 13 18 |
| Chute de Pierre | 4 | 1-1 | Pa | damage earth 24 32 |
| Peau de Granit | 3 | 0-0 | Pa | shield 45 2 |
| Cantique Tiède | 4 | 0-5 | Pa | heal 20 26 |
| Fausse Note | 3 | 1-5 | Pa | damage fire 16 22 |
| Minute de Silence | 3 | 1-4 | Pa | damage air 11 15 ; pa_loss 1 1 |
| Hallebarde Protocolaire | 4 | 1-2 | Pa | damage earth 23 31 ; push 1 |
| Crochet de Quête | 3 | 2-5 | Pa | damage earth 13 18 ; pull 2 |
| Tour d'Encensoir | 4 | 1-3 | Cb | damage neutral 15 20 |
| Volée de Bourdon | 3 | 2-6 | Pa | damage fire 16 22 ; pull 3 |
| Coup de Battant | 4 | 1-1 | Pa | damage fire 27 36 |
| Rappel à l'Ordre | 3 | 1-4 | Cb | damage fire 13 18 ; pa_loss 1 1 |
| Vêpres Tardives | 2 | 0-0 | Pa | damage_pct 20 2 ; shield 60 2 |
| Appel au Clocher | 4 | 1-3 | Pa | summon 5201 1 |

## 4. Groupes

| Zone | Max | Monstres | Cartes |
| --- | --- | --- | --- |
| Pontons du Détroit | 2 | Corbeau du Mauvais Quart d'Heure | 4 |
| Nef de la Baleine | 2 | Corbeau du Mauvais Quart d'Heure, Frère Tire-la-Corde | 10 |
| Brumes du Détroit | 3 | Corbeau du Mauvais Quart d'Heure, Frère Tire-la-Corde | 5 |
| Parvis des Retardataires | 3 | Frère Tire-la-Corde, Choriste Évaporé, Gargouille Moussue | 8 |
| Cloître aux Douves | 4 | Gargouille Moussue, Choriste Évaporé | 7 |
| Beffrois Brûlés | 4 | Gargouille Moussue, Choriste Évaporé, Bedeau à Hallebarde | 9 |
| Haut Cimetière | 4 | Choriste Évaporé, Gargouille Moussue, Bedeau à Hallebarde | 8 |

## 5. Objets et sources

| Objet | Niv. | Tombe de (taux avant ×50) |
| --- | --- | --- |
| Patte de Corbeau Pointeur | 1 | Corbeau du Mauvais Quart d'Heure 65 % |
| Brume Décousue | 1 | Corbeau du Mauvais Quart d'Heure 40 %, Choriste Évaporé 30 % |
| Corde de Cloche | 1 | Frère Tire-la-Corde 65 % |
| Bouchon d'Oreille en Cire | 1 | Frère Tire-la-Corde 40 % |
| Cierge Mouillé | 1 | Choriste Évaporé 62 % |
| Linceul de Choriste | 1 | Choriste Évaporé 34 % |
| Granit Moussu | 1 | Gargouille Moussue 62 % |
| Perle de Gouttière | 1 | Gargouille Moussue 30 % |
| Casque de Bedeau Cabossé | 1 | Bedeau à Hallebarde 60 % |
| Poignée de Cérémonie | 1 | Bedeau à Hallebarde 30 % |
| Étoffe de Vêpres | 1 | Bedeau à Hallebarde 26 %, Père Fulgence le Carillonneur 50 % |
| Airain Fêlé | 1 | Père Fulgence le Carillonneur 60 % |
| Battant du Grand Bourdon | 1 | Père Fulgence le Carillonneur 80 % |
| Pain d'Office Rassis | 1 | Corbeau du Mauvais Quart d'Heure 2 % |
| Eau de Bénitier Habitée | 1 | Choriste Évaporé 2 % |
| Clé de la Dernière Volée | 1 | Frère Tire-la-Corde 2 % |
| Pavillon de Complaisance | 1 | Père Fulgence le Carillonneur 5 % |
| Fruit du Tocsin | 50 | Père Fulgence le Carillonneur 4 % |
| Arc à la Corde Raide | 34 | Corbeau du Mauvais Quart d'Heure 1 % |
| Dagues de Sacristie | 38 | Frère Tire-la-Corde 1 % |
| Grand Cierge de Chœur | 42 | Choriste Évaporé 1 % |
| Métronome de Combat | 47 | Bedeau à Hallebarde 1 % |
| Anneau du Dernier Quart d'Heure | 32 | Corbeau du Mauvais Quart d'Heure 2 % |
| Ceinture de Beffroi | 33 | Corbeau du Mauvais Quart d'Heure 2 % |
| Bottes de Corneille | 34 | Corbeau du Mauvais Quart d'Heure 1 % |
| Cape Plumée au Vol | 35 | Frère Tire-la-Corde 1 % |
| Coiffe de Guet | 36 | Frère Tire-la-Corde 1 % |
| Anneau de Libellule | 36 | Frère Tire-la-Corde 1 % |
| Ceinture des Douves | 37 | Frère Tire-la-Corde 1 % |
| Bottes de Surface | 39 | Gargouille Moussue 1 % |
| Ailes de Nef Inondée | 40 | Gargouille Moussue 1 % |
| Heaume à Antennes | 41 | Gargouille Moussue 1 % |
| Collier de Lichen | 42 | Gargouille Moussue 1 % |
| Alliance de Lierre | 42 | Gargouille Moussue 1 % |
| Ceinture de Corniche | 44 | Bedeau à Hallebarde 1 % |
| Bottes-Socle | 45 | Bedeau à Hallebarde 1 % |
| Masque de Gargouille Moussue | 46 | Bedeau à Hallebarde 1 % |
| Amulette du Carillon Fêlé | 45 | Choriste Évaporé 1 % |
| Ceinture de Sonneur | 46 | Choriste Évaporé 1 % |
| Poulaines de Vêpres | 47 | Bedeau à Hallebarde 1 % |
| Chape de Carillonneur | 48 | Bedeau à Hallebarde 1 % |
| Cagoule du Carillon Fêlé | 49 | Bedeau à Hallebarde 1 % (4/12 : panoplie intelligence complète hors donjon), Père Fulgence le Carillonneur 3 % |
| Ceinture de l'Ossuaire | 40 | Gargouille Moussue 1 % |
| Casque de Grand Bedeau | 47 | Bedeau à Hallebarde 1 % |
| Anneau du Retardataire | 50 | Père Fulgence le Carillonneur 2 % |

## 6. Panoplies (une par élément)

- **Panoplie du Carillon Fêlé** : Amulette du Carillon Fêlé, Ceinture de Sonneur, Poulaines de Vêpres, Chape de Carillonneur, Cagoule du Carillon Fêlé. 5 pièces : +70 Intelligence, +60 Vitalité, +7 Dommages, +25 Sagesse, +1 PA, +1 PM.
- **Panoplie de la Gargouille Moussue** : Collier de Lichen, Alliance de Lierre, Ceinture de Corniche, Bottes-Socle, Masque de Gargouille Moussue. 5 pièces : +70 Force, +60 Vitalité, +9 Renvoi de dommages, +10 Esquive PM, +1 PA, +1 PM.
- **Panoplie de la Libellule des Douves** : Anneau de Libellule, Ceinture des Douves, Bottes de Surface, Ailes de Nef Inondée, Heaume à Antennes. 5 pièces : +70 Chance, +60 Vitalité, +35 Prospection, +5 Dommages, +2 PM.
- **Panoplie du Corbeau de Beffroi** : Anneau du Dernier Quart d'Heure, Ceinture de Beffroi, Bottes de Corneille, Cape Plumée au Vol, Coiffe de Guet. 5 pièces : +70 Agilité, +60 Vitalité, +5 Coups critiques, +120 Initiative, +2 PM.

Libellule des Douves (chance) et Corbeau de Beffroi (agilité) sont des ajouts au texte d'origine.

## 7. Quêtes

**À la Bonne Heure** (niv. 33) : Capitaine Brumaire ne dort plus à cause des cloches. Coupe les cordes des Sonneurs et fais taire leurs corbeaux pour obtenir la clé de la tour.
- Vaincre des Corbeaux du Mauvais Quart d'Heure dans le Détroit des Cloches Sonnées et rapporter 6 Pattes de Corbeau Pointeur
- Vaincre des Frères Tire-la-Corde, au sud et à l'ouest du Détroit, et rapporter 5 Cordes de Cloche
- Retourner voir Capitaine Brumaire au ponton d'arrivée
- Récompense : 6000 XP, 900 kamas, 1 × Clé de la Dernière Volée, 3 × Pain d'Office Rassis

**Sonner les Cloches au Père** (niv. 48) : Frère Dimanche veut que Père Fulgence entende enfin raison. Comme il est sourd, il faudra parler avec les poings.
- Donner la Clé de la Dernière Volée au Portier Dur-de-la-Feuille, au pied de la tour des Clochers Engloutis
- Vaincre Père Fulgence le Carillonneur dans la 4e salle des Cryptes de la Dernière Volée
- Obtenir sur lui le Battant du Grand Bourdon et un Pavillon de Complaisance
- Les montrer à Frère Dimanche, près de la roulotte du Détroit
- Récompense : 15000 XP, 1900 kamas, 1 × Anneau du Retardataire

## 8. Donjon : Les Cryptes de la Dernière Volée

1. La Crypte des Absents (carte 1505) : 1 × Corbeau du Mauvais Quart d'Heure, 2 × Frère Tire-la-Corde
2. Le Vestiaire des Linceuls (carte 1504) : 1 × Frère Tire-la-Corde, 1 × Gargouille Moussue, 1 × Choriste Évaporé
3. La Sacristie du Vin Renversé (carte 12130) : 1 × Gargouille Moussue, 1 × Choriste Évaporé, 2 × Bedeau à Hallebarde
4. La Nef de Père Fulgence (carte 1507) : 1 × Père Fulgence le Carillonneur, 1 × Choriste Évaporé, 1 × Bedeau à Hallebarde, 1 × Frère Tire-la-Corde

## 9. Pas encore actif

- Fruit du Tocsin : passif (ricochet du sort sur les 4 cases voisines d'un mur, 50 %) et sort Volée de Bourdon du joueur (attire vers le mur ciblé). Le fruit ne donne que ses caractéristiques.
- La Volée de Bourdon de Père Fulgence attire vers lui, pas vers un mur.
- Tacle de la panoplie Gargouille Moussue : pas de caractéristique de tacle en 1.29, remplacé par l'esquive PM (et le renvoi de dommages).
