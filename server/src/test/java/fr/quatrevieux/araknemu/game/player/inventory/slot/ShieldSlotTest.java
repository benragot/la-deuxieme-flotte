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
 */

package fr.quatrevieux.araknemu.game.player.inventory.slot;

import fr.quatrevieux.araknemu.core.event.DefaultListenerAggregate;
import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerItem;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.inventory.ItemStorage;
import fr.quatrevieux.araknemu.game.item.inventory.exception.InventoryException;
import fr.quatrevieux.araknemu.game.item.type.Weapon;
import fr.quatrevieux.araknemu.game.item.type.Wearable;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.player.inventory.PlayerInventory;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.ArrayList;
import java.util.Arrays;

import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class ShieldSlotTest extends GameBaseCase {
    private ShieldSlot slot;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet
            .pushItemTemplates()
            .pushItemSets()
        ;

        dataSet.pushItemTemplate(new ItemTemplate(9001, 82, "Bouclier de Sidimote", 1, Arrays.asList(
            new ItemTemplateEffectEntry(Effect.ADD_VITALITY, 1, 40, 0, "1d40+0")
        ), 10, "", 0, "", 0));

        slot = new ShieldSlot(new DefaultListenerAggregate(), Mockito.mock(ItemStorage.class), gamePlayer());
    }

    @Test
    void shieldIsCreatedAsWearable() throws Exception {
        assertInstanceOf(Wearable.class, container.get(ItemService.class).create(9001, true));
    }

    @Test
    void checkBadType() {
        assertThrows(InventoryException.class, () -> slot.check(container.get(ItemService.class).create(2428), 1));
    }

    @Test
    void checkAlreadySet() {
        slot.uncheckedSet(new InventoryEntry(null, null, null));

        assertThrows(InventoryException.class, () -> slot.check(container.get(ItemService.class).create(9001), 1));
    }

    @Test
    void checkSuccess() throws Exception {
        slot.check(container.get(ItemService.class).create(9001), 1);
    }

    @Test
    void setFail() {
        assertThrows(InventoryException.class, () -> slot.set(
            new InventoryEntry(null, new PlayerItem(1, 1, 2428, new ArrayList<>(), 1, -1), container.get(ItemService.class).create(2428)
        )));

        assertFalse(slot.entry().isPresent());
    }

    @Test
    void setSuccess() throws Exception {
        InventoryEntry entry = new InventoryEntry(null, new PlayerItem(1, 1, 9001, new ArrayList<>(), 1, -1), container.get(ItemService.class).create(9001));

        slot.set(entry);

        assertSame(entry, slot.entry().get());
        assertSame(entry.item(), slot.equipment().get());
    }

    @Test
    void shieldWithTwoHandedWeapon() throws Exception {
        dataSet.pushItemTemplate(new ItemTemplate(9002, 2, "Arc à deux mains", 1, new ArrayList<>(), 10, "", 0, "4;2;6;30;50;5;1", 0));
        final Weapon bow = (Weapon) container.get(ItemService.class).create(9002);
        final PlayerInventory inventory = gamePlayer(true).inventory();

        assertTrue(bow.info().isTwoHanded());

        final InventoryEntry weapon = inventory.add(bow, 1);
        final InventoryEntry shield = inventory.add(container.get(ItemService.class).create(9001), 1);

        weapon.move(WeaponSlot.SLOT_ID, 1);
        shield.move(ShieldSlot.SLOT_ID, 1);

        assertSame(weapon, inventory.bySlot(WeaponSlot.SLOT_ID).get());
        assertSame(shield, inventory.bySlot(ShieldSlot.SLOT_ID).get());
    }
}
