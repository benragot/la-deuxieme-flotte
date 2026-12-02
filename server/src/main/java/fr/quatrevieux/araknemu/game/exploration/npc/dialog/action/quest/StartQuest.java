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

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.quest;

import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.game.quest.QuestService;

/**
 * Start a quest. The response is available only if the quest has never been started
 *
 * Arguments : the quest id
 */
public final class StartQuest implements Action {
    private final QuestService service;
    private final int questId;

    public StartQuest(QuestService service, int questId) {
        this.service = service;
        this.questId = questId;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return service.template(questId) != null && !service.isActive(player.player(), questId) && !service.isFinished(player.player(), questId);
    }

    @Override
    public void apply(ExplorationPlayer player) {
        service.start(player.player(), questId);
    }

    public static final class Factory implements ActionFactory {
        private final QuestService service;

        public Factory(QuestService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "QUEST_START";
        }

        @Override
        public Action create(ResponseAction entity) {
            return new StartQuest(service, Integer.parseInt(entity.arguments().trim()));
        }
    }
}
