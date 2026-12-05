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

package fr.quatrevieux.araknemu.game.player.fruit;

import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.effect.ItemEffect;
import fr.quatrevieux.araknemu.game.item.inventory.ItemEntry;
import fr.quatrevieux.araknemu.game.item.inventory.exception.InventoryException;
import fr.quatrevieux.araknemu.game.item.type.FruitItem;

import java.util.List;
import java.util.stream.Collectors;

/**
 * Display-only inventory entry of the eaten fruit (mod La Deuxième Flotte)
 *
 * It is never stored in the inventory : it is only sent to the client, on the first buff slot (position 20),
 * so the client shows it in the buff bar (top of the screen, like the candies), and its effects on click.
 */
public final class FruitBuffEntry implements ItemEntry {
    /**
     * Entry id, out of the range of the real inventory entries
     */
    public static final int ID = 0x7FFFFFF0;

    /**
     * First buff slot of the client (dofus.graphics.gapi.ui.Buff)
     */
    public static final int POSITION = 20;

    private final FruitItem fruit;

    public FruitBuffEntry(FruitItem fruit) {
        this.fruit = fruit;
    }

    @Override
    public int id() {
        return ID;
    }

    @Override
    public int position() {
        return POSITION;
    }

    @Override
    public Item item() {
        return fruit;
    }

    @Override
    public int quantity() {
        return 1;
    }

    @Override
    public void add(int quantity) {
        throw new InventoryException("The eaten fruit cannot be modified");
    }

    @Override
    public void remove(int quantity) throws InventoryException {
        throw new InventoryException("The eaten fruit cannot be modified");
    }

    @Override
    public List<ItemTemplateEffectEntry> effects() {
        return fruit.effects().stream().map(ItemEffect::toTemplate).collect(Collectors.toList());
    }

    @Override
    public int templateId() {
        return fruit.template().id();
    }
}
