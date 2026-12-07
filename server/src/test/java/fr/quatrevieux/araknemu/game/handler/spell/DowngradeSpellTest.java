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

package fr.quatrevieux.araknemu.game.handler.spell;

import fr.quatrevieux.araknemu.core.network.exception.ErrorPacket;
import fr.quatrevieux.araknemu.data.living.entity.player.Player;
import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.player.spell.SpellBookEntry;
import fr.quatrevieux.araknemu.network.game.in.spell.SpellDowngrade;
import fr.quatrevieux.araknemu.network.game.out.account.Stats;
import fr.quatrevieux.araknemu.network.game.out.spell.SpellUpgradeError;
import fr.quatrevieux.araknemu.network.game.out.spell.UpdateSpell;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.fail;

class DowngradeSpellTest extends FightBaseCase {
    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        gamePlayer(true);

        requestStack.clear();
    }

    private void assertRefused(DowngradeSpell handler, int spellId) throws Exception {
        try {
            handler.handle(session, new SpellDowngrade(spellId));

            fail("ErrorPacket should be thrown");
        } catch (ErrorPacket e) {
            assertInstanceOf(SpellUpgradeError.class, e.packet());
        }
    }

    @Test
    void disabled() throws Exception {
        this.<Player>readField(gamePlayer(), "entity").setSpellPoints(5);
        new UpgradeSpell().handle(session, new fr.quatrevieux.araknemu.network.game.in.spell.SpellUpgrade(3));
        requestStack.clear();

        assertRefused(new DowngradeSpell(false), 3);

        assertEquals(2, gamePlayer().properties().spells().entry(3).spell().level());
        assertEquals(4, gamePlayer().properties().spells().upgradePoints());
    }

    @Test
    void spellNotFound() throws Exception {
        assertRefused(new DowngradeSpell(true), 99999);
    }

    @Test
    void minimumLevel() throws Exception {
        assertRefused(new DowngradeSpell(true), 3);
        assertEquals(1, gamePlayer().properties().spells().entry(3).spell().level());
    }

    @Test
    void success() throws Exception {
        this.<Player>readField(gamePlayer(), "entity").setSpellPoints(5);
        new UpgradeSpell().handle(session, new fr.quatrevieux.araknemu.network.game.in.spell.SpellUpgrade(3));
        requestStack.clear();

        new DowngradeSpell(true).handle(session, new SpellDowngrade(3));

        SpellBookEntry entry = gamePlayer().properties().spells().entry(3);
        assertEquals(1, entry.spell().level());
        assertEquals(5, gamePlayer().properties().spells().upgradePoints());

        requestStack.assertAll(
            new UpdateSpell(entry),
            new Stats(gamePlayer().properties())
        );

        assertEquals(5, dataSet.refresh(new Player(1)).spellPoints());
        assertEquals(1, dataSet.refresh(entry.entity()).level());
    }
}
