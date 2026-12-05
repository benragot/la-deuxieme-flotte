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

package fr.quatrevieux.araknemu.data.living.entity.player;

import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;

import java.util.Collections;
import java.util.List;

/**
 * The fruit eaten by a player (mod La Deuxième Flotte) : only one per player, the last eaten
 */
public final class PlayerFruit {
    private final int playerId;
    private final int itemTemplateId;
    private final List<ItemTemplateEffectEntry> effects;

    public PlayerFruit(int playerId, int itemTemplateId, List<ItemTemplateEffectEntry> effects) {
        this.playerId = playerId;
        this.itemTemplateId = itemTemplateId;
        this.effects = effects;
    }

    public int playerId() {
        return playerId;
    }

    public int itemTemplateId() {
        return itemTemplateId;
    }

    /**
     * The rolled effects of the eaten item
     */
    public List<ItemTemplateEffectEntry> effects() {
        return effects;
    }

    /**
     * Create the criteria for get the fruit of a player
     */
    public static PlayerFruit forPlayer(int playerId) {
        return new PlayerFruit(playerId, 0, Collections.emptyList());
    }
}
