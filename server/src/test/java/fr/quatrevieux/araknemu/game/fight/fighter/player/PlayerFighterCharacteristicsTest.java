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

package fr.quatrevieux.araknemu.game.fight.fighter.player;

import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.fight.fighter.event.FighterCharacteristicChanged;
import fr.quatrevieux.araknemu.game.player.characteristic.PlayerCharacteristics;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.concurrent.atomic.AtomicReference;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertSame;

class PlayerFighterCharacteristicsTest extends FightBaseCase {
    private PlayerCharacteristics baseCharacteristics;
    private PlayerFighterCharacteristics fighterCharacteristics;
    private PlayerFighter fighter;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        createFight();

        baseCharacteristics = player.properties().characteristics();
        fighterCharacteristics = new PlayerFighterCharacteristics(baseCharacteristics, fighter = player.fighter());
    }

    @Test
    void initiative() {
        assertEquals(baseCharacteristics.initiative(), fighterCharacteristics.initiative());
    }

    @Test
    void get() {
        assertEquals(baseCharacteristics.get(Characteristic.ACTION_POINT), fighterCharacteristics.get(Characteristic.ACTION_POINT));
        assertEquals(baseCharacteristics.get(Characteristic.STRENGTH), fighterCharacteristics.get(Characteristic.STRENGTH));
    }

    @Test
    void getWithBuff() {
        fighterCharacteristics.alter(Characteristic.STRENGTH, 10);

        assertEquals(10 + baseCharacteristics.get(Characteristic.STRENGTH), fighterCharacteristics.get(Characteristic.STRENGTH));
    }

    @Test
    void delegates() {
        assertEquals(baseCharacteristics.base(), fighterCharacteristics.base());
        assertEquals(baseCharacteristics.stuff(), fighterCharacteristics.stuff());
        assertEquals(baseCharacteristics.feats(), fighterCharacteristics.feats());
        assertEquals(baseCharacteristics.boostPoints(), fighterCharacteristics.boostPoints());
        assertEquals(baseCharacteristics.pods(), fighterCharacteristics.pods());
    }

    @Test
    void alter() {
        AtomicReference<FighterCharacteristicChanged> ref = new AtomicReference<>();
        fighter.dispatcher().add(FighterCharacteristicChanged.class, ref::set);

        fighterCharacteristics.alter(Characteristic.STRENGTH, 10);
        assertEquals(10, fighterCharacteristics.boost().get(Characteristic.STRENGTH));

        assertEquals(Characteristic.STRENGTH, ref.get().characteristic());
        assertEquals(10, ref.get().value());

        fighterCharacteristics.alter(Characteristic.STRENGTH, -10);
        assertEquals(0, fighterCharacteristics.boost().get(Characteristic.STRENGTH));

        assertEquals(Characteristic.STRENGTH, ref.get().characteristic());
        assertEquals(-10, ref.get().value());
    }

    @Test
    void discernment() {
        assertEquals(100, fighterCharacteristics.discernment());

        fighterCharacteristics.alterDiscernment(50);
        assertEquals(150, fighterCharacteristics.discernment());

        fighterCharacteristics.alterDiscernment(-50);
        assertEquals(100, fighterCharacteristics.discernment());

        fighterCharacteristics.alterDiscernment(-20);
        assertEquals(80, fighterCharacteristics.discernment());

        fighterCharacteristics.alterDiscernment(-100);
        assertEquals(0, fighterCharacteristics.discernment());
    }

    @Test
    void initial() {
        assertSame(baseCharacteristics, fighterCharacteristics.initial());
    }

    @Test
    void percentResistanceCap() {
        PlayerFighterCharacteristics capped = new PlayerFighterCharacteristics(baseCharacteristics, fighter, 50);

        capped.alter(Characteristic.RESISTANCE_PERCENT_FIRE, 80);
        capped.alter(Characteristic.RESISTANCE_PERCENT_EARTH, 30);
        capped.alter(Characteristic.RESISTANCE_PERCENT_AIR, -40);
        capped.alter(Characteristic.RESISTANCE_FIRE, 90);

        assertEquals(50, capped.get(Characteristic.RESISTANCE_PERCENT_FIRE));
        assertEquals(30, capped.get(Characteristic.RESISTANCE_PERCENT_EARTH));
        assertEquals(-40, capped.get(Characteristic.RESISTANCE_PERCENT_AIR));
        assertEquals(90, capped.get(Characteristic.RESISTANCE_FIRE));

        // buff removal brings back below the cap
        capped.alter(Characteristic.RESISTANCE_PERCENT_FIRE, -50);
        assertEquals(30, capped.get(Characteristic.RESISTANCE_PERCENT_FIRE));
    }

    @Test
    void noCapByDefault() {
        fighterCharacteristics.alter(Characteristic.RESISTANCE_PERCENT_FIRE, 200);
        assertEquals(200, fighterCharacteristics.get(Characteristic.RESISTANCE_PERCENT_FIRE));
    }

    @Test
    void noLimitOnPointsRangeAndSummons() {
        PlayerFighterCharacteristics capped = new PlayerFighterCharacteristics(baseCharacteristics, fighter, 50);

        int ap = capped.get(Characteristic.ACTION_POINT);
        int mp = capped.get(Characteristic.MOVEMENT_POINT);
        int summons = capped.get(Characteristic.MAX_SUMMONED_CREATURES);

        capped.alter(Characteristic.ACTION_POINT, 20);
        capped.alter(Characteristic.MOVEMENT_POINT, 10);
        capped.alter(Characteristic.SIGHT_BOOST, 15);
        capped.alter(Characteristic.MAX_SUMMONED_CREATURES, 12);

        assertEquals(ap + 20, capped.get(Characteristic.ACTION_POINT));
        assertEquals(mp + 10, capped.get(Characteristic.MOVEMENT_POINT));
        assertEquals(15, capped.get(Characteristic.SIGHT_BOOST));
        assertEquals(summons + 12, capped.get(Characteristic.MAX_SUMMONED_CREATURES));
    }

    @Test
    void factoryAppliesCapOnlyToPlayers() throws Exception {
        PlayerFighter capped = new fr.quatrevieux.araknemu.game.fight.fighter.DefaultFighterFactory(
            new fr.quatrevieux.araknemu.core.event.DefaultListenerAggregate(), false, false, 40
        ).create(player);

        capped.characteristics().alter(Characteristic.RESISTANCE_PERCENT_WATER, 70);
        assertEquals(40, capped.characteristics().get(Characteristic.RESISTANCE_PERCENT_WATER));
    }
}
