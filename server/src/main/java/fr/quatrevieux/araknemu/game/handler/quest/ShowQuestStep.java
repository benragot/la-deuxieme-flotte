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

import fr.quatrevieux.araknemu.data.living.entity.player.PlayerQuest;
import fr.quatrevieux.araknemu.data.world.entity.quest.QuestTemplate;
import fr.quatrevieux.araknemu.game.handler.AbstractPlayingPacketHandler;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.game.quest.QuestService;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.quest.AskQuestStep;
import fr.quatrevieux.araknemu.network.game.out.quest.QuestStep;

import java.util.List;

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
        for (PlayerQuest quest : service.quests(player)) {
            final QuestTemplate step = service.step(quest);

            if (quest.questId() != packet.questId() || step == null) {
                continue;
            }

            final List<QuestTemplate> steps = service.steps(quest.questId());
            final int index = steps.indexOf(step);

            session.send(new QuestStep(
                step,
                service.objectives(player, step),
                // Finished quest : all objectives are done
                objective -> quest.finished() || service.isReached(player, quest, objective),
                index > 0 ? Integer.toString(steps.get(index - 1).stepId()) : "",
                index + 1 < steps.size() && !quest.finished() ? Integer.toString(steps.get(index + 1).stepId()) : ""
            ));
        }
    }

    @Override
    public Class<AskQuestStep> packet() {
        return AskQuestStep.class;
    }
}
