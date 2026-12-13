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
 * Copyright (c) 2017-2020 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game.item.effect.use;

import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.interaction.action.environment.LaunchFirework;
import fr.quatrevieux.araknemu.game.exploration.map.ExplorationMapService;
import fr.quatrevieux.araknemu.game.item.effect.UseEffect;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

class TeleportEffectTest extends GameBaseCase {
    private TeleportEffect handler;
    private UseEffect effect;
    private ExplorationPlayer player;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushMaps().pushSubAreas().pushAreas();
        player = explorationPlayer();
        handler = new TeleportEffect(() -> container.get(ExplorationMapService.class));
        effect = new UseEffect(handler, Effect.TELEPORT_TO_MAP, new int[] {10340, 123, 0});
    }

    @Test
    void apply() {
        assertTrue(handler.check(effect, player));
        handler.apply(effect, player);

        assertEquals(10340, player.map().id());
        assertEquals(123, player.cell().id());
    }

    @Test
    void checkBusy() {
        player.interactions().push(new LaunchFirework(player, 150, 2900, 1));

        assertFalse(handler.check(effect, player));
    }

    @Test
    void checkTarget() {
        assertFalse(handler.checkTarget(effect, player, player, player.map().get(150)));
    }
}
