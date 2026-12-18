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

import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;

/**
 * Complete objectives of the current step of a quest (talk to a NPC, bring items with REM_OBJECTS...)
 * The response is available only if all the objectives can be completed
 *
 * Arguments : "quest,objective[,objective...]"
 */
public final class CompleteObjective implements Action {
    private final QuestService service;
    private final int questId;
    private final List<Integer> objectives;

    public CompleteObjective(QuestService service, int questId, List<Integer> objectives) {
        this.service = service;
        this.questId = questId;
        this.objectives = objectives;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return service.canComplete(player.player(), questId, objectives);
    }

    @Override
    public void apply(ExplorationPlayer player) {
        service.complete(player.player(), questId, objectives);
    }

    public static final class Factory implements ActionFactory {
        private final QuestService service;

        public Factory(QuestService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "QUEST_OBJECTIVE";
        }

        @Override
        public Action create(ResponseAction entity) {
            final List<Integer> values = Arrays.stream(entity.arguments().split(","))
                .map(value -> Integer.parseInt(value.trim()))
                .collect(Collectors.toList())
            ;

            return new CompleteObjective(service, values.get(0), values.subList(1, values.size()));
        }
    }
}
