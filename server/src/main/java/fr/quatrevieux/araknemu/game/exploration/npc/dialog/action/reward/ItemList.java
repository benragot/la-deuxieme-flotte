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

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Parse a list of items for dialog actions : "id,quantity;id,quantity" (quantity defaults to 1)
 */
public final class ItemList {
    private ItemList() {
    }

    public static Map<Integer, Integer> parse(String arguments) {
        final Map<Integer, Integer> items = new LinkedHashMap<>();

        for (String part : arguments.split(";")) {
            if (part.trim().isEmpty()) {
                continue;
            }

            final String[] values = part.split(",");
            final int id = Integer.parseInt(values[0].trim());
            final int quantity = values.length > 1 ? Integer.parseInt(values[1].trim()) : 1;

            if (quantity > 0) {
                items.merge(id, quantity, Integer::sum);
            }
        }

        return items;
    }
}
