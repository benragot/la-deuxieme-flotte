# Dossier de Design — La Caldeira des Forges Molles (`caldeira_des_forges_molles`)

> **Niveaux :** 55–75 · **Préfixe :** `cal_` · **Navire requis :** Blindage en Cuivre Ignifugé (île 4, 50317) · **Amélioration débloquée :** Grappin-Treuil à Poulies (50417, île 6)

> Données jouables : `caldeira-des-forges-molles.json`. Écarts d'adaptation en fin de dossier.

## 1. Résumé

Un volcan éventré, des hauts-fourneaux penchés et des fumerolles soufrées. La **Guilde du Marteau Mou** y forge des lames qui plient : elle a oublié la trempe, mais sa mauvaise foi est incassable. Son patron, **Maître Rognard l'Enclume-Fendue**, jure que « clong » est le bruit normal d'une enclume.

## 2. Zones (est → nord-ouest)

| Zone | Cartes | Monstres | Taille max |
| --- | --- | --- | --- |
| Débarcadère, Bassin de Trempe, grotte de la Fonderie | 3 | aucun | – |
| Fumerolles du Quai | 6 | Coq de Forge, Apprenti Ramolli | 2 |
| Sentier des Soufflets | 8 | Apprenti Ramolli, Souffleur au Ventre Mou | 3 |
| Coulées de Laitier | 7 | Apprenti Ramolli, Souffleur au Ventre Mou, Scarabée de Laitier | 3 |
| Hauts-Fourneaux Penchés | 7 | Souffleur au Ventre Mou, Scarabée de Laitier | 4 |
| Plaine des Enclumes | 11 | Scarabée de Laitier, Golem de Mâchefer | 4 |
| Corniche du Marteau Mou | 9 | Souffleur au Ventre Mou, Scarabée de Laitier, Golem de Mâchefer | 4 |

## 3. Monstres

| Monstre | Niv. | PV | PA/PM | XP | Kamas | IA | Sorts | Drops (taux % avant ×50) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Coq de Forge | 55 | 680 | 8/4 | 2500 | 150–260 | FERKITER | Cocorico Ardent, Battement de Soufflet | Plume de Coq de Forge 60, Charbon Vexé 40, Bière de Fonte 2, Dague Courant d'Air 2, Casque de l'Apprenti Fuyard 1, Cape Prise-dans-la-Porte 1, Slip Ignifugé 1 |
| Apprenti Ramolli | 58 | 730 | 8/4 | 2850 | 160–280 | FERRUSHER | Pioche Molle, Clou Tordu, Réclamation du Client | Foulard Roussi 65, Lingot de Fer Mou 40, Bière de Fonte 2, Bottes Prends-tes-Jambes 1, Amulette Sauve-qui-Peut 1, Coiffe de la Trempe Oubliée 1, Cape de la Trempe Oubliée 1, Pelle du Bassin 1 |
| Souffleur au Ventre Mou | 62 | 790 | 8/4 | 3400 | 185–310 | FERHEALER | Tisane de Braises, Souffle Tiède, Fumée dans les Yeux | Mèche de Souffleur 55, Pépite de Cuivre Tiède 30, Fiole de Trempe 2, Ceinture Pschitt 1, Bottes du Bassin 1, Anneau du Dernier Bain 1, Coiffe du Souffleur de Braise 1, Cape du Souffleur de Braise 1, Anneau Bien Trempé 1 |
| Scarabée de Laitier | 66 | 870 | 8/5 | 4000 | 205–340 | FERPUSHER | Bousculade en Fusion, Crachat de Laitier | Scorie Collante 55, Casque à Moitié Fondu 30, Clé de la Fonderie 2, Ceinture à Soufflets 1, Bottes Marche-sur-Braise 1, Amulette Dernière-Étincelle 1, Hache Flambée 1, Casque du Contremaître 1 |
| Golem de Mâchefer | 70 | 960 | 9/4 | 4900 | 235–390 | FERTANK | Poing de Mâchefer, Recuit de Surface, Aimant Rancunier | Épaulette de Mâchefer 55, Lame Pliée en Deux 30, Pommeau de Mauvaise Foi 20, Clé de la Fonderie 2, Masque de Tôle Recuite 1, Cape de Tôle Recuite 1, Ceinture à Lames Molles 1, Sabots de Tôle Recuite 1, Pendentif de Scorie 1 |
| Maître Rognard l'Enclume-Fendue | 75 | 2300 | 10/5 | 25000 | 850–1300 | CALROGNARD | Marteau-Pilon, Coulée de Laitier, Chauffé à Blanc, Embauche Forcée, Pince à Creuset | Éclat de l'Enclume Fendue 80, Grappin-Treuil à Poulies 5, Botte Trouée de Rognard 60, Pommeau de Mauvaise Foi 50, Fruit de la Trempe 4, Anneau Écrou-Recuit 2, Marteau Pas Si Mou 2, Fiole de Trempe 2, Ceinture Pschitt 1 |

Faiblesses : eau pour le Coq, le Souffleur, le Scarabée et Rognard ; air pour l'Apprenti et le Golem.

## 4. Sorts des monstres

| Sort | PA | Portée | Zone | Effets |
| --- | --- | --- | --- | --- |
| Cocorico Ardent | 4 | 2–6 | Pa | damage fire 20 28 |
| Battement de Soufflet | 4 | 1–2 | Pa | damage air 18 25 ; push 2 |
| Pioche Molle | 4 | 1–1 | Pa | damage earth 22 30 |
| Clou Tordu | 3 | 2–5 | Pa | damage earth 15 21 ; pm_loss 1 1 |
| Réclamation du Client | 2 | 1–3 | Pa | damage neutral 10 14 ; pa_loss 1 1 |
| Tisane de Braises | 4 | 0–5 | Pa | heal 22 30 |
| Souffle Tiède | 4 | 1–5 | Cb | damage fire 20 28 |
| Fumée dans les Yeux | 2 | 1–6 | Pa | damage air 9 13 ; po_loss 2 2 |
| Bousculade en Fusion | 4 | 1–1 | Pa | damage fire 24 33 ; push 3 |
| Crachat de Laitier | 4 | 2–5 | Xb | damage earth 19 27 ; pm_loss 1 1 |
| Poing de Mâchefer | 4 | 1–1 | Pa | damage earth 26 35 |
| Recuit de Surface | 3 | 0–0 | Pa | shield 90 2 |
| Aimant Rancunier | 3 | 2–6 | Pa | damage neutral 14 20 ; pull 3 |
| Marteau-Pilon | 4 | 1–2 | Pa | damage earth 30 42 ; push 2 |
| Coulée de Laitier | 4 | 1–6 | Cc | damage fire 16 22 ; glyph 5418 2 2 |
| Chauffé à Blanc | 2 | 0–0 | Pa | damage_pct 25 2 ; pm_bonus 1 2 |
| Embauche Forcée | 4 | 1–3 | Pa | summon 5402 1 |
| Laitier au Sol | 0 | 0–0 | Pa | damage fire 18 25 |
| Pince à Creuset | 3 | 2–7 | Pa | damage earth 15 21 ; pull 3 |

## 5. Armes et hors-panoplie

| Objet | Niv. | Dégâts | Stats |
| --- | --- | --- | --- |
| Dague Courant d'Air | 56 | air 17–24 | agility 30–48, crit 2–4, initiative 60–120 |
| Pelle du Bassin | 61 | lifesteal_water 22–31 | chance 32–50, prospection 12–22, vitality 35–60 |
| Hache Flambée | 67 | fire 36–51 | intelligence 34–53, vitality 40–65, flatDamage 3–6 |
| Marteau Pas Si Mou | 74 | earth 36–50 + neutral 7–11 | strength 38–58, vitality 50–85, percentDamage 8–16 |
| Anneau Bien Trempé | 64 | – | strength 28–44, intelligence 28–44, crit 2–4 |
| Casque du Contremaître | 68 | – | intelligence 28–44, chance 28–44, po 1–1 |
| Pendentif de Scorie | 71 | – | pa 1, agility 30–46, strength 30–46, vitality 40–70 |

## 6. Panoplies (5 pièces, une par élément)

**Panoplie du Souffleur de Braise** : Coiffe du Souffleur de Braise (65) ; Cape du Souffleur de Braise (66) ; Ceinture à Soufflets (67) ; Bottes Marche-sur-Braise (+1 PM, 68) ; Amulette Dernière-Étincelle (69).
Bonus : 2 → intelligence 25, flatDamage 3 ; 3 → intelligence 45, flatDamage 5, vitality 30 ; 4 → intelligence 65, flatDamage 8, vitality 55 ; 5 → intelligence 90, flatDamage 12, vitality 90, pa 1.

**Panoplie de Tôle Recuite** : Masque de Tôle Recuite (71) ; Cape de Tôle Recuite (72) ; Ceinture à Lames Molles (70) ; Sabots de Tôle Recuite (+1 PM, 73) ; Anneau Écrou-Recuit (74).
Bonus : 2 → strength 25, crit 2 ; 3 → strength 45, crit 3, vitality 30 ; 4 → strength 65, crit 4, vitality 55, res_pct_fire 4, res_pct_earth 4, res_pct_neutral 4 ; 5 → strength 90, crit 6, vitality 90, res_pct_fire 4, res_pct_earth 4, res_pct_neutral 4, pa 1.

**Panoplie de la Trempe Oubliée** : Coiffe de la Trempe Oubliée (59) ; Cape de la Trempe Oubliée (60) ; Ceinture Pschitt (61) ; Bottes du Bassin (+1 PM, 62) ; Anneau du Dernier Bain (63).
Bonus : 2 → chance 25, prospection 10 ; 3 → chance 45, prospection 18, vitality 30 ; 4 → chance 65, prospection 26, vitality 55, wisdom 15 ; 5 → chance 90, prospection 36, vitality 90, wisdom 15, pm 1.

**Panoplie de l'Apprenti Fuyard** : Casque de l'Apprenti Fuyard (55) ; Cape Prise-dans-la-Porte (56) ; Slip Ignifugé (57) ; Bottes Prends-tes-Jambes (+1 PM, 58) ; Amulette Sauve-qui-Peut (58).
Bonus : 2 → agility 25, initiative 60 ; 3 → agility 45, initiative 100, vitality 30 ; 4 → agility 65, initiative 150, vitality 55, crit 3 ; 5 → agility 90, initiative 220, vitality 90, crit 3, pm 1.

## 7. Donjon : La Fonderie des Lames Molles (Clé de la Fonderie)

| Salle | Monstres |
| --- | --- |
| Le Hall des Lames Tordues | 1 × Coq de Forge, 2 × Apprenti Ramolli |
| La Salle des Soufflets | 1 × Apprenti Ramolli, 1 × Souffleur au Ventre Mou, 2 × Scarabée de Laitier |
| Le Dépôt de Mâchefer | 1 × Souffleur au Ventre Mou, 1 × Scarabée de Laitier, 2 × Golem de Mâchefer |
| L'Atelier de l'Enclume Fendue | 1 × Maître Rognard l'Enclume-Fendue, 1 × Souffleur au Ventre Mou, 1 × Scarabée de Laitier, 1 × Golem de Mâchefer |

## 8. Fruit de la Trempe (Fruit d'Écho)

Passif : finir son tour adjacent à l'eau ou à la lave applique **Chauffé à Blanc** (+25 % dégâts au prochain sort, -15 % résistances). Sort : **Bond du Marteau-Pilon** (saute par-dessus l'eau jusqu'à 4 cases, repousse en anneau à l'impact). Pas encore actifs dans le moteur : l'objet ne donne que ses caractéristiques.

## 9. PNJ et quêtes

- **Gaston Lescarbille** (carte 12139) : Docker-passeur du Débarcadère. Quête « Battre le Fer Pendant qu'il est Mou » ; traversées vers les îles 4 et 6.
- **Pépé Trempette** (carte 12147) : Dernier trempeur de l'île, Bassin de Trempe. Quête « L'Enclume et la Mauvaise Foi ».
- **Vigile de la Fonderie** (carte 4693) : Entrée du donjon « La Fonderie des Lames Molles » : prend la clé et fait entrer.

**Battre le Fer Pendant qu'il est Mou** (niv. 55) : Vaincre des Apprentis Ramollis (Fumerolles du Débarcadère) et rapporter 5 Foulards Roussis ; Rapporter 5 Plumes de Coq de Forge (Coqs de Forge, mêmes cartes) ; Revoir Gaston Lescarbille au Débarcadère. Récompenses : 20000 XP, 1500 kamas, 1 × Clé de la Fonderie, 3 × Fiole de Trempe.

**L'Enclume et la Mauvaise Foi** (niv. 70) : Entrer dans la Fonderie des Lames Molles (Vigile, bout de la Corniche au nord-ouest) et vaincre Maître Rognard dans la 4e salle ; Montrer l'Éclat de l'Enclume Fendue (Maître Rognard) ; Montrer un Grappin-Treuil à Poulies (Maître Rognard) ; Revoir Pépé Trempette au Bassin de Trempe. Récompenses : 42000 XP, 3500 kamas, 1 × Anneau Bien Trempé.

## Adaptation au moteur

- **Cartes** : 51 cartes (sous-zones 280, 72 et 53) assemblées par `blocks`, en miroir ; x -27..-12, y -6..8. Enclos et
  remparts écartés ; gibets, croix, tombes et arbres blancs remplacés par basalte, fourneaux, wagonnets et caisses.
- **« Eau »** = coulées de lave du décor (cases non praticables). Pas d'enclume géante parmi les images de décor du
  client : statues au marteau et hauts-fourneaux à la place.
- **Donjon** : salles 10191, 10193, 10195 et 10194 (sous-zone 338, plus « forge » que la 94).
- **Sans craft** : tout tombe des monstres. Panoplies Trempe Oubliée (chance) et Apprenti Fuyard (agilité) ajoutées.
- **Boss** : IA `CalRognard` ; poussée simple au lieu de l'anneau ; la Coulée de Laitier brûle aussi à la pose.
