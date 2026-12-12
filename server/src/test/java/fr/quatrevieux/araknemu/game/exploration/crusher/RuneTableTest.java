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


package fr.quatrevieux.araknemu.game.exploration.crusher;

import fr.quatrevieux.araknemu.data.constant.Effect;
import org.junit.jupiter.api.Test;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class RuneTableTest {
    @Test
    void allRunes() {
        assertEquals(53, RuneTable.all().size());

        final Set<Integer> ids = new HashSet<>();

        for (RuneTable.Rune rune : RuneTable.all()) {
            assertTrue(ids.add(rune.itemTemplateId()), "duplicate " + rune.itemTemplateId());
            assertTrue(rune.bonus() > 0);
            assertTrue(rune.weight() > 0);
        }
    }

    @Test
    void byItem() {
        final RuneTable.Rune rune = RuneTable.byItem(1523);

        assertNotNull(rune);
        assertEquals(Effect.ADD_VITALITY, rune.effect());
        assertEquals(3, rune.bonus());
        assertEquals(75, rune.weight());

        assertNull(RuneTable.byItem(39));
        assertNull(RuneTable.byItem(0));
        assertNull(RuneTable.byItem(RuneTestData.SHIELD));
    }

    @Test
    void huntingRuneHasNoCharacteristic() {
        final RuneTable.Rune rune = RuneTable.byItem(10057);

        assertNotNull(rune);
        assertNull(rune.effect());
        assertEquals(500, rune.weight());
    }

    @Test
    void forEffectIsSortedBiggestFirst() {
        final List<RuneTable.Rune> runes = RuneTable.forEffect(Effect.ADD_VITALITY);

        assertEquals(3, runes.size());
        assertEquals(1554, runes.get(0).itemTemplateId()); // Ra Vi
        assertEquals(1548, runes.get(1).itemTemplateId()); // Pa Vi
        assertEquals(1523, runes.get(2).itemTemplateId()); // Vi

        assertEquals(1, RuneTable.forEffect(Effect.ADD_ACTION_POINTS).size());
        assertEquals(3, RuneTable.forEffect(Effect.ADD_PODS).size());
        assertEquals(3, RuneTable.forEffect(Effect.ADD_INITIATIVE).size());
        assertEquals(2, RuneTable.forEffect(Effect.ADD_DISCERNMENT).size());
    }

    @Test
    void forEffectUnknown() {
        assertTrue(RuneTable.forEffect(Effect.SUB_VITALITY).isEmpty());
        assertTrue(RuneTable.forEffect(Effect.ADD_CRITICAL_FAILURE).isEmpty());
        assertTrue(RuneTable.forEffect(Effect.INFLICT_DAMAGE_FIRE).isEmpty());
    }

    @Test
    void legacyDamageEffectIsTheSameAsDamage() {
        assertEquals(RuneTable.forEffect(Effect.ADD_DAMAGE2), RuneTable.forEffect(Effect.ADD_DAMAGE));
        assertEquals(1, RuneTable.forEffect(Effect.ADD_DAMAGE).size());
    }

    @Test
    void unitWeightsFollowTheStarLocoTable() {
        // Pa and Ra runes weigh the same by characteristic point as the base rune
        for (Effect effect : new Effect[] {Effect.ADD_STRENGTH, Effect.ADD_WISDOM, Effect.ADD_VITALITY, Effect.ADD_PODS, Effect.ADD_INITIATIVE, Effect.ADD_DISCERNMENT}) {
            final List<RuneTable.Rune> runes = RuneTable.forEffect(effect);
            final double unit = (double) runes.get(runes.size() - 1).weight() / runes.get(runes.size() - 1).bonus();

            for (RuneTable.Rune rune : runes) {
                assertEquals(unit, (double) rune.weight() / rune.bonus(), 1e-9, effect + " " + rune.itemTemplateId());
            }
        }
    }
}
