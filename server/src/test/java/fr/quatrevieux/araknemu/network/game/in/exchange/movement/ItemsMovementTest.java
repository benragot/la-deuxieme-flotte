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

package fr.quatrevieux.araknemu.network.game.in.exchange.movement;

import fr.quatrevieux.araknemu.core.network.parser.ParsePacketException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

class ItemsMovementTest {
    private ItemsMovement.Parser parser;

    @BeforeEach
    void setUp() {
        parser = new ItemsMovement.Parser();
    }

    @Test
    void add() {
        ItemsMovement.Movement packet = parser.parse("+12|3").movements().get(0);

        assertEquals(12, packet.id());
        assertEquals(3, packet.quantity());
        assertEquals(0, packet.price());
    }

    @Test
    void remove() {
        ItemsMovement.Movement packet = parser.parse("-12|3").movements().get(0);

        assertEquals(12, packet.id());
        assertEquals(-3, packet.quantity());
        assertEquals(0, packet.price());
    }

    @Test
    void withPrice() {
        ItemsMovement.Movement packet = parser.parse("+12|1|5").movements().get(0);

        assertEquals(12, packet.id());
        assertEquals(1, packet.quantity());
        assertEquals(5, packet.price());
    }

    @Test
    void several() {
        List<ItemsMovement.Movement> movements = parser.parse("+12|3-15|1+18|2|50").movements();

        assertEquals(3, movements.size());
        assertEquals(12, movements.get(0).id());
        assertEquals(3, movements.get(0).quantity());
        assertEquals(15, movements.get(1).id());
        assertEquals(-1, movements.get(1).quantity());
        assertEquals(18, movements.get(2).id());
        assertEquals(2, movements.get(2).quantity());
        assertEquals(50, movements.get(2).price());
    }

    @Test
    void invalid() {
        assertThrows(ParsePacketException.class, () -> parser.parse("+12|3+"));
        assertThrows(ParsePacketException.class, () -> parser.parse("+12|-3"));
        assertThrows(ParsePacketException.class, () -> parser.parse("invalid"));
        assertThrows(ParsePacketException.class, () -> parser.parse(""));
    }
}
