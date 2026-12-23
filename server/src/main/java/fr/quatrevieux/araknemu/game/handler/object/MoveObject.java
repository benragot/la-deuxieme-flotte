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

package fr.quatrevieux.araknemu.game.handler.object;

import fr.quatrevieux.araknemu.game.handler.AbstractPlayingPacketHandler;
import fr.quatrevieux.araknemu.game.item.inventory.ItemEntry;
import fr.quatrevieux.araknemu.game.item.inventory.exception.AlreadyEquippedException;
import fr.quatrevieux.araknemu.game.item.inventory.exception.BadLevelException;
import fr.quatrevieux.araknemu.game.item.inventory.exception.InventoryException;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.player.inventory.PlayerInventory;
import fr.quatrevieux.araknemu.game.player.inventory.slot.InventorySlots;
import fr.quatrevieux.araknemu.network.game.GameSession;
import fr.quatrevieux.araknemu.network.game.in.object.ObjectMoveRequest;
import fr.quatrevieux.araknemu.network.game.out.basic.Noop;
import fr.quatrevieux.araknemu.network.game.out.object.AddItemError;
import org.checkerframework.common.value.qual.IntRange;

import java.util.Optional;

/**
 * Move an object from the repository
 */
public final class MoveObject extends AbstractPlayingPacketHandler<ObjectMoveRequest> {
    @Override
    public void handle(GameSession session, GamePlayer player, ObjectMoveRequest packet) throws Exception {
        final PlayerInventory inventory = player.inventory();
        final @IntRange(from = -1, to = InventorySlots.SLOT_MAX) int position = packet.position();

        try {
            final InventoryEntry entry = inventory.get(packet.id());

            if (position != ItemEntry.DEFAULT_POSITION && position != entry.position()) {
                final Optional<InventoryEntry> current = inventory.bySlot(position);

                if (current.isPresent()) {
                    if (packet.quantity() > entry.quantity()) {
                        throw new InventoryException("Invalid quantity given");
                    }

                    // Check before unequip : a refused item must not remove the current one
                    inventory.checkReplace(entry.item(), packet.quantity(), position);
                    current.get().unequip();
                }
            }

            entry.move(position, packet.quantity());
        } catch (BadLevelException e) {
            session.send(new AddItemError(AddItemError.Error.TOO_LOW_LEVEL));
        } catch (AlreadyEquippedException e) {
            session.send(new AddItemError(AddItemError.Error.ALREADY_EQUIPED));
        } catch (InventoryException e) {
            session.send(new Noop()); // The client waits for an answer
        }
    }

    @Override
    public Class<ObjectMoveRequest> packet() {
        return ObjectMoveRequest.class;
    }
}
