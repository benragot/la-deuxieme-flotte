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

package fr.quatrevieux.araknemu.network.game.out.quest;

import fr.quatrevieux.araknemu.data.living.entity.player.PlayerQuest;

import java.util.Collection;

/**
 * List of quests of the player
 * Format : "QL+[quest id];[1 if finished];[sort order]|..." (the third char is ignored by the client)
 *
 * https://github.com/Emudofus/Dofus/blob/1.29/dofus/aks/Quests.as
 */
public final class QuestList {
    private final Collection<PlayerQuest> quests;

    public QuestList(Collection<PlayerQuest> quests) {
        this.quests = quests;
    }

    @Override
    public String toString() {
        final StringBuilder sb = new StringBuilder("QL+");
        int order = 0;

        for (PlayerQuest quest : quests) {
            if (order > 0) {
                sb.append('|');
            }

            sb.append(quest.questId()).append(';').append(quest.finished() ? '1' : '0').append(';').append(order);
            ++order;
        }

        return sb.toString();
    }
}
