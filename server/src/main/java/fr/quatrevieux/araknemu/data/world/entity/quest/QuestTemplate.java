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
 * Definition of a quest (one step)
 * Texts and rewards displayed by the client are stored on swf quests_xx.swf (Q.q, Q.s and Q.o)
 */
public final class QuestTemplate {
    private final int id;
    private final int stepId;
    private final int dialogId;
    private final List<Objective> objectives;

    public QuestTemplate(int id, int stepId, int dialogId, List<Objective> objectives) {
        this.id = id;
        this.stepId = stepId;
        this.dialogId = dialogId;
        this.objectives = objectives;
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
     * Objective of a step
     */
    public static final class Objective {
        private final int id;
        private final int itemId;
        private final int quantity;

        /**
         * @param itemId Item to own, or 0 if the objective is only reached by finishing the quest
         */
        public Objective(int id, int itemId, int quantity) {
            this.id = id;
            this.itemId = itemId;
            this.quantity = quantity;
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
    }
}
