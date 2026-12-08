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

package fr.quatrevieux.araknemu.game.fight.castable.closeCombat;

import fr.quatrevieux.araknemu.data.value.EffectArea;
import fr.quatrevieux.araknemu.game.fight.Fight;
import fr.quatrevieux.araknemu.game.fight.FightBaseCase;
import fr.quatrevieux.araknemu.game.fight.castable.FightCastScope;
import fr.quatrevieux.araknemu.game.fight.castable.effect.EffectsHandler;
import fr.quatrevieux.araknemu.game.fight.castable.effect.EffectsUtils;
import fr.quatrevieux.araknemu.game.fight.fighter.Fighter;
import fr.quatrevieux.araknemu.game.fight.module.CommonEffectsModule;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.type.Weapon;
import fr.quatrevieux.araknemu.game.spell.Spell;
import fr.quatrevieux.araknemu.game.spell.SpellConstraints;
import fr.quatrevieux.araknemu.game.spell.effect.SpellEffect;
import fr.quatrevieux.araknemu.game.spell.effect.area.CircleArea;
import fr.quatrevieux.araknemu.game.spell.effect.target.SpellEffectTarget;
import org.apache.logging.log4j.Logger;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.mockito.Mockito;

import java.util.Collections;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Mod fight.weapon.areaAttenuation : weapons deal 100 % damage on every cell of their area, spells stay degressive
 */
class WeaponAreaAttenuationTest extends FightBaseCase {
    private static final int STAFF = 138;   // Bâton de Boisaille : type 4, area Tb (3 cells)
    private static final int HAMMER = 2416; // Marteau du Bouftou : type 7, area Xb (4 cells, caster excluded)

    private Fight fight;
    private Fighter caster;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates().pushItemSets();
    }

    /**
     * Caster on 152, target cell 166 (adjacent). Enemies on every cell around the target.
     */
    private void startFight(boolean weaponAttenuation) throws Exception {
        fight = fightBuilder()
            .addSelf(fb -> fb.cell(152))
            .addEnemy(fb -> fb.cell(166)) // center
            .addEnemy(fb -> fb.cell(151)) // side (T / X)
            .addEnemy(fb -> fb.cell(181)) // side (T / X)
            .addEnemy(fb -> fb.cell(180)) // behind the target (X only)
            .addEnemy(fb -> fb.cell(167)) // out of area
            .build(true)
        ;

        fight.nextState();
        caster = fight.map().get(152).fighter();

        new CommonEffectsModule(fight, weaponAttenuation).effects(handler = new EffectsHandler(fight, Mockito.mock(Logger.class)));
        requestStack.clear();
    }

    private EffectsHandler handler;

    private void hitWithWeapon(int weaponId) throws Exception {
        Weapon weapon = (Weapon) container.get(ItemService.class).create(weaponId);
        CastableWeapon castable = new CastableWeapon(100, weapon);

        handler.apply(FightCastScope.simple(castable, caster, fight.map().get(166), castable.effects()));
    }

    private int damage(int cell) {
        Fighter fighter = fight.map().get(cell).fighter();

        return fighter.life().max() - fighter.life().current();
    }

    @Test
    void staffWithoutAttenuationShouldHitThreeCellsAtFullDamage() throws Exception {
        startFight(false);
        hitWithWeapon(STAFF);

        int center = damage(166);

        assertBetween(3, 7, center);
        assertEquals(center, damage(151));
        assertEquals(center, damage(181));
        assertEquals(0, damage(180));
        assertEquals(0, damage(167));
        assertEquals(0, damage(152));
    }

    @Test
    void hammerWithoutAttenuationShouldHitFourCellsAtFullDamage() throws Exception {
        startFight(false);
        hitWithWeapon(HAMMER);

        int center = damage(166);

        assertTrue(center > 0);
        assertEquals(center, damage(151));
        assertEquals(center, damage(181));
        assertEquals(center, damage(180));
        assertEquals(0, damage(167));
        assertEquals(0, damage(152));
    }

    @Test
    void staffWithAttenuationShouldStayDegressive() throws Exception {
        startFight(true);
        hitWithWeapon(STAFF);

        int center = damage(166);

        assertBetween(3, 7, center);
        assertTrue(damage(151) < center);
        assertTrue(damage(181) < center);
        assertEquals(damage(151), damage(181));
    }

    @Test
    void hammerWithAttenuationShouldStayDegressive() throws Exception {
        startFight(true);
        hitWithWeapon(HAMMER);

        int center = damage(166);

        assertTrue(damage(151) < center);
        assertTrue(damage(181) < center);
        assertTrue(damage(180) < center);
    }

    @Test
    void areaSpellShouldStayDegressiveWhenWeaponAttenuationIsDisabled() throws Exception {
        startFight(false);

        SpellEffect effect = Mockito.mock(SpellEffect.class);
        Spell spell = Mockito.mock(Spell.class);
        SpellConstraints constraints = Mockito.mock(SpellConstraints.class);

        Mockito.when(effect.effect()).thenReturn(100);
        Mockito.when(effect.min()).thenReturn(20);
        Mockito.when(effect.area()).thenReturn(new CircleArea(new EffectArea(EffectArea.Type.CIRCLE, 1)));
        Mockito.when(effect.target()).thenReturn(SpellEffectTarget.DEFAULT);
        Mockito.when(spell.constraints()).thenReturn(constraints);
        Mockito.when(constraints.freeCell()).thenReturn(false);

        handler.apply(FightCastScope.simple(spell, caster, fight.map().get(166), Collections.singletonList(effect)));

        int center = damage(166);
        int side = EffectsUtils.applyDistanceAttenuation(center, 1);

        assertTrue(center > 0);
        assertTrue(side < center);
        assertEquals(side, damage(151));
        assertEquals(side, damage(181));
        assertEquals(side, damage(180));
        assertEquals(side, damage(152));
        assertEquals(0, damage(167));
    }
}
