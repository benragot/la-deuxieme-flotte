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
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.network.game.out.info.Information;

import java.util.HashMap;
import java.util.Map;

/**
 * Give items to the player (quest rewards)
 *
 * Arguments : "id,quantity;id,quantity"
 */
public final class AddObjects implements Action {
    private final ItemService service;
    private final Map<Integer, Integer> items;

    public AddObjects(ItemService service, Map<Integer, Integer> items) {
        this.service = service;
        this.items = items;
    }

    @Override
    public boolean check(ExplorationPlayer player) {
        return true;
    }

    @Override
    public void apply(ExplorationPlayer player) {
        for (Map.Entry<Integer, Integer> entry : items.entrySet()) {
            final int quantity = entry.getValue();

            if (quantity <= 0) {
                continue;
            }

            final Map<Item, Integer> created = new HashMap<>();

            for (int count = 0; count < quantity; ++count) {
                created.merge(service.create(entry.getKey()), 1, Integer::sum);
            }

            for (Map.Entry<Item, Integer> stack : created.entrySet()) {
                final int count = stack.getValue();

                if (count > 0) {
                    player.inventory().add(stack.getKey(), count);
                }
            }

            // Im021 : "Tu as obtenu %1 '%2'."
            player.send(new Information(21, quantity, entry.getKey()));
        }
    }

    public static final class Factory implements ActionFactory {
        private final ItemService service;

        public Factory(ItemService service) {
            this.service = service;
        }

        @Override
        public String type() {
            return "ADD_OBJECTS";
        }

        @Override
        public Action create(ResponseAction entity) {
            return new AddObjects(service, ItemList.parse(entity.arguments()));
        }
    }
}
