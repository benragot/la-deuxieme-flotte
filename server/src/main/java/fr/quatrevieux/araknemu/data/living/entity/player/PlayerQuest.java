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

/**
 * Quest started (or finished) by a player
 */
public final class PlayerQuest {
    private final int playerId;
    private final int questId;
    private final boolean finished;

    public PlayerQuest(int playerId, int questId, boolean finished) {
        this.playerId = playerId;
        this.questId = questId;
        this.finished = finished;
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
}
