-- Quêtes de débutant de StarLoco (Incarnam, Astrub), communes à tous les jeux. Source : les scripts Lua de StarLoco
-- (reference/starloco-game/scripts/data/quests/ et data/npcs/), seuls à fonctionner dans StarLoco : ses actions SQL de
-- quête (40, 41, 42) y sont commentées. Moteur : game/quest/QuestService (docs/flavors.md, section « Quêtes suivies »).
--
-- Une ligne QUEST_TEMPLATE par étape (STEP_ORDER), récompense de l'étape (REWARD_*) donnée quand tous ses objectifs sont
-- atteints. Objectifs : « id » (parler, apporter : action QUEST_OBJECTIVE), « id,kill,monstre,n » (n monstres dans un combat
-- gagné), « id,map,carte » (aller sur la carte), suffixe « @classe » (objectif d'une seule classe).
-- Dialogues : le PNJ pose la première question d'ouverture (NPC.QUESTIONS) dont la condition passe (DIALOG_CONDITIONS) ;
-- réponse d'id négatif = actions faites dès que la question est posée (ex. objectif « parler à »), jamais affichée.
-- Écarts au Lua (StarLoco) : 189 validée en parlant (pas de liste d'amis), 848 répond 3684 (3683 est la réplique de 858),
-- 188/43/200 commencent dès qu'on parle au PNJ, flèche de boussole absente. Quête 45 absente : PNJ 506 (Wilde Pyrite) inconnu.

-- Mise à niveau du schéma (même chose dans scripts/migrate-db.sh, lancé au démarrage) : une ligne par étape.
CREATE TABLE IF NOT EXISTS QUEST_TEMPLATE (QUEST_ID INTEGER, STEP_ID INTEGER, DIALOG_ID INTEGER, OBJECTIVES TEXT,
    STEP_ORDER INTEGER NOT NULL DEFAULT 0, REWARD_XP INTEGER NOT NULL DEFAULT 0, REWARD_KAMAS INTEGER NOT NULL DEFAULT 0,
    REWARD_ITEMS VARCHAR(255) NOT NULL DEFAULT '', PRIMARY KEY (QUEST_ID, STEP_ID));
ALTER TABLE QUEST_TEMPLATE MODIFY OBJECTIVES TEXT, ADD COLUMN IF NOT EXISTS STEP_ORDER INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS REWARD_XP INTEGER NOT NULL DEFAULT 0, ADD COLUMN IF NOT EXISTS REWARD_KAMAS INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS REWARD_ITEMS VARCHAR(255) NOT NULL DEFAULT '', DROP PRIMARY KEY, ADD PRIMARY KEY (QUEST_ID, STEP_ID);
-- Questions d'ouverture conditionnelles : la liste dépasse 32 caractères (Struktohr : une question par classe).
ALTER TABLE NPC MODIFY QUESTIONS VARCHAR(255);
-- « QUEST_OBJECTIVE » dépasse les 12 caractères du schéma Araknemu.
ALTER TABLE NPC_RESPONSE_ACTION MODIFY ACTION VARCHAR(32) NOT NULL;

DELETE FROM QUEST_TEMPLATE WHERE QUEST_ID IN (43, 172, 173, 174, 179, 180, 181, 182, 183, 184, 185, 188, 189, 191, 193, 199, 200);
INSERT INTO QUEST_TEMPLATE (QUEST_ID, STEP_ID, DIALOG_ID, OBJECTIVES, STEP_ORDER, REWARD_XP, REWARD_KAMAS, REWARD_ITEMS) VALUES
    (43, 131, 2245, '301,kill,469,3', 0, 2500, 20, ''),
    (172, 329, 3557, '704,kill,974,1@1;710,kill,974,1@2;703,kill,972,1@3;712,kill,972,1@4;707,kill,974,1@5;706,kill,973,1@6;702,kill,984,1@7;705,kill,973,1@8;701,kill,973,1@9;708,kill,972,1@10;711,kill,984,1@11;709,kill,984,1@12;713', 0, 105, 0, ''),
    (173, 332, 3569, '720', 0, 120, 150, ''),
    (173, 346, 3571, '750,map,10307', 1, 25, 0, ''),
    (174, 333, 3573, '721,kill,976,1;722,kill,974,1;723,kill,971,1;807,kill,980,1', 0, 370, 0, '8536,1'),
    (179, 345, 3636, '747;748;749;751', 0, 230, 0, ''),
    (180, 347, 3681, '752;753;754;755', 0, 150, 0, '8535,1'),
    (181, 343, 3652, '745', 0, 50, 0, ''),
    (181, 342, 3657, '744', 1, 0, 75, ''),
    (182, 344, 3661, '746', 0, 150, 0, ''),
    (183, 348, 3706, '756', 0, 0, 0, ''),
    (184, 349, 3710, '757;785', 0, 250, 0, '6897,2;8537,1'),
    (185, 350, 3718, '758', 0, 75, 25, ''),
    (188, 358, 3771, '778,kill,999,1', 0, 25, 0, ''),
    (189, 361, 3792, '782', 0, 20, 0, ''),
    (191, 363, 3798, '786,kill,1002,1', 0, 500, 0, '8534,1'),
    (193, 365, 3813, '793,kill,984,1;794', 0, 55, 0, '8545,1'),
    (199, 372, 3832, '810', 0, 75, 75, ''),
    (200, 373, 3854, '811', 0, 10, 0, '');

-- PNJ (NPC_TEMPLATE_ID) -> questions d'ouverture, dans l'ordre d'essai
UPDATE NPC SET QUESTIONS = '2295;2245' WHERE NPC_TEMPLATE_ID = 524;                                   -- Louse Degraine (43)
UPDATE NPC SET QUESTIONS = '3549;3548;3634;3539;3545;3538;3547;3542;3541;3537;3540;3536;3546;3543;3544'
    WHERE NPC_TEMPLATE_ID = 843;                                                                      -- Struktohr Nhin (172)
UPDATE NPC SET QUESTIONS = '3570;3571;3685;3678;3567' WHERE NPC_TEMPLATE_ID = 846;                    -- Djaycy Awooare (173)
UPDATE NPC SET QUESTIONS = '3578;3676;3573' WHERE NPC_TEMPLATE_ID = 847;                              -- Shaa Kwira (174)
UPDATE NPC SET QUESTIONS = '3636;3637;3635;3638;3688;3639' WHERE NPC_TEMPLATE_ID = 855;               -- Qwizitor Nhin (179, 180)
UPDATE NPC SET QUESTIONS = '3674;3675' WHERE NPC_TEMPLATE_ID = 860;                                   -- milicien de la sortie (179)
UPDATE NPC SET QUESTIONS = '3690;3692' WHERE NPC_TEMPLATE_ID = 861;                                   -- milicien du pont (179)
UPDATE NPC SET QUESTIONS = '3691;3693' WHERE NPC_TEMPLATE_ID = 862;                                   -- milicien du cimetière (179)
UPDATE NPC SET QUESTIONS = '3659;3683;3658' WHERE NPC_TEMPLATE_ID = 858;                              -- Babblera Nhin (180, 181)
UPDATE NPC SET QUESTIONS = '3666;3682;3665' WHERE NPC_TEMPLATE_ID = 859;                              -- Xelorat Masket (180, 182)
UPDATE NPC SET QUESTIONS = '3684;3588' WHERE NPC_TEMPLATE_ID = 848;                                   -- Cripeled Nhin (180)
UPDATE NPC SET QUESTIONS = '3673;3644;3646' WHERE NPC_TEMPLATE_ID = 856;                              -- Tellih Gent Nhin (181)
UPDATE NPC SET QUESTIONS = '3653;3655;3660;3654' WHERE NPC_TEMPLATE_ID = 857;                         -- Postor Nhin (181, 182)
UPDATE NPC SET QUESTIONS = '3713;3706;3707' WHERE NPC_TEMPLATE_ID = 868;                              -- Dairdre Aming (183)
UPDATE NPC SET QUESTIONS = '3711;3722;3712;3710' WHERE NPC_TEMPLATE_ID = 869;                         -- Piwi (184)
UPDATE NPC SET QUESTIONS = '3721;3719;3720;3718' WHERE NPC_TEMPLATE_ID = 870;                         -- Danaida (185)
UPDATE NPC SET QUESTIONS = '3773;3772;3771' WHERE NPC_TEMPLATE_ID = 876;                              -- Ganymède Tihot (188)
UPDATE NPC SET QUESTIONS = '3794;3793;3791' WHERE NPC_TEMPLATE_ID = 879;                              -- Eek Mit (189)
UPDATE NPC SET QUESTIONS = '3799;3800;3798;3801' WHERE NPC_TEMPLATE_ID = 880;                         -- Samash Nehofitt (191)
UPDATE NPC SET QUESTIONS = '3818;3815;3816;3813' WHERE NPC_TEMPLATE_ID = 884;                         -- Naiz Keeholder (193)
UPDATE NPC SET QUESTIONS = '3844;3845;3832' WHERE NPC_TEMPLATE_ID = 887;                              -- Marylork (199)
UPDATE NPC SET QUESTIONS = '3855;3850' WHERE NPC_TEMPLATE_ID = 891;                                   -- Lykhen Zisurvivor (200)

REPLACE INTO NPC_QUESTION (QUESTION_ID, RESPONSE_IDS, PARAMETERS, CONDITIONS) VALUES
    -- 43 : Louse Degraine (quête prise en parlant, combat contre 3 écureuils)
    (2295, '', '', 'QT=43'),
    (2245, '1878;-2245', '', ''),
    -- 172 : Struktohr Nhin, une question par classe, puis tuer un monstre et revenir
    (3549, '', '', 'QT=172'),
    (3548, '-3548', '', 'QE=172&QO=704|QE=172&QO=710|QE=172&QO=703|QE=172&QO=712|QE=172&QO=707|QE=172&QO=706|QE=172&QO=702|QE=172&QO=705|QE=172&QO=701|QE=172&QO=708|QE=172&QO=711|QE=172&QO=709'),
    (3634, '', '', 'QE=172'),
    (3539, '3134;3123', '', 'PG=1'), (3545, '3140;3129', '', 'PG=2'), (3538, '3133;3122', '', 'PG=3'),
    (3547, '3142;3131', '', 'PG=4'), (3542, '3137;3126', '', 'PG=5'), (3541, '3136;3125', '', 'PG=6'),
    (3537, '3132;3121', '', 'PG=7'), (3540, '3135;3124', '', 'PG=8'), (3536, '3118;3119', '', 'PG=9'),
    (3546, '3141;3130', '', 'PG=11'), (3543, '3138;3127', '', 'PG=12'), (3544, '3139;3128', '', 'PG=10'),
    (3557, '3120', '', ''),
    -- 173 : Djaycy Awooare (3 plumes de Piou, puis aller voir le champ)
    (3570, '', '', 'QT=173'),
    (3571, '-3571', '', 'QE=173&QO!720&PO=384,3'),
    (3685, '', '', 'QE=173&QO=720'),
    (3678, '', '', 'QE=173'),
    (3567, '3150;3151', '', ''), (3568, '3152;3153', '', ''), (3569, '3154', '', ''),
    -- 174 : Shaa Kwira (4 monstres)
    (3578, '', '', 'QT=174'),
    (3676, '', '', 'QE=174'),
    (3573, '3156;3158', '', ''), (3575, '3159;3160', '', ''),
    -- 179 / 180 : Qwizitor Nhin et ses informateurs
    (3636, '3208;3209', '', 'QE!179&QT!179'),
    (3637, '3240;3239', '', 'QT=179&QE!180&QT!180'),
    (3635, '-3635', '', 'QE=179&QO=749'),
    (3638, '-3638', '', 'QE=180&QO=752&QO=753&QO=754'),
    (3688, '', '', 'QE=179|QE=180'),
    (3639, '', '', ''), (3640, '', '', ''), (3680, '', '', ''), (3681, '', '', ''),
    (3674, '-3674', '', 'QE=179&QO!747'), (3675, '', '', ''),
    (3690, '-3690', '', 'QE=179&QO=747&QO!748'), (3692, '', '', ''),
    (3691, '-3691', '', 'QE=179&QO=748&QO!749'), (3693, '', '', ''),
    (3683, '-3683', '', 'QE=180&QO!752'),
    (3682, '-3682', '', 'QE=180&QO!753'),
    (3684, '-3684', '', 'QE=180&QO!754'), (3588, '', '', ''),
    -- 181 / 182 : la recette de Postor pour Babblera, puis le marteau pour Xelorat
    (3673, '', '', 'QT=181'),
    (3644, '', '', 'QE=181'),
    (3646, '3213;3215;3214', '', ''), (3647, '3216', '', ''), (3648, '3217', '', ''), (3649, '3218', '', ''),
    (3650, '3219;3220', '', ''), (3651, '3221', '', ''), (3652, '3222', '', ''),
    (3653, '', '', 'QE=181&QO=745'),
    (3655, '3223', '', 'QE=181'),
    (3660, '3228;3227', '', 'QT=181&QE!182&QT!182'),
    (3654, '', '', ''),
    (3656, '3224;3225', '', ''), (3657, '3226', '', ''),
    (3661, '3229', '', ''), (3662, '3230', '', ''), (3663, '3231', '', ''),
    (3659, '-3659', '', 'QE=181&QO=745&QO!744&PO=8528'),
    (3658, '', '', ''),
    (3666, '3233;3232;-3666', '', 'QE=182&PO=8529'),
    (3665, '', '', ''), (3667, '3234', '', ''),
    -- 183 : Dairdre Aming
    (3713, '', '', 'QT=183'),
    (3706, '3248', '', 'QE!183'),
    (3707, '3250;3249', '', ''), (3708, '3252;3251', '', ''), (3709, '3253', '', ''),
    -- 184 : Piwi (6 plumes bleues, 6 plumes jaunes)
    (3711, '', '', 'QT=184'),
    (3722, '-3722', '', 'QE=184&PO=289,6&PO=421,6'),
    (3712, '', '', 'QE=184'),
    (3710, '3260;3262', '', ''), (3724, '3269;3265', '', ''), (3723, '3264;3263', '', ''), (3725, '3266', '', ''),
    -- 185 : Danaida (4 eaux)
    (3721, '', '', 'QT=185'),
    (3719, '3259;-3719', '', 'QE=185&PO=311,4'),
    (3720, '', '', 'QE=185'),
    (3718, '3258;3257', '', ''),
    -- 188 : Ganymède Tihot (quête prise en parlant, battre un épouvantail)
    (3773, '', '', 'QT=188'),
    (3772, '3400', '', 'QE=188'),
    (3771, '3398;-3771', '', ''),
    -- 189 : Eek Mit
    (3794, '', '', 'QT=189'),
    (3793, '-3793', '', 'QE=189'),
    (3791, '3328;3329', '', ''), (3792, '3330', '', ''),
    -- 191 : Samash Nehofitt (niveau 7, combat contre l'Écraz)
    (3799, '', '', 'QT=191'),
    (3800, '3336;3337', '', 'QE=191'),
    (3798, '3335;3334', '', 'PL>6'),
    (3801, '3333', '', ''),
    -- 193 : Naiz Keeholder (combat contre le Petit Chef de Guerre Bouftou)
    (3818, '', '', 'QT=193'),
    (3815, '-3815', '', 'QE=193&QO=793'),
    (3816, '3350;3351', '', 'QE=193'),
    (3813, '3349;3348', '', ''),
    -- 199 : Marylork (2 fleurs)
    (3844, '-3844', '', 'QE=199&PO=884,2'),
    (3845, '', '', 'QE=199|QT=199'),
    (3832, '3363;3364', '', ''),
    -- 200 : Lykhen Zisurvivor (quête prise en parlant)
    (3855, '', '', 'QT=200'),
    (3850, '3388;3389;-3850', '', ''), (3851, '3390;3391', '', ''), (3852, '3392;3393', '', ''), (3853, '3394', '', '');

DELETE FROM NPC_RESPONSE_ACTION WHERE RESPONSE_ID IN (
    1878, -2245,
    3118, 3119, 3120, 3121, 3122, 3123, 3124, 3125, 3126, 3127, 3128, 3129, 3130, 3131, 3132, 3133, 3134, 3135, 3136, 3137,
    3138, 3139, 3140, 3141, 3142, -3548,
    3150, 3151, 3152, 3153, 3154, -3571, 3156, 3158, 3159, 3160,
    3208, 3209, 3239, 3240, -3635, -3638, -3674, -3690, -3691, -3683, -3682, -3684,
    3213, 3214, 3215, 3216, 3217, 3218, 3219, 3220, 3221, 3222, 3223, 3224, 3225, 3226, 3227, 3228, 3229, 3230, 3231,
    -3659, -3666, 3232, 3233, 3234,
    3248, 3249, 3250, 3251, 3252, 3253,
    3260, 3262, 3263, 3264, 3265, 3266, 3269, -3722,
    3257, 3258, 3259, -3719,
    3398, 3400, -3771,
    3328, 3329, 3330, -3793,
    3333, 3334, 3335, 3336, 3337,
    3348, 3349, 3350, 3351, -3815,
    3363, 3364, -3844,
    3388, 3389, 3390, 3391, 3392, 3393, 3394, -3850);
INSERT INTO NPC_RESPONSE_ACTION (RESPONSE_ID, ACTION, ARGUMENTS) VALUES
    (1878, 'FIGHT', '469,2;469,3;469,4'), (-2245, 'QUEST_START', '43'),
    -- 172 : accepter (question 3557) ou refuser, selon la classe
    (3134, 'NEXT', '3557'), (3140, 'NEXT', '3557'), (3133, 'NEXT', '3557'), (3142, 'NEXT', '3557'), (3137, 'NEXT', '3557'),
    (3136, 'NEXT', '3557'), (3132, 'NEXT', '3557'), (3135, 'NEXT', '3557'), (3118, 'NEXT', '3557'), (3141, 'NEXT', '3557'),
    (3138, 'NEXT', '3557'), (3139, 'NEXT', '3557'),
    (3123, 'LEAVE', ''), (3129, 'LEAVE', ''), (3122, 'LEAVE', ''), (3131, 'LEAVE', ''), (3126, 'LEAVE', ''), (3125, 'LEAVE', ''),
    (3121, 'LEAVE', ''), (3124, 'LEAVE', ''), (3119, 'LEAVE', ''), (3130, 'LEAVE', ''), (3127, 'LEAVE', ''), (3128, 'LEAVE', ''),
    (3120, 'QUEST_START', '172'), (3120, 'LEAVE', ''),
    (-3548, 'QUEST_OBJECTIVE', '172,713'),
    -- 173
    (3150, 'NEXT', '3568'), (3151, 'LEAVE', ''), (3153, 'LEAVE', ''), (3152, 'NEXT', '3569'),
    (3154, 'QUEST_START', '173'), (3154, 'LEAVE', ''),
    (-3571, 'QUEST_OBJECTIVE', '173,720'), (-3571, 'REM_OBJECTS', '384,3'),
    -- 174
    (3156, 'LEAVE', ''), (3160, 'LEAVE', ''), (3158, 'NEXT', '3575'), (3159, 'QUEST_START', '174'), (3159, 'LEAVE', ''),
    -- 179 / 180
    (3209, 'NEXT', '3640'), (3208, 'QUEST_START', '179'), (3208, 'LEAVE', ''),
    (3239, 'NEXT', '3680'), (3240, 'QUEST_START', '180'), (3240, 'NEXT', '3681'),
    (-3635, 'QUEST_OBJECTIVE', '179,751'), (-3638, 'QUEST_OBJECTIVE', '180,755'),
    (-3674, 'QUEST_OBJECTIVE', '179,747'), (-3690, 'QUEST_OBJECTIVE', '179,748'), (-3691, 'QUEST_OBJECTIVE', '179,749'),
    (-3683, 'QUEST_OBJECTIVE', '180,752'), (-3682, 'QUEST_OBJECTIVE', '180,753'), (-3684, 'QUEST_OBJECTIVE', '180,754'),
    -- 181 / 182
    (3213, 'NEXT', '3647'), (3214, 'NEXT', '3647'), (3215, 'NEXT', '3647'), (3216, 'NEXT', '3648'), (3217, 'NEXT', '3649'),
    (3218, 'NEXT', '3650'), (3219, 'NEXT', '3651'), (3220, 'LEAVE', ''), (3221, 'NEXT', '3652'),
    (3222, 'QUEST_START', '181'), (3222, 'LEAVE', ''),
    (3223, 'NEXT', '3656'), (3224, 'QUEST_OBJECTIVE', '181,745'), (3224, 'ADD_OBJECTS', '8528,1'), (3224, 'NEXT', '3657'),
    (3225, 'LEAVE', ''), (3226, 'LEAVE', ''),
    (3228, 'LEAVE', ''), (3227, 'NEXT', '3661'), (3229, 'NEXT', '3662'), (3230, 'NEXT', '3663'),
    (3231, 'ADD_OBJECTS', '8529,1'), (3231, 'QUEST_START', '182'), (3231, 'LEAVE', ''),
    (-3659, 'QUEST_OBJECTIVE', '181,744'), (-3659, 'REM_OBJECTS', '8528,1'),
    (-3666, 'QUEST_OBJECTIVE', '182,746'), (-3666, 'REM_OBJECTS', '8529,1'),
    (3232, 'LEAVE', ''), (3233, 'NEXT', '3667'), (3234, 'LEAVE', ''),
    -- 183 : l'XP dépend de la réponse (Lua : 5, 10 ou 20)
    (3248, 'QUEST_START', '183'), (3248, 'NEXT', '3707'), (3249, 'NEXT', '3708'), (3251, 'NEXT', '3709'),
    (3250, 'ADD_XP', '5'), (3250, 'QUEST_OBJECTIVE', '183,756'), (3250, 'LEAVE', ''),
    (3252, 'ADD_XP', '10'), (3252, 'QUEST_OBJECTIVE', '183,756'), (3252, 'LEAVE', ''),
    (3253, 'ADD_XP', '20'), (3253, 'QUEST_OBJECTIVE', '183,756'), (3253, 'LEAVE', ''),
    -- 184
    (3260, 'NEXT', '3723'), (3262, 'NEXT', '3724'), (3265, 'NEXT', '3710'), (3269, 'NEXT', '3723'), (3264, 'LEAVE', ''),
    (3263, 'NEXT', '3725'), (3266, 'QUEST_START', '184'), (3266, 'LEAVE', ''),
    (-3722, 'QUEST_OBJECTIVE', '184,757,785'), (-3722, 'REM_OBJECTS', '289,6;421,6'),
    -- 185
    (3258, 'QUEST_START', '185'), (3258, 'LEAVE', ''), (3257, 'LEAVE', ''), (3259, 'LEAVE', ''),
    (-3719, 'QUEST_OBJECTIVE', '185,758'), (-3719, 'REM_OBJECTS', '311,4'),
    -- 188
    (3398, 'LEAVE', ''), (3400, 'LEAVE', ''), (-3771, 'QUEST_START', '188'),
    -- 189
    (3328, 'NEXT', '3792'), (3329, 'LEAVE', ''), (3330, 'QUEST_START', '189'), (3330, 'LEAVE', ''),
    (-3793, 'QUEST_OBJECTIVE', '189,782'),
    -- 191
    (3335, 'QUEST_START', '191'), (3335, 'FIGHT', '1002,2'), (3336, 'FIGHT', '1002,2'),
    (3334, 'LEAVE', ''), (3337, 'LEAVE', ''), (3333, 'LEAVE', ''),
    -- 193
    (3349, 'QUEST_START', '193'), (3349, 'FIGHT', '984,1'), (3350, 'FIGHT', '984,1'), (3348, 'LEAVE', ''), (3351, 'LEAVE', ''),
    (-3815, 'QUEST_OBJECTIVE', '193,794'),
    -- 199
    (3363, 'QUEST_START', '199'), (3363, 'LEAVE', ''), (3364, 'LEAVE', ''),
    (-3844, 'QUEST_OBJECTIVE', '199,810'), (-3844, 'REM_OBJECTS', '884,2'),
    -- 200 : l'XP dépend de la réponse (Lua : 6, 12, 18 ou 24)
    (-3850, 'QUEST_START', '200'), (3389, 'NEXT', '3851'), (3391, 'NEXT', '3852'), (3393, 'NEXT', '3853'),
    (3388, 'ADD_XP', '6'), (3388, 'QUEST_OBJECTIVE', '200,811'), (3388, 'LEAVE', ''),
    (3390, 'ADD_XP', '12'), (3390, 'QUEST_OBJECTIVE', '200,811'), (3390, 'LEAVE', ''),
    (3392, 'ADD_XP', '18'), (3392, 'QUEST_OBJECTIVE', '200,811'), (3392, 'LEAVE', ''),
    (3394, 'ADD_XP', '24'), (3394, 'QUEST_OBJECTIVE', '200,811'), (3394, 'LEAVE', '');
