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
 * Copyright (c) 2017-2026 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.network.game.in.basic;

import fr.quatrevieux.araknemu.core.network.parser.Packet;
import fr.quatrevieux.araknemu.core.network.parser.PacketTokenizer;
import fr.quatrevieux.araknemu.core.network.parser.ParsePacketException;
import fr.quatrevieux.araknemu.core.network.parser.SinglePacketParser;
import fr.quatrevieux.araknemu.data.value.Geolocation;
import org.checkerframework.common.value.qual.MinLen;

/**
 * Ask for the next walk of a travel to a world map position (mod La Deuxième Flotte)
 * Not sent by the original client : added by the client mod MOD_TRAVEL, once per crossed map
 *
 * Format: BaG[x],[y],[superarea]
 */
public final class AskTravel implements Packet {
    private final Geolocation geolocation;
    private final int superarea;

    public AskTravel(Geolocation geolocation, int superarea) {
        this.geolocation = geolocation;
        this.superarea = superarea;
    }

    public Geolocation geolocation() {
        return geolocation;
    }

    /**
     * The super area shown by the world map : the same position exists on several ones
     */
    public int superarea() {
        return superarea;
    }

    public static final class Parser implements SinglePacketParser<AskTravel> {
        @Override
        public AskTravel parse(String input) throws ParsePacketException {
            final PacketTokenizer tokenizer = tokenize(input, ',');

            return new AskTravel(new Geolocation(tokenizer.nextInt(), tokenizer.nextInt()), tokenizer.nextInt());
        }

        @Override
        public @MinLen(2) String code() {
            return "BaG";
        }
    }
}
