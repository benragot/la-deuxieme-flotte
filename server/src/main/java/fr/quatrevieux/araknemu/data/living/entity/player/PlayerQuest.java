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

package fr.quatrevieux.araknemu.data.living.entity.player;

import java.util.Collections;
import java.util.Set;

/**
 * Quest started (or finished) by a player
 */
public final class PlayerQuest {
    private final int playerId;
    private final int questId;
    private final boolean finished;
    private final int stepId;
    private final Set<Integer> objectives;

    public PlayerQuest(int playerId, int questId, boolean finished) {
        this(playerId, questId, finished, 0, Collections.emptySet());
    }

    /**
     * @param stepId Current step (0 = the first one)
     * @param objectives Completed objectives, all steps included
     */
    public PlayerQuest(int playerId, int questId, boolean finished, int stepId, Set<Integer> objectives) {
        this.playerId = playerId;
        this.questId = questId;
        this.finished = finished;
        this.stepId = stepId;
        this.objectives = objectives;
    }

    public int playerId() {
        return playerId;
    }

    /**
     * @see fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate#id()
     */
    public int questId() {
        return questId;
    }

    public boolean finished() {
        return finished;
    }

    /**
     * The current step id, or 0 for the first step
     *
     * @see fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate#stepId()
     */
    public int stepId() {
        return stepId;
    }

    /**
     * Ids of the completed objectives (of all steps)
     */
    public Set<Integer> objectives() {
        return objectives;
    }
}
