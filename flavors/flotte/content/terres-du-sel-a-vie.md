# Dossier de Design — Les Terres du Sel-à-Vie (`terres_du_sel_a_vie`)

> **Tranche de niveaux :** 15–35 · **Slug court :** `sel_` · **Navire-Base requis :** Voiles de Fortune-de-Pot (`fer_voiles_fortune_de_pot`) · **Amélioration débloquée :** Coque en Chêne-et-en-Os (`sel_coque_chene_et_os`)

> Dossier fourni par l'humain le 1/12/2026. Données jouables : `terres-du-sel-a-vie.json` (compilé par
> `scripts/build_flavor.py`). Écarts d'adaptation au moteur listés en fin de dossier.

---

## 1. Résumé humain de l'île

Une fois les vents côtiers vaincus, l'odeur te frappe avant la terre ferme : un mélange saisissant de marais salant, de potager inondé et de soupe aux choux oubliée sur le feu depuis cent ans. Sur **Les Terres du Sel-à-Vie**, les moulins tournent à l'envers et **L'Ordre du Bouillon-Cube** règne en maître sur les récoltes de gros sel. À leur tête, le colérique **Duc de la Moutarde-au-Nez** a fait de la gastronomie salée un art martial — et taxe jusqu'au bois flotté. Pour blinder ta coque et affronter les récifs de l'île suivante, il va falloir couper court à sa tambouille.

### Synthèse du Bestiaire

| ID | Nom | Niv. | PV | PA / PM | Archétype IA | Drop notable |
| --- | --- | --- | --- | --- | --- | --- |
| `sel_navet_navrant` | Navet Navrant | 17 | 155 | 6 / 4 | `melee_rusher` | `sel_fane_saline`, `sel_anneau_sel_fin` |
| `sel_mouette_a_sel` | Goéland Salé-Poivré | 21 | 195 | 6 / 4 | `ranged_kiter` | `sel_plume_saumuree`, `sel_bec_encroute` |
| `sel_epouvantail_trempe` | Épouvantail de Paille-en-Queue | 24 | 245 | 7 / 3 | `pusher_control` | `sel_paille_humide`, `sel_bois_flotte_sale` |
| `sel_marmiton_bouillon` | Marmiton du Bouillon-Cube | 28 | 280 | 7 / 4 | `support_healer` | `sel_cube_bouillon_ancien`, `sel_poireau_mutant` |
| `sel_sanglier_saumure` | Cochon-Salé | 31 | 340 | 7 / 4 | `tank_tackler` | `sel_couenne_cristallisee`, `sel_os_a_moelle_sale` |
| `sel_boss_duc_moutarde` | **Duc de la Moutarde-au-Nez** *(Boss)* | 35 | 430 | 8 / 4 | `boss_custom` | `sel_pot_moutarde_ducal`, `sel_fruit_grain_de_sel` |

### Synthèse des Équipements & Panoplies

| Catégorie | Nom | Niv. | Orientation 1.29 |
| --- | --- | --- | --- |
| Panoplie (5 pièces) | **Cul-Salé** (`sel_set_cul_sale`) | 22–26 | Chance / Prospection / +1 PM (set complet) |
| Panoplie (5 pièces) | **Chou-Fleur-de-Lys** (`sel_set_chou_fleur_de_lys`) | 30–34 | Intelligence / Sagesse / +1 PA (set complet) |
| Panoplie (5 pièces) | **Cochon-Salé** (`sel_set_cochon_sale`) | 27–31 | Force / Vitalité / Dommages fixes / +1 PA (set complet ; avec l'Amulette Dent-de-Cochon) |
| Panoplie (5 pièces) | **Goéland Chapardeur** (`sel_set_goeland_chapardeur`) | 21–26 | Agilité / Critique / +1 PM (set complet) |
| Hors-panoplie (2 pièces) | Anneau du Grain-de-Sel, Passoire de Vigie en Cuivre | 27–32 | Force-Agilité/Critique, Agilité/+PO/Initiative |
| Armes (4 types) | Arc Brin-de-Paille, Bâton Poireau-Géant, Hache de Boucher-Salé, Épée-Louche Royale | 22–34 | Air, Feu, Terre/Neutre, Eau (vol de vie) |

### Synthèse des Quêtes (2 max)

| ID | Titre | PNJ Donneur | Niv. | Récompense clé |
| --- | --- | --- | --- | --- |
| `sel_quest_mettre_son_grain_de_sel` | Mettre son Grain de Sel | Alain Gourmand | 18 | `cle_donjon_terres_du_sel_a_vie` + consommables |
| `sel_quest_la_moutarde_monte` | La Moutarde qui Monte au Nez | Maître Pot-au-Feu | 30 | Débloque l'Île 3 + `sel_anneau_grain_de_sel` |

---

## 2. Monstres & Comportement IA

| Monstre | Niv. | PV | PA/PM | XP | Kamas | For/Int/Cha/Agi/Sag | Rés. fixes N/T/F/E/A | Rés. % N/T/F/E/A | Sorts |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Navet Navrant | 17 | 155 | 6/4 | 230 | 28–52 | 55/15/35/25/15 | 2/3/0/2/0 | 0/15/-15/10/0 | Coup de Racine, Jus de Navet |
| Goéland Salé-Poivré | 21 | 195 | 6/4 | 320 | 38–70 | 15/20/50/65/20 | 1/0/1/2/3 | 0/-10/0/10/15 | Fiente au Gros Sel, Rafale Iodée |
| Épouvantail de Paille-en-Queue | 24 | 245 | 7/3 | 410 | 48–88 | 75/20/20/45/30 | 3/3/0/2/2 | 5/10/-15/5/10 | Faux Mouvement, Coup de Manche, Vent de Panique |
| Marmiton du Bouillon-Cube | 28 | 280 | 7/4 | 530 | 60–110 | 20/95/40/25/45 | 2/1/4/2/0 | 0/0/20/5/-10 | Potage Revigorant, Éclaboussure Bouillante, Pincée de Poivre |
| Cochon-Salé | 31 | 340 | 7/4 | 640 | 72–130 | 105/15/35/55/30 | 4/4/1/3/0 | 15/20/0/10/-15 | Charge Jambon, Croûte de Sel, Grognement Lourd |
| Duc de la Moutarde-au-Nez | 35 | 430 | 8/4 | 1450 | 210–340 | 120/85/80/45/55 | 5/6/0/4/2 | 15/25/-15/15/5 | Louche Ducale, Glyphe de Moutarde, Moutarde qui Monte, Appel du Potager |

Descriptions :
- **Navet Navrant** — « Un légume-racine si mauvais au goût que même la terre l'a recraché. Il court après les passants par pure rancune. » Rusher : va au contact, Coup de Racine deux fois, Jus de Navet à 2-3 cases pour retirer 1 PM.
- **Goéland Salé-Poivré** — « Il vole les sandwichs des marins depuis trois générations et assaisonne ses cibles en plein vol. » Kiter : Rafale Iodée pour repousser un ennemi proche, Fiente au Gros Sel à 4-5 cases, puis s'éloigne.
- **Épouvantail de Paille-en-Queue** — « Planté pour faire fuir les oiseaux, il a pris son poste tellement au sérieux qu'il chasse désormais les touristes. » Contrôle : attire (Faux Mouvement), repousse contre les murs (Coup de Manche), Vent de Panique en croix.
- **Marmiton du Bouillon-Cube** — « Disciple culinaire armé d'une louche réglementaire. Convaincu qu'un bon pot-au-feu guérit même les fractures ouvertes. » Soigneur : Potage Revigorant sous 70 %, Pincée de Poivre, Éclaboussure Bouillante puis recule.
- **Cochon-Salé** — « À force de patauger dans les marais salants, il s'est auto-conservé sur pattes. Très mauvais caractère, zéro finesse. » Tank : Croûte de Sel, se colle, Charge Jambon, Grognement Lourd (-1 PA).
- **Duc de la Moutarde-au-Nez** — « Grand Maître de l'Ordre du Bouillon-Cube. Il monte dans les tours à la moindre remarque sur l'assaisonnement. » Mécanique : *Moutarde qui Monte* (+25 % dommages après un coup au corps-à-corps), Glyphe de Moutarde (2 tours, dégâts Terre + retrait 1 PM), invoque un Navet s'il a moins de 2 alliés.

Drops (taux de base, seuil de prospection) :
- Navet : Fane Saline 0.72, Gros Sel Gris 0.50, Anneau de Sel Fin 0.02 (110)
- Goéland : Plume Saumurée 0.68, Gros Sel Gris 0.45, Bec Encroûté 0.24
- Épouvantail : Paille Humide 0.65, Bois Flotté Salé 0.34, Lambeau d'Épouvantail 0.22 (110)
- Marmiton : Cube de Bouillon Ancien 0.62, Louche Tordue 0.28 (110), Poireau Géant Muté 0.14 (130), Couronne Chou-Fleur-de-Lys 0.01, Sabots de Haute-Cuisine 0.01 (4/12 : panoplie intelligence complète hors donjon)
- Cochon-Salé : Couenne Cristallisée 0.64, Bois Flotté Salé 0.30, Os à Moelle Salé 0.18 (130)
- Duc : Pot de Moutarde Ducale 0.80, Os à Moelle Salé 0.50, Couronne Chou-Fleur-de-Lys 0.05 (140), Fruit du Grain-de-Sel 0.04 (100)

## 3. Sorts des monstres

| ID | Nom | PA | Portée | Zone | Effet principal |
| --- | --- | --- | --- | --- | --- |
| `sel_spell_coup_de_racine` | Coup de Racine | 3 | 1–1 | Cible | 14–19 Terre (2 par tour) |
| `sel_spell_jus_de_navet` | Jus de Navet | 3 | 1–3 | Cible | 10–14 Eau + retrait 1 PM |
| `sel_spell_fiente_au_gros_sel` | Fiente au Gros Sel | 3 | 2–5 | Cible | 13–18 Eau + retrait 1 PM |
| `sel_spell_rafale_iodee` | Rafale Iodée | 3 | 1–2 | Cible | 11–16 Air + poussée 2 cases |
| `sel_spell_faux_mouvement` | Faux Mouvement | 3 | 2–4 | Cible | 12–16 Terre + attirance 2 cases |
| `sel_spell_coup_de_manche` | Coup de Manche | 4 | 1–1 | Cible | 18–24 Neutre + poussée 2 cases |
| `sel_spell_vent_de_panique` | Vent de Panique | 3 | 1–3 | Croix 1 | 10–14 Air + retrait 1 PM |
| `sel_spell_potage_revigorant` | Potage Revigorant | 4 | 0–4 (sans LoS) | Cible | Soin 18–24 |
| `sel_spell_eclaboussure_bouillante` | Éclaboussure Bouillante | 3 | 1–4 | Cercle 1 | 15–21 Feu |
| `sel_spell_pincee_de_poivre` | Pincée de Poivre | 3 | 1–5 | Cible | 11–15 Air + retrait 2 PO (2 tours) |
| `sel_spell_charge_jambon` | Charge Jambon | 4 | 1–1 | Cible | 22–30 Terre |
| `sel_spell_croute_de_sel` | Croûte de Sel | 3 | 0–0 | Cible | +35 Bouclier (2 tours) |
| `sel_spell_grognement_lourd` | Grognement Lourd | 3 | 1–2 | Cible | 12–16 Neutre + retrait 1 PA |
| `sel_spell_louche_ducale` | Louche Ducale | 4 | 1–2 | Cible | 26–35 Terre + poussée 1 case |
| `sel_spell_glyphe_de_moutarde` | Glyphe de Moutarde | 4 | 1–5 (sans LoS) | Cercle 2 | Glyphe 2 tours : 16–22 Terre + retrait 1 PM |
| `sel_spell_moutarde_qui_monte` | Moutarde qui Monte | 2 | 0–0 | Cible | +25 % Dommages +1 PM (2 tours) |
| `sel_spell_appel_du_potager` | Appel du Potager | 4 | 1–3 | Cible | Invoque un `sel_navet_navrant` |

## 4. Ressources, consommables, clé, amélioration du navire

| ID | Nom | Rareté | Valeur | Description |
| --- | --- | --- | --- | --- |
| `sel_fane_saline` | Fane Saline | commun | 9 | Verte dehors, croquante de sel dedans. Aucun lapin survivant n'accepte d'y toucher. |
| `sel_gros_sel_gris` | Gros Sel Gris | commun | 10 | Tellement grossier qu'il raye les assiettes et les armures. |
| `sel_plume_saumuree` | Plume Saumurée | commun | 12 | Ne pourrit jamais, ne sèche jamais, pique toujours les yeux. |
| `sel_bec_encroute` | Bec Encroûté de Sel | peu commun | 24 | A servi à ouvrir des huîtres, des caisses et deux ou trois chapeaux. |
| `sel_paille_humide` | Botte de Paille Humide | commun | 14 | Lourde comme du plomb, inflammable uniquement si on la regarde très méchamment. |
| `sel_bois_flotte_sale` | Bois Flotté Salé | peu commun | 28 | Tellement gorgé de saumure qu'il est devenu plus dur que du chêne de chantier. |
| `sel_tissu_epouvantail` | Lambeau d'Épouvantail | peu commun | 26 | Un bout de manteau rapiécé qui fait encore fuir les corbeaux par réflexe. |
| `sel_cube_bouillon_ancien` | Cube de Bouillon Ancien | commun | 18 | Daterait d'avant La Coupure. Sert indifféremment de condiment ou de munition de fronde. |
| `sel_louche_tordue` | Louche Tordue | peu commun | 34 | Légèrement courbée sur la droite pour servir la soupe dans les coins. |
| `sel_poireau_mutant` | Poireau Géant Muté | rare | 65 | Pèse quatre kilos et vibre légèrement quand on prononce le mot « vinaigrette ». |
| `sel_couenne_cristallisee` | Couenne Cristallisée | commun | 22 | Plus résistante qu'un pavois réglementaire et nettement plus odorante. |
| `sel_os_a_moelle_sale` | Os à Moelle Salé | rare | 70 | Solide comme de la pierre. Les charpentiers locaux s'en servent de renfort de coque. |
| `sel_pot_moutarde_ducal` | Pot de Moutarde Ducale | rare | 140 | L'emblème de l'Ordre du Bouillon-Cube. Ne surtout pas ouvrir face au vent. |
| `sel_bouillon_tiede` | Bol de Bouillon Tiède | consommable | 35 | Rend 110 PV hors combat. |
| `sel_soupe_a_la_grimace` | Soupe à la Grimace | consommable | 65 | Rend 190 PV hors combat. |
| `cle_donjon_terres_du_sel_a_vie` | Clé de la Marmite Royale | clé | 85 | Une grosse cuillère percée qui ouvre les cuisines fortifiées du Duc de la Moutarde-au-Nez. |
| `sel_coque_chene_et_os` | Coque en Chêne-et-en-Os | amélioration | 0 | Débloque `detroit_des_cloches_sonnees` (île 3). |

## 5. Armes (niv. 22–34)

| ID | Nom | Type | Niv. | PA | PO | Élément & jet | Stats | Condition |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `sel_arc_brin_de_paille` | Arc Brin-de-Paille | arc | 22 | 4 | 2–6 | Air 13–19 (CC 1/30, +7) | Agi 18–32, Crit 2–4, Ini 40–80 | agility >= 45 |
| `sel_baton_poireau_geant` | Bâton Poireau-Géant | bâton | 26 | 4 | 1 | Feu 16–23 (CC 1/40, +8) | Int 20–36, Sag 12–22, Dom 2–4 | intelligence >= 55 |
| `sel_hache_de_boucher_sale` | Hache de Boucher-Salé | hache | 30 | 4 | 1 | Terre 19–27 + Neutre 6–9 (CC 1/35, +10) | For 22–40, Vit 20–35, Crit 2–3 | strength >= 65 |
| `sel_epee_louche_royale` | Épée-Louche Royale | épée | 34 | 4 | 1 | Eau 20–29 vol de vie (CC 1/40, +9) | Cha 24–42, PP 12–22, Vit 22–38 | chance >= 70 |

## 6. Équipements & panoplies

**Cul-Salé** (chance, niv. 22–26) : Anneau de Sel Fin (Cha 15–26, PP 8–16), Ceinture du Marais Salant (Cha 16–28,
Vit 15–28, PP 8–15), Cape en Toile de Saumure (Cha 18–32, Vit 18–30, Dom 2–4), Béret du Cul-Salé (Cha 20–35,
Vit 18–32, PP 10–18), Bottes du Paludier Pressé (Cha 20–34, Vit 16–30, Ini 45–85).
Bonus : 2 → Cha 15, PP 10 ; 3 → Cha 28, PP 18, Vit 20 ; 4 → Cha 40, PP 25, Vit 32, Ini 60 ; 5 → Cha 55, PP 35, Vit 45, +1 PM.

**Chou-Fleur-de-Lys** (intelligence, niv. 30–34) : Amulette Bouillon-Cube (+1 PA, Int 20–36, Sag 15–26, Dom 2–4), Cape
Feuille-de-Chou (Int 22–38, Vit 22–38, Sag 12–22), Tablier de l'Ordre du Bouillon (Int 22–40, Vit 20–36, Dom 3–5),
Couronne Chou-Fleur-de-Lys (Int 25–44, Sag 16–28, Vit 24–42), Sabots de Haute-Cuisine (Int 24–42, Vit 24–40, Sag 14–25).
Bonus : 2 → Int 15, Sag 10 ; 3 → Int 30, Sag 18, Vit 25 ; 4 → Int 45, Sag 25, Vit 45, Dom 4 ; 5 → Int 60, Sag 35, Vit 65, Dom 6, +1 PA.

**Hors panoplie** : Anneau du Grain-de-Sel (For 16–28, Agi 16–28, Crit 2–4), Amulette Dent-de-Cochon (+1 PA, For 22–38,
Vit 20–36, %Dom 8–16), Passoire de Vigie en Cuivre (Agi 24–42, +1 PO, Ini 60–110).

## 7. Recettes de craft

Clé : 4 Gros Sel Gris, 3 Cubes de Bouillon, 2 Louches Tordues. Bouillon Tiède : 3 Fanes, 2 Gros Sels. Soupe à la
Grimace : 2 Cubes, 3 Fanes, 1 Poireau. Coque : 1 Pot Ducal, 8 Bois Flottés, 4 Os à Moelle, 6 Couennes. Fruit du
Grain-de-Sel : 5 Pots Ducaux, 4 Poireaux, 4 Os, 15 Gros Sels. Équipements et armes : recettes à base des ressources
de l'île (voir le dossier d'origine).

## 8. Donjon : La Marmite Royale (niv. recommandé 32, clé `cle_donjon_terres_du_sel_a_vie`)

| Salle | Nom | Monstres |
| --- | --- | --- |
| 1 | Le Potager Inondé | 2 Navets Navrants, 1 Goéland |
| 2 | Les Bassins de Saumure | 1 Goéland, 2 Épouvantails, 1 Marmiton |
| 3 | Le Saloir Fortifié | 1 Épouvantail, 1 Marmiton, 2 Cochons-Salés |
| 4 (boss) | La Cuisine du Duc de la Moutarde-au-Nez | Duc, 1 Marmiton, 1 Cochon-Salé, 1 Goéland |

Fruit d'Écho : **Fruit du Grain-de-Sel** — passif : la première attaque du porteur qui touche un ennemi chaque tour
tente de lui retirer 1 PM ; sort signature **Addition Salée** (4 PA, 1–5, glyphe Eau 14–20 + retrait 1 PM, 2 tours).

## 9. PNJ & quêtes

- **Alain Gourmand** (paludier philosophe, Ponton du Marais Salant) : « La Coupure ? Trop de sel d'un coup dans la mer,
  ça a tout fait trancher. C'est basique. » / « Si tu veux mon avis — et même si tu le veux pas — tes bottes manquent de
  poivre. » / « Les Navets Navrants ? On les a jamais plantés, ils sont venus tout seuls pour gâcher l'ambiance. »
- **Maître Pot-au-Feu** (charpentier-cuisinier déchu, Moulin à l'Envers) : « Le Duc m'a banni parce que j'ai mis de
  l'eau bouillante dans le bouillon. Des barbares, je te dis ! » / « Pour passer les récifs du Détroit des Cloches
  Sonnées, faut une coque en bois salé et en os à moelle. » / « Un conseil contre le Duc : le frappe pas au nez. »

**Mettre son Grain de Sel** (Alain, niv. 18) : tuer 5 Navets, rapporter 6 Gros Sels Gris, préparer 1 Bouillon Tiède,
le faire goûter à Alain. Récompenses : 1200 XP, 320 kamas, Clé de la Marmite Royale, 2 Soupes à la Grimace.

**La Moutarde qui Monte au Nez** (Pot-au-Feu, niv. 30, après la précédente) : vaincre le Duc dans la Marmite Royale,
obtenir la Coque en Chêne-et-en-Os toute faite (elle tombe du Duc), la montrer à Pot-au-Feu. Récompenses : 2800 XP, 650 kamas, Pot de Moutarde
Ducale, Anneau du Grain-de-Sel. Débloque l'île 3 (Détroit des Cloches Sonnées).

---

## Adaptation au moteur (2/12/2026)

- **Cartes** : Champs d'Astrub (sous-zone 98) + calanques d'Astrub (335), 50 cartes, retournées gauche-droite (les
  moulins tournent à l'envers) ; donjon = les 4 salles du donjon des Champs (9768-9771).
- **Quêtes** : dialogues à états (conditions `QE`/`QT`/`PO`), suivies dans « Tes quêtes » (`QuestService`, plus aucun objet
  « Mission »). « Tuer 5 Navets » = rapporter 5 Fanes Salines (seuls les Navets en lâchent) ; « fabriquer » = montrer
  l'objet (le craft n'existe pas : bouillon et coque tombent des monstres). Le pot ducal et la coque sont montrés, jamais
  repris (donc pas rendus).
- **Panoplies** : une par élément (demande de l'humain) : ajout du **Cochon-Salé** (force, avec l'Amulette
  Dent-de-Cochon) et du **Goéland Chapardeur** (agilité).
- **Tout équipement droppable** (provisoire, sans craft), clé comprise (Marmitons).
- **Pas encore** : mécanique « Moutarde qui Monte » sur coup au contact (le boost se déclenche sous 75 % de vie),
  passif et sort du Fruit d'Écho, île 3. La Glyphe de Moutarde brûle aussi à la pose (sinon l'IA ne la lance pas).
