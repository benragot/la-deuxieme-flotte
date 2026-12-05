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

package fr.quatrevieux.araknemu.game.handler.quest;

import fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate;
import fr.quatrevieux.araknemu.game.handler.AbstractPlayingPacketHandler;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.game.quest.QuestService;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.quest.AskQuestStep;
import fr.quatrevieux.araknemu.network.game.out.quest.QuestStep;

/**
 * Send the current step of a quest in progress
 */
public final class ShowQuestStep extends AbstractPlayingPacketHandler<AskQuestStep> {
    private final QuestService service;

    public ShowQuestStep(QuestService service) {
        this.service = service;
    }

    @Override
    public void handle(GameSession session, GamePlayer player, AskQuestStep packet) {
        final QuestTemplate quest = service.template(packet.questId());

        if (quest == null) {
            return;
        }

        if (service.isActive(player, quest.id())) {
            session.send(new QuestStep(quest, objective -> service.isReached(player, objective)));
        } else if (service.isFinished(player, quest.id())) {
            // Finished quest : all objectives are done
            session.send(new QuestStep(quest, objective -> true));
        }
    }

    @Override
    public Class<AskQuestStep> packet() {
        return AskQuestStep.class;
    }
}
