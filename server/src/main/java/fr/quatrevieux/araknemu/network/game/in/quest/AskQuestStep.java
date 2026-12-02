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

package fr.quatrevieux.araknemu.network.game.in.quest;

import fr.quatrevieux.araknemu.core.network.parser.Packet;
import fr.quatrevieux.araknemu.core.network.parser.ParsePacketException;
import fr.quatrevieux.araknemu.core.network.parser.SinglePacketParser;
import fr.quatrevieux.araknemu.util.ParseUtils;
import org.checkerframework.common.value.qual.MinLen;

/**
 * Ask details of the current step of a quest
 * Format : "QS[quest id]" or "QS[quest id]|[step delta]" (the delta is never sent by the quest book)
 *
 * https://github.com/Emudofus/Dofus/blob/1.29/dofus/aks/Quests.as
 */
public final class AskQuestStep implements Packet {
    private final int questId;

    public AskQuestStep(int questId) {
        this.questId = questId;
    }

    public int questId() {
        return questId;
    }

    public static final class Parser implements SinglePacketParser<AskQuestStep> {
        @Override
        public AskQuestStep parse(String input) throws ParsePacketException {
            final int separator = input.indexOf('|');

            return new AskQuestStep(ParseUtils.parseNonNegativeInt(separator < 0 ? input : input.substring(0, separator)));
        }

        @Override
        public @MinLen(2) String code() {
            return "QS";
        }
    }
}
