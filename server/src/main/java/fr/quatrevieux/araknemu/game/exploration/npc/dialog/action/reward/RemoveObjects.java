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
 * Copyright (c) 2017-2019 Vincent Quatrevieux
 * Copyright (c) 2026 La Deuxième Flotte
 */

package fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.reward;

import fr.quatrevieux.araknemu.data.world.entity.environment.npc.ResponseAction;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.Action;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.ActionFactory;
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.action.object.RemoveObject;
import fr.quatrevieux.araknemu.network.game.out.info.Information;

import java.util.Map;

/**
 * Take several items from the player (quest objectives)
 * The response is available only if the player has all the items
 *
 * Arguments : "id,quantity;id,quantity"
 */
public final class RemoveObjects implements Action {
    private final Map<Integer, Integer> items;

    public RemoveObjects(Map<Integer, Integer> items) {
        this.items = items;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return items.entrySet().stream().allMatch(item -> action(item).check(player));
    }

    @Override
    public void apply(ExplorationPlayer player) {
        for (Map.Entry<Integer, Integer> item : items.entrySet()) {
            action(item).apply(player);

            // Im022 : "Tu as perdu %1 '%2'."
            player.send(new Information(22, item.getValue(), item.getKey()));
        }
    }

    @SuppressWarnings("argument") // quantities are > 0, see ItemList
    private static RemoveObject action(Map.Entry<Integer, Integer> item) {
        return new RemoveObject(item.getKey(), item.getValue(), true);
    }

    public static final class Factory implements ActionFactory {
        @Override
        public String type() {
            return "REM_OBJECTS";
        }

        @Override
        public Action create(ResponseAction entity) {
            return new RemoveObjects(ItemList.parse(entity.arguments()));
        }
    }
}
