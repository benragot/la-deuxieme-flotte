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
import fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition.DialogCondition;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.network.game.out.info.Information;

import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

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
        return items.entrySet().stream().allMatch(entry -> DialogCondition.count(player, entry.getKey()) >= entry.getValue());
    }

    @Override
    public void apply(ExplorationPlayer player) {
        for (Map.Entry<Integer, Integer> item : items.entrySet()) {
            final List<InventoryEntry> entries = player.inventory()
                .stream()
                .filter(entry -> entry.item().template().id() == item.getKey())
                .collect(Collectors.toList())
            ;

            int remaining = item.getValue();

            for (InventoryEntry entry : entries) {
                final int toRemove = Math.min(entry.quantity(), remaining);

                if (toRemove <= 0) {
                    continue;
                }

                entry.remove(toRemove);
                remaining -= toRemove;

                if (remaining <= 0) {
                    break;
                }
            }

            // Im022 : "Tu as perdu %1 '%2'."
            player.send(new Information(22, item.getValue() - Math.max(remaining, 0), item.getKey()));
        }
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
