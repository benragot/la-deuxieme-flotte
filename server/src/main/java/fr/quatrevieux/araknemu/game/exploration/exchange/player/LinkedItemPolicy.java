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

import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.SuperType;

/**
 * Rule for items bound to the account, which cannot be exchanged between players (mod TemporiX)
 *
 * The rule only applies to player to player exchanges : bank and NPC sales are not concerned.
 */
public final class LinkedItemPolicy {
    private static final LinkedItemPolicy NONE = new LinkedItemPolicy(false, 0);

    private final boolean dofusLinked;
    private final int linkedItemId;

    /**
     * @param dofusLinked Are Dofus (super type DOFUS) linked to the account
     * @param linkedItemId Id of an additional linked item template (the Infinity Shield). 0 for none
     */
    public LinkedItemPolicy(boolean dofusLinked, int linkedItemId) {
        this.dofusLinked = dofusLinked;
        this.linkedItemId = linkedItemId;
    }

    /**
     * Policy which accepts all items
     */
    public static LinkedItemPolicy none() {
        return NONE;
    }

    /**
     * Is the item linked to the account, so cannot be exchanged with another player ?
     */
    public boolean linked(Item item) {
        if (dofusLinked && item.type().superType() == SuperType.DOFUS) {
            return true;
        }

        return linkedItemId != 0 && item.template().id() == linkedItemId;
    }
}
