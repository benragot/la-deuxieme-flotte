/*
 * This file is part of Araknemu.
 *
 * Araknemu is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Lesser General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * Araknemu is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU Lesser General Public License for more details.
 *
 * You should have received a copy of the GNU Lesser General Public License
 * along with Araknemu.  If not, see <https://www.gnu.org/licenses/>.
 *
 * Copyright (c) 2026 La Deuxième Flotte
 */

package fr.quatrevieux.araknemu.data.world.entity.quest;

import java.util.List;

/**
 * Definition of one step of a quest (a quest has one row per step, ordered by STEP_ORDER)
 * Texts displayed by the client are stored on swf quests_xx.swf (Q.q, Q.s and Q.o)
 */
public final class QuestTemplate {
    private final int id;
    private final int stepId;
    private final int dialogId;
    private final List<Objective> objectives;
    private final long rewardXp;
    private final long rewardKamas;
    private final String rewardItems;

    public QuestTemplate(int id, int stepId, int dialogId, List<Objective> objectives) {
        this(id, stepId, dialogId, objectives, 0, 0, "");
    }

    /**
     * @param rewardItems Items given when the step is completed : "id,quantity;id,quantity"
     */
    public QuestTemplate(int id, int stepId, int dialogId, List<Objective> objectives, long rewardXp, long rewardKamas, String rewardItems) {
        this.id = id;
        this.stepId = stepId;
        this.dialogId = dialogId;
        this.objectives = objectives;
        this.rewardXp = rewardXp;
        this.rewardKamas = rewardKamas;
        this.rewardItems = rewardItems;
    }

    /**
     * Quest id (Q.q)
     */
    public int id() {
        return id;
    }

    /**
     * Step id (Q.s)
     */
    public int stepId() {
        return stepId;
    }

    /**
     * The NPC question displayed as reminder of the step
     */
    public int dialogId() {
        return dialogId;
    }

    public List<Objective> objectives() {
        return objectives;
    }

    /**
     * Experience given when all the objectives of the step are completed (multiplied by the quest XP rate)
     */
    public long rewardXp() {
        return rewardXp;
    }

    public long rewardKamas() {
        return rewardKamas;
    }

    /**
     * Items given when the step is completed : "id,quantity;id,quantity"
     */
    public String rewardItems() {
        return rewardItems;
    }

    /**
     * Objective of a step
     *
     * Kinds : item to own (itemId), monster to kill in one fight (monsterId), map to visit (mapId),
     * or completed by a dialog (QUEST_OBJECTIVE action) when all are 0
     */
    public static final class Objective {
        private final int id;
        private final int itemId;
        private final int quantity;
        private final int monsterId;
        private final int mapId;
        private final int race;

        /**
         * @param itemId Item to own, or 0 if the objective is only reached by finishing the quest
         */
        public Objective(int id, int itemId, int quantity) {
            this(id, itemId, quantity, 0, 0, 0);
        }

        /**
         * @param quantity Items to own, or monsters to kill
         * @param race Only for this race (class id, 0 = all)
         */
        public Objective(int id, int itemId, int quantity, int monsterId, int mapId, int race) {
            this.id = id;
            this.itemId = itemId;
            this.quantity = quantity;
            this.monsterId = monsterId;
            this.mapId = mapId;
            this.race = race;
        }

        /**
         * Objective id (Q.o)
         */
        public int id() {
            return id;
        }

        public int itemId() {
            return itemId;
        }

        public int quantity() {
            return quantity;
        }

        public int monsterId() {
            return monsterId;
        }

        public int mapId() {
            return mapId;
        }

        /**
         * The class (race id) concerned by the objective, or 0 for all
         */
        public int race() {
            return race;
        }
    }
}
