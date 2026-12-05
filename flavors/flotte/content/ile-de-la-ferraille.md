# Dossier de Design — L'Île de la Ferraille (`ile_de_la_ferraille`)

> **Tranche de niveaux :** 1–20 · **Slug court :** `fer_` · **Navire-Base requis :** Aucun (Zone de départ) · **Amélioration débloquée :** Voiles de Fortune-de-Pot (`fer_voiles_fortune_de_pot`)

---

## 1. Résumé humain de l'île

Échoué sur un tas de coques éventrées au milieu d'un lagon de mazout, l'archipel commence ici : sur **L'Île de la Ferraille**, personne ne sait réparer un navire, mais tout le monde a un avis sur la bonne taille de clé à molette. Depuis La Coupure, la **Confrérie des Vis-Sans-Fin** s'est mise en tête qu'un boulon géant caché sous la casse empêche l'océan de se vider par le fond. À sa tête, le terrible **Yvon Rouiller** réquisitionne toute la tôle et les vieux draps du coin pour « sécuriser le bouchon ». Si tu veux rapiécer ton rafiot et prendre le large, va falloir faire sauter quelques boulons.

### Synthèse du Bestiaire

| ID | Nom | Niv. | PV | PA / PM | Archétype IA | Drop notable |
| --- | --- | --- | --- | --- | --- | --- |
| `piou_mazoute` | Piou Mazouté | 3 | 35 | 5 / 4 | `ranged_kiter` | `plume_mazoutee`, `fer_anneau_mazoute` |
| `fer_rat_de_cale` | Rat d'Égout-dron | 6 | 52 | 5 / 3 | `melee_rusher` | `fer_dent_rouillee`, `fer_queue_caoutchouc` |
| `fer_crabe_cle_molette` | Crabe à Clé-à-Molette | 9 | 75 | 5 / 3 | `tank_tackler` | `fer_pince_de_douze`, `fer_carapace_tole` |
| `fer_marmite_fuyarde` | Marmite qui Fuit | 12 | 85 | 6 / 3 | `support_healer` | `fer_couvercle_cabosse`, `fer_huile_de_coude` |
| `fer_boulon_pousseur` | Écrou-Bâton | 15 | 105 | 6 / 3 | `pusher_control` | `fer_boulon_sans_fin`, `fer_ressort_tendu` |
| `fer_boss_yvon_rouiller` | **Yvon Rouiller** *(Boss)* | 20 | 140 | 6 / 4 | `boss_custom` | `fer_ecrou_sacre_yvon`, `fer_fruit_coup_de_boulon` |

### Synthèse des Équipements & Panoplies

| Catégorie | Nom | Niv. | Orientation 1.29 |
| --- | --- | --- | --- |
| Panoplie (5 pièces) | **Goudron-et-Plumes** (`fer_set_goudron_plumes`) | 7–10 | Agilité / Critique / +1 PM (set complet) |
| Panoplie (5 pièces) | **Brico-Lourd** (`fer_set_brico_lourd`) | 16–18 | Force / Vitalité / Dommages fixes / +1 PA (set complet) |
| Panoplie (5 pièces) | **Soudeur Fou** (`fer_set_soudeur_fou`) | 11–14 | Intelligence / Vitalité / Dommages fixes / +1 PA (set complet ; avec l'Amulette Louche-Chaude) |
| Panoplie (5 pièces) | **Marée Noire** (`fer_set_maree_noire`) | 13–17 | Chance / Prospection / Dommages fixes / +1 PA (set complet ; avec l'Anneau Rondelle-du-Bonheur) |
| Hors-panoplie (1 pièce) | Passoire de Sagesse | 15 | Sagesse, Vitalité |
| Armes (4 types) | Dague Ouvre-Boîte, Baguette du Soudeur, Marteau Clé-de-Douze, Pelle à Gravats | 9–17 | Air, Feu, Terre/Neutre, Eau |

### Synthèse des Quêtes (2 max)

| ID | Titre | PNJ Donneur | Niv. | Récompense clé |
| --- | --- | --- | --- | --- |
| `fer_quest_plumes_au_beurre_noir` | Des Plumes dans l'Engrenage | Gertrude du Dégrippant | 4 | `cle_donjon_ile_de_la_ferraille` + consommables |
| `fer_quest_boulon_du_destin` | Vis-à-Vis avec Yvon | Jean-Marteau de la Bricole | 15 | Débloque le départ vers l'Île 2 + `fer_anneau_rondelle_chance` |

---

## 2. Monstres & Comportement IA

```yaml
monsters:
  - id: piou_mazoute
    name: "Piou Mazouté"
    level: 3
    isBoss: false
    hp: 35
    pa: 5
    pm: 4
    baseXp: 28
    kamasMin: 4
    kamasMax: 10
    description: "Un volatile qui a plongé dans la mauvaise cale. Il ne vole plus, mais il glisse à une vitesse inquiétante."
    stats:
      strength: 5
      intelligence: 5
      chance: 15
      agility: 20
      wisdom: 5
    resistances:
      flat: { neutral: 0, earth: 0, fire: 0, water: 1, air: 1 }
      percent: { neutral: 0, earth: 0, fire: -10, water: 10, air: 5 }
    spellIds:
      - fer_spell_crachat_mazout
      - fer_spell_coup_daile_gras
    ai:
      archetype: ranged_kiter
      preferredDistance: "3-4"
      behaviorRules:
        - "Si un ennemi est au corps-à-corps (distance 1), lancer fer_spell_coup_daile_gras pour le repousser avant de reculer."
        - "Sinon, se placer à 3 ou 4 cases en ligne de vue et lancer fer_spell_crachat_mazout."
        - "Après avoir attaqué, utiliser les PM restants pour maximiser la distance ou casser la ligne de vue derrière un obstacle #."
    drops:
      - { itemId: plume_mazoutee, baseDropRate: 0.70, ppThreshold: 100 }
      - { itemId: fer_goutte_mazout, baseDropRate: 0.45, ppThreshold: 100 }
      - { itemId: fer_toile_sac_poisseuse, baseDropRate: 0.18, ppThreshold: 100 }
      - { itemId: fer_anneau_mazoute, baseDropRate: 0.02, ppThreshold: 100 }

  - id: fer_rat_de_cale
    name: "Rat d'Égout-dron"
    level: 6
    isBoss: false
    hp: 52
    pa: 5
    pm: 3
    baseXp: 55
    kamasMin: 8
    kamasMax: 18
    description: "Il a mangé tellement de fil de fer qu'on peut capter la météo en tirant sur sa queue."
    stats:
      strength: 22
      intelligence: 5
      chance: 10
      agility: 15
      wisdom: 10
    resistances:
      flat: { neutral: 1, earth: 1, fire: 0, water: 0, air: 0 }
      percent: { neutral: 5, earth: 5, fire: -5, water: 0, air: -5 }
    spellIds:
      - fer_spell_morsure_tetanos
      - fer_spell_grignotage_cable
    ai:
      archetype: melee_rusher
      preferredDistance: "1"
      behaviorRules:
        - "Foncer en ligne directe vers l'ennemi le plus proche pour atteindre le corps-à-corps."
        - "Au corps-à-corps, lancer fer_spell_grignotage_cable en priorité pour tenter le retrait PA, puis fer_spell_morsure_tetanos."
        - "Ne jamais reculer volontairement en fin de tour."
    drops:
      - { itemId: fer_dent_rouillee, baseDropRate: 0.65, ppThreshold: 100 }
      - { itemId: fer_goutte_mazout, baseDropRate: 0.40, ppThreshold: 100 }
      - { itemId: fer_queue_caoutchouc, baseDropRate: 0.22, ppThreshold: 100 }

  - id: fer_crabe_cle_molette
    name: "Crabe à Clé-à-Molette"
    level: 9
    isBoss: false
    hp: 75
    pa: 5
    pm: 3
    baseXp: 90
    kamasMin: 12
    kamasMax: 26
    description: "Sa pince droite est réglable du 8 au 19. Sa pince gauche ne lâche jamais l'affaire."
    stats:
      strength: 32
      intelligence: 5
      chance: 15
      agility: 22
      wisdom: 10
    resistances:
      flat: { neutral: 2, earth: 2, fire: 0, water: 1, air: 0 }
      percent: { neutral: 10, earth: 10, fire: -10, water: 5, air: 0 }
    spellIds:
      - fer_spell_pince_de_douze
      - fer_spell_serrage_de_boulon
    ai:
      archetype: tank_tackler
      preferredDistance: "1"
      behaviorRules:
        - "Si fer_spell_serrage_de_boulon est disponible et que le crabe n'a pas de bouclier actif, le lancer en début de tour."
        - "Se coller à l'ennemi ayant le moins d'agilité ou le plus de portée pour le tacler au contact."
        - "Frapper avec fer_spell_pince_de_douze dès que l'ennemi est au corps-à-corps."
    drops:
      - { itemId: fer_pince_de_douze, baseDropRate: 0.60, ppThreshold: 100 }
      - { itemId: fer_carapace_tole, baseDropRate: 0.28, ppThreshold: 100 }

  - id: fer_marmite_fuyarde
    name: "Marmite qui Fuit"
    level: 12
    isBoss: false
    hp: 85
    pa: 6
    pm: 3
    baseXp: 130
    kamasMin: 18
    kamasMax: 35
    description: "Un chaudron animé par l'éther qui refuse catégoriquement que quiconque meure le ventre vide."
    stats:
      strength: 10
      intelligence: 40
      chance: 15
      agility: 10
      wisdom: 15
    resistances:
      flat: { neutral: 1, earth: 0, fire: 2, water: 0, air: 0 }
      percent: { neutral: 0, earth: 0, fire: 15, water: -10, air: 0 }
    spellIds:
      - fer_spell_soupe_a_lhuile
      - fer_spell_jet_de_vapeur
      - fer_spell_coup_de_couvercle
    ai:
      archetype: support_healer
      preferredDistance: "3-5"
      behaviorRules:
        - "Si un allié (ou soi-même) est sous 65 % PV et à portée, lancer fer_spell_soupe_a_lhuile en priorité."
        - "Si un ennemi est au corps-à-corps, lancer fer_spell_coup_de_couvercle pour le repousser puis s'éloigner."
        - "Sinon, attaquer avec fer_spell_jet_de_vapeur en visant un groupe si possible, puis reculer derrière un allié ou un mur #."
    drops:
      - { itemId: fer_couvercle_cabosse, baseDropRate: 0.58, ppThreshold: 100 }
      - { itemId: fer_toile_sac_poisseuse, baseDropRate: 0.30, ppThreshold: 100 }
      - { itemId: fer_huile_de_coude, baseDropRate: 0.14, ppThreshold: 110 }

  - id: fer_boulon_pousseur
    name: "Écrou-Bâton"
    level: 15
    isBoss: false
    hp: 105
    pa: 6
    pm: 3
    baseXp: 185
    kamasMin: 24
    kamasMax: 45
    description: "Membre zélé de la Confrérie des Vis-Sans-Fin. Il cogne d'abord et vérifie le pas de vis ensuite."
    stats:
      strength: 45
      intelligence: 10
      chance: 10
      agility: 18
      wisdom: 15
    resistances:
      flat: { neutral: 2, earth: 2, fire: 0, water: 0, air: 1 }
      percent: { neutral: 5, earth: 10, fire: 0, water: -5, air: 5 }
    spellIds:
      - fer_spell_coup_de_tete_filete
      - fer_spell_lancer_decrou
      - fer_spell_graissage
    ai:
      archetype: pusher_control
      preferredDistance: "1-2"
      behaviorRules:
        - "Chercher une case adjacente à un ennemi permettant de le pousser contre un mur # avec fer_spell_coup_de_tete_filete."
        - "Si aucun ennemi n'est joignable au contact ce tour, lancer fer_spell_graissage sur soi-même ou un allié corps-à-corps, puis lancer fer_spell_lancer_decrou."
        - "Rester à mi-distance si fer_spell_coup_de_tete_filete ne peut pas être lancé."
    drops:
      - { itemId: fer_boulon_sans_fin, baseDropRate: 0.65, ppThreshold: 100 }
      - { itemId: fer_ressort_tendu, baseDropRate: 0.30, ppThreshold: 100 }
      - { itemId: fer_carapace_tole, baseDropRate: 0.25, ppThreshold: 100 }

  - id: fer_boss_yvon_rouiller
    name: "Yvon Rouiller"
    level: 20
    isBoss: true
    hp: 140
    pa: 6
    pm: 4
    baseXp: 480
    kamasMin: 85
    kamasMax: 140
    description: "Grand Maître des Vis-Sans-Fin. Persuade ses ouailles depuis trente ans que l'océan fuit par en dessous."
    stats:
      strength: 60
      intelligence: 35
      chance: 20
      agility: 25
      wisdom: 25
    resistances:
      flat: { neutral: 3, earth: 3, fire: 2, water: 0, air: 1 }
      percent: { neutral: 10, earth: 15, fire: 10, water: -10, air: 5 }
    spellIds:
      - fer_spell_clef_a_choc
      - fer_spell_pluie_de_rivets
      - fer_spell_tole_blindee
      - fer_spell_appel_a_la_casse
    ai:
      archetype: boss_custom
      preferredDistance: "1-2"
      bossMechanic: "Carapace Oxydée : Yvon active régulièrement fer_spell_tole_blindee (+20 bouclier pour 2 tours). S'il subit des dégâts de poussée contre un mur # pendant que ce bouclier est actif, la tôle cède immédiatement (bouclier dissipé + perte de 2 PA pour son prochain tour). Sans poussée, ses -10 % de résistance Eau restent son point faible naturel."
      behaviorRules:
        - "Si fer_spell_tole_blindee est disponible et qu'Yvon est sous 90 % PV, le lancer en début de tour."
        - "Si moins de 2 alliés sont en vie et que fer_spell_appel_a_la_casse est disponible, invoquer un fer_rat_de_cale vers l'ennemi."
        - "Prioriser fer_spell_clef_a_choc au contact si un mur # se trouve derrière la cible ; sinon frapper à distance avec fer_spell_pluie_de_rivets."
        - "Éviter de terminer son tour directement dos à un mur # si un ennemi est aligné à moins de 3 cases."
    drops:
      - { itemId: fer_ecrou_sacre_yvon, baseDropRate: 0.80, ppThreshold: 100 }
      - { itemId: fer_huile_de_coude, baseDropRate: 0.45, ppThreshold: 100 }
      - { itemId: fer_casque_chantier_cabosse, baseDropRate: 0.05, ppThreshold: 120 }
      - { itemId: fer_fruit_coup_de_boulon, baseDropRate: 0.04, ppThreshold: 100 }

```

---

## 3. Sorts des monstres

| ID | Nom | PA | Portée | Zone | Effet principal |
| --- | --- | --- | --- | --- | --- |
| `fer_spell_crachat_mazout` | Crachat de Mazout | 3 | 1–4 | Cible | 5–8 Eau + retrait 1 PM |
| `fer_spell_coup_daile_gras` | Coup d'Aile Gras | 3 | 1–1 | Cible | 4–6 Air + poussée 1 case |
| `fer_spell_morsure_tetanos` | Morsure au Tétanos | 3 | 1–1 | Cible | 7–10 Neutre |
| `fer_spell_grignotage_cable` | Grignotage de Câble | 2 | 1–1 | Cible | 3–5 Terre + retrait 1 PA |
| `fer_spell_pince_de_douze` | Pince de Douze | 3 | 1–1 | Cible | 9–13 Terre |
| `fer_spell_serrage_de_boulon` | Serrage de Boulon | 2 | 0–0 | Cible | +12 Bouclier (2 tours) |
| `fer_spell_soupe_a_lhuile` | Soupe à l'Huile | 3 | 0–4 (sans LoS) | Cible | Soin 12–18 Feu |
| `fer_spell_jet_de_vapeur` | Jet de Vapeur | 3 | 1–3 | Croix 1 | 8–12 Feu |
| `fer_spell_coup_de_couvercle` | Coup de Couvercle | 3 | 1–1 | Cible | 6–9 Neutre + poussée 2 cases |
| `fer_spell_coup_de_tete_filete` | Coup de Tête Fileté | 3 | 1–1 | Cible | 10–14 Terre + poussée 2 cases |
| `fer_spell_lancer_decrou` | Lancer d'Écrou | 3 | 2–4 | Cible | 9–12 Neutre |
| `fer_spell_graissage` | Graissage Rapide | 2 | 0–3 | Cible | +1 PM (2 tours) |
| `fer_spell_clef_a_choc` | Clé à Choc | 3 | 1–1 | Cible | 14–19 Terre + poussée 3 cases |
| `fer_spell_pluie_de_rivets` | Pluie de Rivets | 4 | 2–5 (sans LoS) | Cercle 1 | 11–16 Feu |
| `fer_spell_tole_blindee` | Tôle Blindée | 2 | 0–0 | Cible | +20 Bouclier (2 tours, cassable sur `#`) |
| `fer_spell_appel_a_la_casse` | Appel à la Casse | 4 | 1–3 | Cible | Invoque un `fer_rat_de_cale` |

```yaml
monsterSpells:
  - id: fer_spell_crachat_mazout
    name: "Crachat de Mazout"
    apCost: 3
    minRange: 1
    maxRange: 4
    requiresLos: true
    cooldown: 0
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: damage
    element: water
    minValue: 5
    maxValue: 8
    effects:
      pmLoss: 1
      durationTurns: 1
    description: "Projette une boulette visqueuse qui colle aux semelles."

  - id: fer_spell_coup_daile_gras
    name: "Coup d'Aile Gras"
    apCost: 3
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 1
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: push_pull
    element: air
    minValue: 4
    maxValue: 6
    effects:
      pushCells: 1
    description: "Une gifle huileuse suffisante pour faire glisser l'adversaire d'une case."

  - id: fer_spell_morsure_tetanos
    name: "Morsure au Tétanos"
    apCost: 3
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 0
    maxPerTurn: 2
    maxPerTarget: 2
    zone: { type: single, size: 0 }
    kind: damage
    element: neutral
    minValue: 7
    maxValue: 10
    effects: {}
    description: "Croque mollets et bottes sans faire le tri. Rappel de vaccin conseillé."

  - id: fer_spell_grignotage_cable
    name: "Grignotage de Câble"
    apCost: 2
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 1
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: debuff
    element: earth
    minValue: 3
    maxValue: 5
    effects:
      apLoss: 1
      durationTurns: 1
    description: "Sectionne un lacet vital et fait perdre son rythme à la cible."

  - id: fer_spell_pince_de_douze
    name: "Pince de Douze"
    apCost: 3
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 0
    maxPerTurn: 2
    maxPerTarget: 2
    zone: { type: single, size: 0 }
    kind: damage
    element: earth
    minValue: 9
    maxValue: 13
    effects: {}
    description: "Serrage au couple réglementaire directement sur le tibia."

  - id: fer_spell_serrage_de_boulon
    name: "Serrage de Boulon"
    apCost: 2
    minRange: 0
    maxRange: 0
    requiresLos: false
    cooldown: 3
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: buff
    element: neutral
    minValue: 0
    maxValue: 0
    effects:
      shield: 12
      durationTurns: 2
    description: "Le crabe resserre sa propre carapace jusqu'à ce que ça couine."

  - id: fer_spell_soupe_a_lhuile
    name: "Soupe à l'Huile"
    apCost: 3
    minRange: 1
    maxRange: 4
    requiresLos: false
    cooldown: 1
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: heal
    element: fire
    minValue: 12
    maxValue: 18
    effects: {}
    description: "Un bouillon tiède à la graisse de moteur qui retape les ferrailleurs."

  - id: fer_spell_jet_de_vapeur
    name: "Jet de Vapeur"
    apCost: 3
    minRange: 1
    maxRange: 3
    requiresLos: true
    cooldown: 0
    maxPerTurn: 2
    maxPerTarget: 1
    zone: { type: cross, size: 1 }
    kind: damage
    element: fire
    minValue: 8
    maxValue: 12
    effects: {}
    description: "Lâche une bouffée brûlante qui sent le poireau oublié depuis un siècle."

  - id: fer_spell_coup_de_couvercle
    name: "Coup de Couvercle"
    apCost: 3
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 2
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: push_pull
    element: neutral
    minValue: 6
    maxValue: 9
    effects:
      pushCells: 2
    description: "Un grand claquement métallique qui renvoie les curieux à distance."

  - id: fer_spell_coup_de_tete_filete
    name: "Coup de Tête Fileté"
    apCost: 3
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 0
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: push_pull
    element: earth
    minValue: 10
    maxValue: 14
    effects:
      pushCells: 2
    description: "Charge casque en avant pour encastrer l'ennemi dans la cloison la plus proche."

  - id: fer_spell_lancer_decrou
    name: "Lancer d'Écrou"
    apCost: 3
    minRange: 2
    maxRange: 4
    requiresLos: true
    cooldown: 0
    maxPerTurn: 2
    maxPerTarget: 2
    zone: { type: single, size: 0 }
    kind: damage
    element: neutral
    minValue: 9
    maxValue: 12
    effects: {}
    description: "Pas très aérodynamique, mais franchement dissuasif entre les deux yeux."

  - id: fer_spell_graissage
    name: "Graissage Rapide"
    apCost: 2
    minRange: 0
    maxRange: 3
    requiresLos: true
    cooldown: 2
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: buff
    element: air
    minValue: 0
    maxValue: 0
    effects:
      pmBonus: 1
      durationTurns: 2
    description: "Une lichette de saindoux sur les genoux et ça repart."

  - id: fer_spell_clef_a_choc
    name: "Clé à Choc"
    apCost: 3
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 1
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: push_pull
    element: earth
    minValue: 14
    maxValue: 19
    effects:
      pushCells: 3
    description: "Yvon fait tourner sa clé géante et t'expédie dans le décor."

  - id: fer_spell_pluie_de_rivets
    name: "Pluie de Rivets"
    apCost: 4
    minRange: 2
    maxRange: 5
    requiresLos: false
    cooldown: 1
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: circle, size: 1 }
    kind: damage
    element: fire
    minValue: 11
    maxValue: 16
    effects: {}
    description: "Balance une poignée de rivets chauffés au brasero par-dessus les tôles."

  - id: fer_spell_tole_blindee
    name: "Tôle Blindée"
    apCost: 2
    minRange: 0
    maxRange: 0
    requiresLos: false
    cooldown: 3
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: buff
    element: neutral
    minValue: 0
    maxValue: 0
    effects:
      shield: 20
      durationTurns: 2
      breakOnWallPush: true
      wallBreakApLoss: 2
    description: "Yvon s'enveloppe de vieilles tôles. Un bon choc contre un mur fait tout sauter."

  - id: fer_spell_appel_a_la_casse
    name: "Appel à la Casse"
    apCost: 4
    minRange: 1
    maxRange: 3
    requiresLos: true
    cooldown: 4
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: summon
    element: neutral
    minValue: 0
    maxValue: 0
    effects:
      summonMonsterId: fer_rat_de_cale
    description: "Yvon tape deux clés l'une contre l'autre et un rat surgit d'une épave."

```

---

## 4. Ressources de drop, Consommables, Clé & Amélioration Navire

```yaml
resources:
  - id: plume_mazoutee
    name: "Plume Mazoutée"
    rarity: common
    sellValue: 3
    description: "Parfaite pour écrire des lettres d'insultes indélébiles ou rembourrer un gilet qui sent la marée noire."

  - id: fer_goutte_mazout
    name: "Goutte de Mazout"
    rarity: common
    sellValue: 4
    description: "Épaisse comme de la mélasse, goûteuse comme une semelle brûlée."

  - id: fer_dent_rouillee
    name: "Dent Rouillée"
    rarity: common
    sellValue: 5
    description: "Un peu cariée, un peu oxydée, mais toujours assez pointue pour percer une boîte de conserve."

  - id: fer_queue_caoutchouc
    name: "Queue en Caoutchouc"
    rarity: uncommon
    sellValue: 12
    description: "Reste étrangement élastique même après avoir appartenu à un rongeur."

  - id: fer_pince_de_douze
    name: "Pince de Douze"
    rarity: common
    sellValue: 8
    description: "C'est toujours celle qui manque dans la caisse à outils. Sauf sur cette île."

  - id: fer_carapace_tole
    name: "Carapace en Tôle Ondulée"
    rarity: uncommon
    sellValue: 16
    description: "Sonne creux quand on toque dessus, comme un conseil de guerre mal préparé."

  - id: fer_couvercle_cabosse
    name: "Couvercle Cabossé"
    rarity: common
    sellValue: 10
    description: "Fait un bouclier médiocre, un chapeau ridicule, et un excellent gong pour réveiller les voisins."

  - id: fer_huile_de_coude
    name: "Fiole d'Huile de Coude"
    rarity: rare
    sellValue: 35
    description: "On en a tous entendu parler, personne n'en avait jamais vu. Ça sent un peu la sueur."

  - id: fer_boulon_sans_fin
    name: "Boulon Sans Fin"
    rarity: common
    sellValue: 12
    description: "Tu peux le visser pendant trois heures, il continue de tourner dans le vide avec panache."

  - id: fer_ressort_tendu
    name: "Ressort Trop Tendu"
    rarity: uncommon
    sellValue: 20
    description: "Ne jamais le regarder dans les yeux sans lunettes de protection."

  - id: fer_toile_sac_poisseuse
    name: "Toile de Sac Poisseuse"
    rarity: uncommon
    sellValue: 14
    description: "Ancien sac à patates ayant vu passer trois tempêtes et un tonneau de goudron."

  - id: fer_ecrou_sacre_yvon
    name: "Écrou Sacré d'Yvon"
    rarity: rare
    sellValue: 80
    description: "Selon la Confrérie, il retenait l'océan. En vrai, il tenait juste la porte de la remise."

consumables:
  - id: fer_sandwich_sardine_rouillee
    name: "Sandwich à la Sardine Rouillée"
    healHp: 45
    sellValue: 15
    description: "Croquant sous la dent — et pas à cause des arêtes. Rend 45 PV hors combat."

  - id: fer_grog_au_degrippant
    name: "Grog au Dégrippant"
    healHp: 90
    sellValue: 32
    description: "Décape les bronches et décoince les cervicales en une gorgée. Rend 90 PV hors combat."

dungeonKeys:
  - id: cle_donjon_ile_de_la_ferraille
    name: "Clé de la Casse aux Vis-Sans-Fin"
    dungeonId: fer_donjon_casse_vis_sans_fin
    sellValue: 40
    description: "Une énorme clé à molette limée à la hâte qui ouvre le portail d'Yvon Rouiller."

shipUpgrades:
  - id: fer_voiles_fortune_de_pot
    name: "Voiles de Fortune-de-Pot"
    unlocksIslandId: terres_du_sel_a_vie
    sellValue: 0
    description: "Un patchwork de vieux draps, de sacs à patates et de ressorts qui permet enfin de remonter les vents côtiers vers les Terres du Sel-à-Vie."

```

---

## 5. Armes (4 types, Niv. 9–17)

| ID | Nom | Type | Niv. | PA | PO | Élément & Jet | Stats clés |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `fer_dague_ouvre_boite` | Dague Ouvre-Boîte | `dagger` | 9 | 3 | 1–1 | Air (7–11) | Agilité, Crit |
| `fer_baguette_soudeur` | Baguette du Soudeur | `wand` | 12 | 4 | 2–4 | Feu (14–21) | Intelligence, Sagesse |
| `fer_marteau_cle_de_douze` | Marteau Clé-de-Douze | `hammer` | 15 | 4 | 1–1 | Terre (11–16) + Neutre (4–6) | Force, Vitalité |
| `fer_pelle_a_gravats` | Pelle à Gravats | `shovel` | 17 | 4 | 1–1 | Eau (12–18, vol de vie) | Chance, Prospection |

```yaml
weapons:
  - id: fer_dague_ouvre_boite
    name: "Dague Ouvre-Boîte"
    level: 9
    weaponType: dagger
    apCost: 3
    minRange: 1
    maxRange: 1
    critRate: 30
    critBonus: 5
    damageLines:
      - { element: air, min: 7, max: 11 }
    stats:
      agility: { min: 8, max: 16 }
      crit: { min: 1, max: 2 }
      initiative: { min: 20, max: 50 }
    conditions: "agility >= 20"
    description: "Aussi efficace pour ouvrir une conserve de maquereaux que pour découper un pantalon en fer-blanc."

  - id: fer_baguette_soudeur
    name: "Baguette du Soudeur"
    level: 12
    weaponType: wand
    apCost: 4
    minRange: 2
    maxRange: 4
    critRate: 40
    critBonus: 6
    damageLines:
      - { element: fire, min: 9, max: 14 }
    stats:
      intelligence: { min: 10, max: 18 }
      wisdom: { min: 5, max: 10 }
      flatDamage: { min: 1, max: 2 }
    conditions: "intelligence >= 25"
    description: "Crache des étincelles dès qu'on la secoue. Ne pas pointer vers sa propre barbe."

  - id: fer_marteau_cle_de_douze
    name: "Marteau Clé-de-Douze"
    level: 15
    weaponType: hammer
    apCost: 4
    minRange: 1
    maxRange: 1
    critRate: 45
    critBonus: 7
    damageLines:
      - { element: earth, min: 11, max: 16 }
      - { element: neutral, min: 4, max: 6 }
    stats:
      strength: { min: 12, max: 22 }
      vitality: { min: 10, max: 20 }
    conditions: "strength >= 30"
    description: "Quand tout le monde n'a qu'un marteau, chaque problème ressemble à un boulon récalcitrant."

  - id: fer_pelle_a_gravats
    name: "Pelle à Gravats"
    level: 17
    weaponType: shovel
    apCost: 4
    minRange: 1
    maxRange: 1
    critRate: 40
    critBonus: 6
    damageLines:
      - { element: water, min: 12, max: 18, lifesteal: true }
    stats:
      chance: { min: 12, max: 22 }
      prospection: { min: 6, max: 12 }
      vitality: { min: 8, max: 15 }
    conditions: "chance >= 30"
    description: "Idéale pour ramasser les gravats, les pièces tombées dans le mazout et la dignité de l'adversaire."

```

---

## 6. Équipements & Panoplies

### Récapitulatif des 2 Panoplies + 3 Hors-Panoplie

| Panoplie / Groupe | Pièces | Slots | Bonus de panoplie complet (5/5) |
| --- | --- | --- | --- |
| **Goudron-et-Plumes** (Niv. 7–10) | 5 | `hat`, `cloak`, `belt`, `boots`, `ring` | +40 Agi, +35 Vit, +4 Crit, **+1 PM** |
| **Brico-Lourd** (Niv. 16–18) | 5 | `hat`, `cloak`, `amulet`, `belt`, `boots` | +45 For, +55 Vit, +5 Dommages fixes, **+1 PA** |
| **Hors-panoplie** (Niv. 11–15) | 3 | `amulet` (Int), `ring` (Cha/PP), `hat` (Sag) | — |

```yaml
equipment:
  # --- Panoplie 1 : Goudron-et-Plumes (Agilité / Critique, Niv. 7-10) ---
  - id: fer_anneau_mazoute
    name: "Anneau Mazouté"
    slot: ring
    level: 7
    setId: fer_set_goudron_plumes
    stats:
      agility: { min: 6, max: 12 }
      initiative: { min: 15, max: 35 }
    description: "Glisse tout seul sur le doigt. Impossible à retirer sans savon noir."

  - id: fer_ceinture_goudron
    name: "Ceinture en Goudron Durci"
    slot: belt
    level: 8
    setId: fer_set_goudron_plumes
    stats:
      agility: { min: 8, max: 15 }
      vitality: { min: 6, max: 12 }
      crit: { min: 1, max: 2 }
    description: "Un peu raide au début, mais elle épouse parfaitement la silhouette au soleil."

  - id: fer_cape_plumes_mazoutees
    name: "Cape de Plumes Mazoutées"
    slot: cloak
    level: 9
    setId: fer_set_goudron_plumes
    stats:
      agility: { min: 10, max: 18 }
      vitality: { min: 8, max: 15 }
      flatDamage: { min: 1, max: 2 }
    description: "Imperméable à la pluie, au vent et aux compliments."

  - id: fer_coiffe_goudron
    name: "Coiffe Goudron-et-Plumes"
    slot: hat
    level: 10
    setId: fer_set_goudron_plumes
    stats:
      agility: { min: 12, max: 20 }
      vitality: { min: 10, max: 18 }
      crit: { min: 1, max: 2 }
    description: "La punition traditionnelle des tricheurs, détournée en chapeau tendance."

  - id: fer_bottes_goudron
    name: "Bottes Goudronnées"
    slot: boots
    level: 10
    setId: fer_set_goudron_plumes
    stats:
      agility: { min: 10, max: 18 }
      vitality: { min: 8, max: 16 }
      initiative: { min: 25, max: 50 }
    description: "Elles font un petit bruit de ventouse à chaque pas, ce qui déstabilise l'ennemi."

  # --- Panoplie 2 : Brico-Lourd (Force / Vitalité, Niv. 16-18) ---
  - id: fer_amulette_ecrou_geante
    name: "Amulette Écrou-de-Trente"
    slot: amulet
    level: 16
    setId: fer_set_brico_lourd
    stats:
      strength: { min: 10, max: 18 }
      vitality: { min: 12, max: 22 }
      flatDamage: { min: 1, max: 2 }
    description: "Pèse trois kilos. Renforce le cou autant que la frappe."

  - id: fer_cape_bache_trouee
    name: "Cape en Bâche Trouée"
    slot: cloak
    level: 17
    setId: fer_set_brico_lourd
    stats:
      strength: { min: 12, max: 20 }
      vitality: { min: 12, max: 22 }
      percentDamage: { min: 5, max: 10 }
    description: "Les trous ne sont pas des défauts : ce sont des prises d'air aérodynamiques."

  - id: fer_ceinture_outils_rouilles
    name: "Ceinture d'Outils Rouillés"
    slot: belt
    level: 17
    setId: fer_set_brico_lourd
    stats:
      strength: { min: 12, max: 22 }
      vitality: { min: 10, max: 20 }
      flatDamage: { min: 1, max: 3 }
    description: "Contient quatre clés de 10, zéro clé de 12 et un tournevis tordu."

  - id: fer_casque_chantier_cabosse
    name: "Casque de Chantier Cabossé"
    slot: hat
    level: 18
    setId: fer_set_brico_lourd
    stats:
      strength: { min: 15, max: 24 }
      vitality: { min: 15, max: 25 }
    description: "A survécu à une enclume et à deux réunions de la Confrérie."

  - id: fer_bottes_securite_fer
    name: "Bottes à Coques de Ferraille"
    slot: boots
    level: 18
    setId: fer_set_brico_lourd
    stats:
      strength: { min: 14, max: 22 }
      vitality: { min: 14, max: 24 }
      flatDamage: { min: 1, max: 2 }
    description: "Si tu tombes à l'eau avec ça, au moins tu découvres vite le fond."

  # --- Hors-Panoplie (3 pièces : Int, Cha/PP, Sagesse) ---
  - id: fer_amulette_bouillon_fer
    name: "Amulette Louche-Chaude"
    slot: amulet
    level: 11
    setId: null
    stats:
      intelligence: { min: 12, max: 22 }
      vitality: { min: 8, max: 16 }
      flatDamage: { min: 1, max: 2 }
    description: "Reste tiède toute la journée. Personne ne sait vraiment pourquoi."

  - id: fer_anneau_rondelle_chance
    name: "Anneau Rondelle-du-Bonheur"
    slot: ring
    level: 13
    setId: null
    stats:
      chance: { min: 10, max: 20 }
      prospection: { min: 8, max: 15 }
    description: "Une simple rondelle en laiton poli, mais certains jurent qu'elle attire le butin."

  - id: fer_coiffe_passoire_sage
    name: "Passoire de Sagesse"
    slot: hat
    level: 15
    setId: null
    stats:
      wisdom: { min: 12, max: 22 }
      vitality: { min: 10, max: 18 }
    description: "Filtre les mauvaises idées pour ne garder que l'expérience pure."

sets:
  - id: fer_set_goudron_plumes
    name: "Panoplie Goudron-et-Plumes"
    itemIds:
      - fer_anneau_mazoute
      - fer_ceinture_goudron
      - fer_cape_plumes_mazoutees
      - fer_coiffe_goudron
      - fer_bottes_goudron
    bonusesByCount:
      2: { agility: 10, vitality: 10 }
      3: { agility: 20, vitality: 15, crit: 2 }
      4: { agility: 30, vitality: 25, crit: 3, initiative: 50 }
      5: { agility: 40, vitality: 35, crit: 4, pm: 1 }

  - id: fer_set_brico_lourd
    name: "Panoplie Brico-Lourd"
    itemIds:
      - fer_amulette_ecrou_geante
      - fer_cape_bache_trouee
      - fer_ceinture_outils_rouilles
      - fer_casque_chantier_cabosse
      - fer_bottes_securite_fer
    bonusesByCount:
      2: { strength: 10, vitality: 15 }
      3: { strength: 20, vitality: 25, flatDamage: 2 }
      4: { strength: 30, vitality: 40, flatDamage: 4 }
      5: { strength: 45, vitality: 55, flatDamage: 5, pa: 1 }

```

---

## 7. Recettes de Craft

```yaml
recipes:
  # --- Clé de donjon ---
  - resultItemId: cle_donjon_ile_de_la_ferraille
    ingredients:
      - { itemId: fer_pince_de_douze, quantity: 3 }
      - { itemId: fer_boulon_sans_fin, quantity: 3 }
      - { itemId: fer_goutte_mazout, quantity: 2 }

  # --- Consommables ---
  - resultItemId: fer_sandwich_sardine_rouillee
    ingredients:
      - { itemId: fer_dent_rouillee, quantity: 2 }
      - { itemId: fer_goutte_mazout, quantity: 1 }

  - resultItemId: fer_grog_au_degrippant
    ingredients:
      - { itemId: fer_goutte_mazout, quantity: 2 }
      - { itemId: fer_couvercle_cabosse, quantity: 1 }
      - { itemId: fer_huile_de_coude, quantity: 1 }

  # --- Amélioration du Navire-Base (accès Île 2) ---
  - resultItemId: fer_voiles_fortune_de_pot
    ingredients:
      - { itemId: fer_ecrou_sacre_yvon, quantity: 1 }
      - { itemId: fer_toile_sac_poisseuse, quantity: 6 }
      - { itemId: fer_ressort_tendu, quantity: 4 }
      - { itemId: fer_huile_de_coude, quantity: 2 }

  # --- Craft alternatif du Fruit d'Écho (garantie solo anti-malchance) ---
  - resultItemId: fer_fruit_coup_de_boulon
    ingredients:
      - { itemId: fer_ecrou_sacre_yvon, quantity: 5 }
      - { itemId: fer_huile_de_coude, quantity: 4 }
      - { itemId: fer_ressort_tendu, quantity: 6 }
      - { itemId: fer_boulon_sans_fin, quantity: 10 }

  # --- Panoplie Goudron-et-Plumes ---
  - resultItemId: fer_anneau_mazoute
    ingredients:
      - { itemId: plume_mazoutee, quantity: 4 }
      - { itemId: fer_goutte_mazout, quantity: 3 }

  - resultItemId: fer_ceinture_goudron
    ingredients:
      - { itemId: plume_mazoutee, quantity: 5 }
      - { itemId: fer_queue_caoutchouc, quantity: 2 }
      - { itemId: fer_goutte_mazout, quantity: 4 }

  - resultItemId: fer_cape_plumes_mazoutees
    ingredients:
      - { itemId: plume_mazoutee, quantity: 8 }
      - { itemId: fer_toile_sac_poisseuse, quantity: 3 }
      - { itemId: fer_goutte_mazout, quantity: 4 }

  - resultItemId: fer_coiffe_goudron
    ingredients:
      - { itemId: plume_mazoutee, quantity: 8 }
      - { itemId: fer_couvercle_cabosse, quantity: 2 }
      - { itemId: fer_queue_caoutchouc, quantity: 2 }

  - resultItemId: fer_bottes_goudron
    ingredients:
      - { itemId: plume_mazoutee, quantity: 6 }
      - { itemId: fer_dent_rouillee, quantity: 4 }
      - { itemId: fer_queue_caoutchouc, quantity: 2 }

  # --- Panoplie Brico-Lourd ---
  - resultItemId: fer_amulette_ecrou_geante
    ingredients:
      - { itemId: fer_boulon_sans_fin, quantity: 6 }
      - { itemId: fer_pince_de_douze, quantity: 4 }
      - { itemId: fer_ressort_tendu, quantity: 2 }

  - resultItemId: fer_cape_bache_trouee
    ingredients:
      - { itemId: fer_toile_sac_poisseuse, quantity: 5 }
      - { itemId: fer_carapace_tole, quantity: 3 }
      - { itemId: fer_ressort_tendu, quantity: 3 }

  - resultItemId: fer_ceinture_outils_rouilles
    ingredients:
      - { itemId: fer_pince_de_douze, quantity: 5 }
      - { itemId: fer_boulon_sans_fin, quantity: 5 }
      - { itemId: fer_huile_de_coude, quantity: 1 }

  - resultItemId: fer_casque_chantier_cabosse
    ingredients:
      - { itemId: fer_carapace_tole, quantity: 4 }
      - { itemId: fer_couvercle_cabosse, quantity: 4 }
      - { itemId: fer_ecrou_sacre_yvon, quantity: 1 }

  - resultItemId: fer_bottes_securite_fer
    ingredients:
      - { itemId: fer_carapace_tole, quantity: 4 }
      - { itemId: fer_boulon_sans_fin, quantity: 6 }
      - { itemId: fer_ecrou_sacre_yvon, quantity: 1 }

  # --- Hors-Panoplie ---
  - resultItemId: fer_amulette_bouillon_fer
    ingredients:
      - { itemId: fer_couvercle_cabosse, quantity: 4 }
      - { itemId: fer_huile_de_coude, quantity: 1 }
      - { itemId: fer_goutte_mazout, quantity: 3 }

  - resultItemId: fer_anneau_rondelle_chance
    ingredients:
      - { itemId: fer_pince_de_douze, quantity: 3 }
      - { itemId: fer_boulon_sans_fin, quantity: 3 }
      - { itemId: fer_dent_rouillee, quantity: 4 }

  - resultItemId: fer_coiffe_passoire_sage
    ingredients:
      - { itemId: fer_couvercle_cabosse, quantity: 5 }
      - { itemId: fer_ressort_tendu, quantity: 2 }
      - { itemId: fer_toile_sac_poisseuse, quantity: 2 }

  # --- Armes ---
  - resultItemId: fer_dague_ouvre_boite
    ingredients:
      - { itemId: fer_dent_rouillee, quantity: 5 }
      - { itemId: fer_pince_de_douze, quantity: 3 }
      - { itemId: fer_goutte_mazout, quantity: 3 }

  - resultItemId: fer_baguette_soudeur
    ingredients:
      - { itemId: fer_couvercle_cabosse, quantity: 4 }
      - { itemId: fer_ressort_tendu, quantity: 3 }
      - { itemId: fer_huile_de_coude, quantity: 1 }

  - resultItemId: fer_marteau_cle_de_douze
    ingredients:
      - { itemId: fer_pince_de_douze, quantity: 6 }
      - { itemId: fer_boulon_sans_fin, quantity: 5 }
      - { itemId: fer_carapace_tole, quantity: 2 }

  - resultItemId: fer_pelle_a_gravats
    ingredients:
      - { itemId: fer_carapace_tole, quantity: 4 }
      - { itemId: fer_boulon_sans_fin, quantity: 4 }
      - { itemId: fer_huile_de_coude, quantity: 2 }

```

---

## 8. Donjon & Fruit d'Écho

### Architecture du Donjon : La Casse aux Vis-Sans-Fin

| Salle | Composition des monstres | Focus tactique |
| --- | --- | --- |
| **Salle 1** | 2× `piou_mazoute`, 1× `fer_rat_de_cale` | Apprendre à gérer kiting + rusher |
| **Salle 2** | 1× `fer_rat_de_cale`, 2× `fer_crabe_cle_molette`, 1× `fer_marmite_fuyarde` | Focus du soigneur malgré le tacle des crabes |
| **Salle 3** | 1× `fer_crabe_cle_molette`, 1× `fer_marmite_fuyarde`, 2× `fer_boulon_pousseur` | Placement loin des murs `#` pour éviter les dégâts de poussée |
| **Salle 4 (Boss)** | 1× `fer_boss_yvon_rouiller`, 1× `fer_crabe_cle_molette`, 1× `fer_marmite_fuyarde`, 1× `fer_boulon_pousseur` | Casser `Tôle Blindée` contre un pilier `#` ou exploiter la faiblesse Eau |

```yaml
dungeon:
  id: fer_donjon_casse_vis_sans_fin
  name: "La Casse aux Vis-Sans-Fin"
  recommendedLevel: 16
  keyItemId: cle_donjon_ile_de_la_ferraille
  rooms:
    - roomNumber: 1
      name: "La Cour aux Volatiles Gras"
      monsters:
        - { monsterId: piou_mazoute, count: 2 }
        - { monsterId: fer_rat_de_cale, count: 1 }
    - roomNumber: 2
      name: "Le Hangar à Mazout"
      monsters:
        - { monsterId: fer_rat_de_cale, count: 1 }
        - { monsterId: fer_crabe_cle_molette, count: 2 }
        - { monsterId: fer_marmite_fuyarde, count: 1 }
    - roomNumber: 3
      name: "L'Allée des Boulons Perdus"
      monsters:
        - { monsterId: fer_crabe_cle_molette, count: 1 }
        - { monsterId: fer_marmite_fuyarde, count: 1 }
        - { monsterId: fer_boulon_pousseur, count: 2 }
    - roomNumber: 4
      name: "L'Atelier d'Yvon Rouiller"
      isBossRoom: true
      monsters:
        - { monsterId: fer_boss_yvon_rouiller, count: 1 }
        - { monsterId: fer_crabe_cle_molette, count: 1 }
        - { monsterId: fer_marmite_fuyarde, count: 1 }
        - { monsterId: fer_boulon_pousseur, count: 1 }
  exampleMapsAscii12x12:
    - roomNumber: 2
      name: "Le Hangar à Mazout (flancs ouverts, flaques de mazout ~ au centre)"
      grid: |
        ############
        #..P....M..#
        #.P..##..M.#
        #...~##~...#
        #..~~..~~..#
        #...#..#...#
        #...#..#...#
        #..~~..~~..#
        #...~##~...#
        #.P..##..M.#
        #..P....M..#
        ############
    - roomNumber: 4
      name: "L'Atelier d'Yvon Rouiller (piliers # pour collisions + rigoles de mazout ~)"
      grid: |
        ############
        #..#....#..#
        #P...~~...M#
        #.P..~~..M.#
        #..#....#..#
        #....##....#
        #....##....#
        #..#....#..#
        #.P..~~..M.#
        #P...~~...M#
        #..#....#..#
        ############

echoFruit:
  id: fer_fruit_coup_de_boulon
  name: "Fruit du Coup-de-Boulon"
  obtainMethod: "Drop rare sur Yvon Rouiller (baseDropRate: 0.04, ppThreshold: 100) ou via craft long avec 5x fer_ecrou_sacre_yvon."
  passiveEffect:
    summary: "Augmente de +1 case la distance de poussée de tous les sorts du porteur qui appliquent une poussée."
    pipelineRule: "In combat pipeline hook `onBeforeApplyPush(caster, spell, pushCells)`: if caster has equipped `fer_fruit_coup_de_boulon` and `pushCells` is at least 1, set `pushCells = pushCells + 1`."
  signatureSpell:
    id: fer_spell_petage_de_plomb
    name: "Pétage de Plomb"
    apCost: 3
    minRange: 1
    maxRange: 1
    requiresLos: true
    cooldown: 2
    maxPerTurn: 1
    maxPerTarget: 1
    zone: { type: single, size: 0 }
    kind: push_pull
    element: earth
    minValue: 12
    maxValue: 16
    effects:
      pushCells: 2
    description: "Un coup de boule inspiré qui pousse la cible de 2 cases (3 cases avec le passif du Fruit) et rentabilise chaque mur # du terrain."
  lore: "Une poire métallique qui vibre quand on s'énerve. Le dernier qui l'a croquée a envoyé son beau-frère dans l'appentis d'en face rien qu'en éternuant."

```

---

## 9. PNJ & Quêtes de l'île

```yaml
npcs:
  - id: fer_npc_gertrude_degrippant
    name: "Gertrude du Dégrippant"
    role: "Cantinière-forgeronne"
    location: "Hangar à Soupe (près du ponton)"
    personality: "Pragmatique, mauvaise foi culinaire absolue, confond allègrement la forge et la cuisine."
    idleDialogues:
      - "Si la soupe est grise, c'est qu'elle est riche en fer. Mange et discute pas."
      - "J'ai essayé de cuir un Piou Mazouté hier : ça a fait un feu d'artifice et deux trous dans le toit."
      - "T'as pas une clé de 12 ? Non ? Personne en a jamais, c'est un complot."

  - id: fer_npc_jean_marteau
    name: "Jean-Marteau de la Bricole"
    role: "Charpentier de marine autodidacte"
    location: "Ponton rafistolé"
    personality: "Enthousiaste, totalement incompétent sur le plan théorique mais miraculeusement chanceux."
    idleDialogues:
      - "Techniquement, ton bateau flotte par malentendu. Faut pas brusquer le malentendu."
      - "Un mât, c'est jamais qu'un gros bâton qui croit en lui."
      - "Yvon dit que l'océan se vide par un trou. Moi je dis que c'est juste la marée, mais va lui expliquer."

quests:
  - id: fer_quest_plumes_au_beurre_noir
    title: "Des Plumes dans l'Engrenage"
    giverNpcId: fer_npc_gertrude_degrippant
    recommendedLevel: 4
    prerequisiteQuestId: null
    summary: "Gertrude veut calmer les Pious Mazoutés qui sabotent son garde-manger et t'apprendre la gastronomie locale avant de t'ouvrir la porte de la Casse."
    steps:
      - type: kill_monsters
        targetId: piou_mazoute
        quantity: 4
        consumeItems: false
        objectiveText: "Éliminer 4 Pious Mazoutés autour des épaves"
      - type: collect_items
        targetId: plume_mazoutee
        quantity: 5
        consumeItems: true
        objectiveText: "Rapporter 5 Plumes Mazoutées à Gertrude"
      - type: craft_item
        targetId: fer_sandwich_sardine_rouillee
        quantity: 1
        consumeItems: false
        objectiveText: "Fabriquer 1 Sandwich à la Sardine Rouillée"
      - type: talk_to_npc
        targetId: fer_npc_gertrude_degrippant
        quantity: 1
        consumeItems: false
        objectiveText: "Montrer ton œuvre à Gertrude du Dégrippant"
    dialogues:
      intro:
        - { speaker: "Gertrude du Dégrippant", text: "Toi là, le naufragé. Les Pious Mazoutés me salopent mes casseroles depuis ce matin." }
        - { speaker: "Gertrude du Dégrippant", text: "Va m'en déplumer quatre, ramène-moi cinq plumes et bricole-toi un vrai casse-croûte." }
        - { speaker: "Gertrude du Dégrippant", text: "Si tu survis au sandwich, je te file de quoi ouvrir le portail d'Yvon." }
      inProgress:
        - { speaker: "Gertrude du Dégrippant", text: "Alors ? T'as peur de trois pigeons gras ou c'est la sardine qui t'intimide ?" }
      completion:
        - { speaker: "Gertrude du Dégrippant", text: "Ah ouais, belle croûte d'oxydation sur ce sandwich. T'as un don." }
        - { speaker: "Gertrude du Dégrippant", text: "Tiens, prends la clé de la Casse et deux grogs. Va voir Jean-Marteau au ponton, il a un compte à régler avec Yvon." }
    rewards:
      xp: 220
      kamas: 90
      items:
        - { itemId: cle_donjon_ile_de_la_ferraille, quantity: 1 }
        - { itemId: fer_grog_au_degrippant, quantity: 2 }

  - id: fer_quest_boulon_du_destin
    title: "Vis-à-Vis avec Yvon"
    giverNpcId: fer_npc_jean_marteau
    recommendedLevel: 15
    prerequisiteQuestId: fer_quest_plumes_au_beurre_noir
    summary: "Jean-Marteau a besoin de l'Écrou Sacré d'Yvon Rouiller pour assembler tes Voiles de Fortune-de-Pot et quitter enfin l'Île de la Ferraille."
    steps:
      - type: clear_dungeon
        targetId: fer_donjon_casse_vis_sans_fin
        quantity: 1
        consumeItems: false
        objectiveText: "Vaincre Yvon Rouiller dans la Casse aux Vis-Sans-Fin"
      - type: craft_item
        targetId: fer_voiles_fortune_de_pot
        quantity: 1
        consumeItems: false
        objectiveText: "Fabriquer les Voiles de Fortune-de-Pot"
      - type: talk_to_npc
        targetId: fer_npc_jean_marteau
        quantity: 1
        consumeItems: false
        objectiveText: "Installer les voiles avec Jean-Marteau de la Bricole"
    dialogues:
      intro:
        - { speaker: "Jean-Marteau de la Bricole", text: "Bonne nouvelle : j'ai bouché la coque ! Mauvaise nouvelle : t'as zéro voile." }
        - { speaker: "Jean-Marteau de la Bricole", text: "Yvon Rouiller monopolise tous les gros écrous et la toile de l'île dans sa casse." }
        - { speaker: "Jean-Marteau de la Bricole", text: "Va lui secouer la tôle — contre un mur, ça le calme vite — et fabrique tes Voiles de Fortune-de-Pot !" }
      inProgress:
        - { speaker: "Jean-Marteau de la Bricole", text: "Tant qu'Yvon garde ses écrous et qu'on n'a pas ces voiles, ton navire reste un banc public." }
      completion:
        - { speaker: "Jean-Marteau de la Bricole", text: "Magnifique ! C'est moche, ça penche à tribord, mais ça prend le vent comme un charme." }
        - { speaker: "Jean-Marteau de la Bricole", text: "Cap sur les Terres du Sel-à-Vie ! Et garde cet anneau, il paraît que ça porte bonheur aux marins qui savent pas nager." }
    rewards:
      xp: 650
      kamas: 250
      items:
        - { itemId: fer_ecrou_sacre_yvon, quantity: 1 }
        - { itemId: fer_anneau_rondelle_chance, quantity: 1 }

```

---

## Check d'intégrité des IDs

* **Existant conservé :** `ile_de_la_ferraille`, `piou_mazoute`, `plume_mazoutee` intégrés sans rupture.
* **Sorts des monstres (16/16) :** Tous les `spellIds` référencés sur les 6 monstres existent dans `monsterSpells` ; l'invocation `fer_rat_de_cale` dans `fer_spell_appel_a_la_casse` existe dans `monsters`.
* **Drops (15/15) :** Tous les `itemId` présents dans `drops` existent dans `resources`, `equipment` (`fer_anneau_mazoute`, `fer_casque_chantier_cabosse`) ou `echoFruit` (`fer_fruit_coup_de_boulon`). Tous les `baseDropRate` sont entre `0.02` et `0.80` et tous les `ppThreshold` sont entre `100` et `150` (inférieurs ou égaux à 300).
* **Panoplies (2/2) :** Les 5 `itemIds` de `fer_set_goudron_plumes` et les 5 `itemIds` de `fer_set_brico_lourd` correspondent exactement aux pièces déclarées dans `equipment` avec leur `setId`.
* **Recettes (22/22) :** Chaque `resultItemId` et chaque ingrédient existe dans `resources`, `consumables`, `dungeonKeys`, `shipUpgrades`, `weapons`, `equipment` ou `echoFruit`.
* **Donjon (4 salles) :** `keyItemId` (`cle_donjon_ile_de_la_ferraille`) et les 6 `monsterId` des salles existent ; les 2 grilles ASCII font exactement 12×12 caractères.
* **PNJ & Quêtes (2 PNJ, 2 quêtes) :** Tous les `giverNpcId`, `prerequisiteQuestId`, `targetId` (`piou_mazoute`, `plume_mazoutee`, `fer_sandwich_sardine_rouillee`, `fer_npc_gertrude_degrippant`, `fer_donjon_casse_vis_sans_fin`, `fer_voiles_fortune_de_pot`, `fer_npc_jean_marteau`) et `rewards.items` sont définis dans les blocs YAML ci-dessus.
