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


package fr.quatrevieux.araknemu.network.game.out.exchange;

import fr.quatrevieux.araknemu.game.exploration.crusher.CrusherExchangeParty;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;

class CraftPacketsTest {
    @Test
    void craftCreated() {
        assertEquals("ECK3|8;181", new CraftCreated(8, 181).toString());
        assertEquals("ECK3|" + CrusherExchangeParty.WINDOW_SLOTS + ";181", new CraftCreated(CrusherExchangeParty.WINDOW_SLOTS, 181).toString());
    }

    @Test
    void craftResult() {
        assertEquals("EcK", new CraftResult().toString());
    }
}
