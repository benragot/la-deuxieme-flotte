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
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.game.GameDataSet;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShield;

import java.sql.SQLException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;

/**
 * Item templates used by the crusher and Infinity Shield tests
 */
public final class RuneTestData {
    public static final int SHIELD = 50001;

    private RuneTestData() {}

    /**
     * Push all the runes (type 78) and the Infinity Shield (type 82, template 50001)
     */
    public static void push(GameDataSet dataSet) throws SQLException {
        for (RuneTable.Rune rune : RuneTable.all()) {
            dataSet.pushItemTemplate(new ItemTemplate(
                rune.itemTemplateId(),
                78,
                "Rune " + rune.itemTemplateId(),
                10,
                rune.effect() == null
                    ? new ArrayList<>()
                    : new ArrayList<>(Collections.singletonList(new ItemTemplateEffectEntry(rune.effect(), rune.bonus(), 0, 0, "0d0+" + rune.bonus()))),
                1,
                "",
                0,
                "",
                1
            ));
        }

        dataSet.pushItemTemplate(new ItemTemplate(
            SHIELD,
            82,
            "Bouclier de l'Infini",
            1,
            new ArrayList<>(InfinityShield.effects(InfinityShield.State.START)),
            1,
            "",
            0,
            "",
            0
        ));
    }

    /**
     * Push an equipment template with the given effects
     */
    public static ItemTemplate equipment(GameDataSet dataSet, int id, int type, int level, ItemTemplateEffectEntry... effects) throws SQLException {
        return dataSet.pushItemTemplate(new ItemTemplate(id, type, "Test " + id, level, new ArrayList<>(Arrays.asList(effects)), 1, "", 0, "", 1));
    }

    public static ItemTemplateEffectEntry effect(Effect effect, int value) {
        return new ItemTemplateEffectEntry(effect, value, 0, 0, "0d0+" + value);
    }
}
