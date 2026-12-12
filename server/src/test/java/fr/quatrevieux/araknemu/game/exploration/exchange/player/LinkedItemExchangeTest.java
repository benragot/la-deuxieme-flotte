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

package fr.quatrevieux.araknemu.game.exploration.exchange.player;

import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.network.game.out.chat.ServerMessage;
import fr.quatrevieux.araknemu.network.game.out.exchange.ExchangeLeaved;
import fr.quatrevieux.araknemu.network.game.out.exchange.movement.local.LocalExchangeObject;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

class LinkedItemExchangeTest extends GameBaseCase {
    private static final int DOFUS = 694;
    private static final int OTHER_ITEM = 2422;

    private ExplorationPlayer player;
    private ExplorationPlayer other;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates().pushItemSets();

        player = explorationPlayer();
        other = makeOtherExplorationPlayer();
    }

    private PlayerExchangeParty local(LinkedItemPolicy policy) {
        return PlayerExchangeParty.make(player, other, policy)[0];
    }

    private InventoryEntry add(int id) throws Exception {
        return player.inventory().add(container.get(ItemService.class).create(id));
    }

    @Test
    void dofusLinkedRefusesDofusWithMessage() throws Exception {
        PlayerExchangeParty party = local(new LinkedItemPolicy(true, 0));
        InventoryEntry dofus = add(DOFUS);

        requestStack.clear();
        party.item(dofus.id(), 1);

        requestStack.assertLast(new ServerMessage("Cet objet est lié à votre compte : il ne peut pas être échangé."));
        assertEquals(1, dofus.quantity());
    }

    @Test
    void refusedDofusDoesNotBlockExchange() throws Exception {
        PlayerExchangeParty[] parties = PlayerExchangeParty.make(player, other, new LinkedItemPolicy(true, 0));
        InventoryEntry dofus = add(DOFUS);
        InventoryEntry other_ = add(OTHER_ITEM);

        parties[0].start();
        parties[1].start();

        parties[0].item(dofus.id(), 1);
        parties[0].item(other_.id(), 1);
        requestStack.assertLast(new LocalExchangeObject(other_, 1));

        parties[0].toggleAccept();
        parties[1].toggleAccept();

        assertFalse(player.interactions().busy());
        assertEquals(1, this.other.inventory().stream().filter(e -> e.item().template().id() == OTHER_ITEM).count());
        assertEquals(0, this.other.inventory().stream().filter(e -> e.item().template().id() == DOFUS).count());
        assertEquals(1, player.inventory().stream().filter(e -> e.item().template().id() == DOFUS).count());
    }

    @Test
    void infinityShieldRefusedEvenIfDofusNotLinked() throws Exception {
        PlayerExchangeParty party = local(new LinkedItemPolicy(false, OTHER_ITEM));
        InventoryEntry shield = add(OTHER_ITEM);
        InventoryEntry dofus = add(DOFUS);

        requestStack.clear();
        party.item(shield.id(), 1);
        requestStack.assertLast(new ServerMessage("Cet objet est lié à votre compte : il ne peut pas être échangé."));

        requestStack.clear();
        party.item(dofus.id(), 1);
        requestStack.assertLast(new LocalExchangeObject(dofus, 1));
    }

    @Test
    void optionDisabledAcceptsDofus() throws Exception {
        PlayerExchangeParty party = local(new LinkedItemPolicy(false, 0));
        InventoryEntry dofus = add(DOFUS);

        party.item(dofus.id(), 1);
        requestStack.assertLast(new LocalExchangeObject(dofus, 1));
    }

    @Test
    void defaultMakeIsNeutral() throws Exception {
        PlayerExchangeParty party = PlayerExchangeParty.make(player, other)[0];
        InventoryEntry dofus = add(DOFUS);

        party.item(dofus.id(), 1);
        requestStack.assertLast(new LocalExchangeObject(dofus, 1));
    }

    @Test
    void cannotAddAfterAcceptance() throws Exception {
        PlayerExchangeParty[] parties = PlayerExchangeParty.make(player, other, new LinkedItemPolicy(true, 0));
        InventoryEntry dofus = add(DOFUS);

        parties[0].start();
        parties[1].start();
        parties[0].toggleAccept();
        parties[1].toggleAccept();

        assertThrows(IllegalStateException.class, () -> parties[0].item(dofus.id(), 1));
    }

    @Test
    void processorValidateDropsLinkedItems() throws Exception {
        PlayerExchangeStorage storage = new PlayerExchangeStorage(player);
        InventoryEntry dofus = add(DOFUS);
        storage.setItem(dofus, 1);

        assertFalse(new PlayerExchangePartyProcessor(player, storage, new LinkedItemPolicy(true, 0)).validate());
        assertTrue(storage.items().isEmpty());
    }

    @Test
    void policy() throws Exception {
        assertTrue(new LinkedItemPolicy(true, 0).linked(container.get(ItemService.class).create(DOFUS)));
        assertFalse(new LinkedItemPolicy(false, 0).linked(container.get(ItemService.class).create(DOFUS)));
        assertFalse(LinkedItemPolicy.none().linked(container.get(ItemService.class).create(DOFUS)));
        assertTrue(new LinkedItemPolicy(false, OTHER_ITEM).linked(container.get(ItemService.class).create(OTHER_ITEM)));
    }
}
