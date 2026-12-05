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
 * Copyright (c) 2017-2024 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.fight.ai.factory;

import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.fight.ai.AI;
import fr.quatrevieux.araknemu.game.fight.ai.FighterAI;
import fr.quatrevieux.araknemu.game.fight.ai.action.ActionGenerator;
import fr.quatrevieux.araknemu.game.fight.ai.action.Heal;
import fr.quatrevieux.araknemu.game.fight.ai.action.logic.ConditionalGenerator;
import fr.quatrevieux.araknemu.game.fight.ai.action.logic.GeneratorAggregate;
import fr.quatrevieux.araknemu.game.fight.ai.action.logic.NullGenerator;
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.ScriptingAiLoader;
import fr.quatrevieux.araknemu.game.fight.fighter.ActiveFighter;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.lang.reflect.Field;
import java.nio.file.Paths;
import java.util.Collections;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Load the real "La Deuxième Flotte" AI scripts (server/scripts/ai) and build each of them
 */
class FlotteAiScriptsTest extends FightBaseCase {
    private AggregateAiFactory<ActiveFighter> factory;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        factory = new AggregateAiFactory<>(Collections.singleton(
            new ScriptingAiLoader<>(Paths.get("scripts/ai"), container.instantiator(), Mockito.mock(Logger.class), false)
        ), f -> null);

        createFight(true).nextState();
    }

    @Test
    void allFlotteAiCanBeCreatedTwiceWithSamePipeline() throws Exception {
        for (String name : new String[] {
            "FERHEALER", "FERKITER", "FERRUSHER", "FERTANK", "FERPUSHER", "FERYVON", "SELDUC", "CLOFULGENCE",
            "BASTHIBAULT", "CALROGNARD", "CANAMIRAL", "BANGODEFROY", "OEIALDERIC", "OEITRICHEUR",
        }) {
            AI first = factory.create(player.fighter(), name).orElseThrow(() -> new AssertionError("Missing AI " + name));
            AI second = factory.create(player.fighter(), name).orElseThrow(() -> new AssertionError("Missing AI " + name));

            ActionGenerator g1 = generator(first);
            ActionGenerator g2 = generator(second);

            assertFalse(g1 instanceof NullGenerator, name + " is empty");
            assertEquals(describe(g1), describe(g2), name);
        }
    }

    @Test
    void healerStructure() throws Exception {
        ActionGenerator root = generator(factory.create(player.fighter(), "FERHEALER").get());

        // [IF(heal), IF(allies present ? IF(adjacent ...) : ...)]
        assertTrue(root instanceof GeneratorAggregate);
        ActionGenerator[] top = (ActionGenerator[]) field(GeneratorAggregate.class, "generators", root);
        assertEquals(2, top.length);

        ConditionalGenerator healIf = (ConditionalGenerator) top[0];
        assertTrue(field(ConditionalGenerator.class, "success", healIf) instanceof Heal);
        assertTrue(field(ConditionalGenerator.class, "otherwise", healIf) instanceof NullGenerator);

        ConditionalGenerator alliesIf = (ConditionalGenerator) top[1];

        // Allies present: nested conditional on adjacent enemies
        ConditionalGenerator adjacentIf = (ConditionalGenerator) field(ConditionalGenerator.class, "success", alliesIf);
        assertEquals("[Attack, MoveFarEnemies]", describe((ActionGenerator) field(ConditionalGenerator.class, "success", adjacentIf)));
        assertEquals("[MoveToAttack, Attack, MoveFarEnemies]", describe((ActionGenerator) field(ConditionalGenerator.class, "otherwise", adjacentIf)));

        // Alone: attack and approach, never flee
        assertEquals("[MoveToAttack, Attack, MoveNearEnemy]", describe((ActionGenerator) field(ConditionalGenerator.class, "otherwise", alliesIf)));
    }

    private String describe(ActionGenerator generator) throws Exception {
        if (generator instanceof GeneratorAggregate) {
            StringBuilder sb = new StringBuilder("[");

            for (ActionGenerator g : (ActionGenerator[]) field(GeneratorAggregate.class, "generators", generator)) {
                if (sb.length() > 1) {
                    sb.append(", ");
                }

                sb.append(describe(g));
            }

            return sb.append("]").toString();
        }

        if (generator instanceof ConditionalGenerator) {
            return "IF(" + describe((ActionGenerator) field(ConditionalGenerator.class, "success", generator))
                + " ELSE " + describe((ActionGenerator) field(ConditionalGenerator.class, "otherwise", generator)) + ")";
        }

        return generator.getClass().getSimpleName();
    }

    private ActionGenerator generator(AI ai) throws Exception {
        return (ActionGenerator) field(FighterAI.class, "generator", ai);
    }

    private Object field(Class<?> type, String name, Object instance) throws Exception {
        Field field = type.getDeclaredField(name);
        field.setAccessible(true);

        return field.get(instance);
    }
}
