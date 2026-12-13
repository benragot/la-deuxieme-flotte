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

package fr.quatrevieux.araknemu.game.item;

import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTemplateRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTypeRepository;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.item.effect.CharacteristicEffect;
import fr.quatrevieux.araknemu.game.item.effect.ItemEffect;
import fr.quatrevieux.araknemu.game.item.effect.SpecialEffect;
import fr.quatrevieux.araknemu.game.item.effect.WeaponEffect;
import fr.quatrevieux.araknemu.game.item.type.Weapon;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

class RadiantItemFactoryTest extends GameBaseCase {
    private RadiantItemFactory factory;
    private ItemService service;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();

        dataSet.pushItemTemplates();
        dataSet.pushItemSets();

        service = container.get(ItemService.class);
        factory = new RadiantItemFactory(service, container.get(ItemTemplateRepository.class), container.get(ItemTypeRepository.class));
    }

    @Test
    void singleBonus() {
        final Item item = factory.create(39); // +2 intelligence

        assertTrue(RadiantItemFactory.isRadiant(item));
        assertEquals(3, characteristic(item, Characteristic.INTELLIGENCE));
    }

    @Test
    void severalBonusesAreMultipliedByOneAndHalfRoundedUp() {
        final Item item = factory.create(2411); // 1-40 intelligence, 1-40 strength

        assertEquals(60, characteristic(item, Characteristic.INTELLIGENCE));
        assertEquals(60, characteristic(item, Characteristic.STRENGTH));
    }

    @Test
    void roundUp() {
        final ItemTemplate template = push(1, 9301, effect(Effect.ADD_STRENGTH, 5), effect(Effect.ADD_AGILITY, 1));
        final Item item = factory.create(template);

        assertEquals(8, characteristic(item, Characteristic.STRENGTH)); // 7.5
        assertEquals(2, characteristic(item, Characteristic.AGILITY)); // 1.5
    }

    @Test
    void oneActionPointOrCriticalHitBecomesTwo() {
        final Item item = factory.create(push(1, 9310, effect(Effect.ADD_ACTION_POINTS, 1), effect(Effect.ADD_CRITICAL_HIT, 1)));

        assertEquals(2, characteristic(item, Characteristic.ACTION_POINT));
        assertEquals(2, characteristic(item, Characteristic.CRITICAL_BONUS));
        assertEquals(2, characteristic(factory.create(push(1, 9311, effect(Effect.ADD_ACTION_POINTS, 1))), Characteristic.ACTION_POINT));
        assertEquals(2, characteristic(factory.create(push(1, 9312, effect(Effect.ADD_CRITICAL_HIT, 1))), Characteristic.CRITICAL_BONUS));
    }

    @Test
    void dofus() {
        assertEquals(30, characteristic(factory.create(push(23, 9320, effect(Effect.ADD_CRITICAL_HIT, 20))), Characteristic.CRITICAL_BONUS)); // Turquoise
        assertEquals(150, characteristic(factory.create(push(23, 9321, effect(Effect.ADD_VITALITY, 100))), Characteristic.VITALITY)); // Emeraude
        assertEquals(2, characteristic(factory.create(push(23, 9322, effect(Effect.ADD_ACTION_POINTS, 1))), Characteristic.ACTION_POINT)); // Ocre
        assertEquals(2, characteristic(factory.create(push(23, 9323, effect(Effect.ADD_MOVEMENT_POINTS, 1))), Characteristic.MOVEMENT_POINT)); // Vulbis
    }

    @Test
    void specialBonuses() {
        final Item item = factory.create(2414); // 300 initiative, 48 vitality

        assertEquals(72, characteristic(item, Characteristic.VITALITY));
        assertEquals(450, special(item, Effect.ADD_INITIATIVE));
    }

    @Test
    void prospectionAndPods() {
        final ItemTemplate template = push(10, 9302, effect(Effect.ADD_DISCERNMENT, 10), effect(Effect.ADD_PODS, 101));
        final Item item = factory.create(template);

        assertEquals(15, special(item, Effect.ADD_DISCERNMENT));
        assertEquals(152, special(item, Effect.ADD_PODS));
    }

    @Test
    void singleSpecialBonus() {
        final Item item = factory.create(push(10, 9303, effect(Effect.ADD_INITIATIVE, 10)));

        assertEquals(15, special(item, Effect.ADD_INITIATIVE));
    }

    @Test
    void negativeBonusesAreKept() {
        final ItemTemplate template = push(9, 9304, new ItemTemplateEffectEntry(Effect.ADD_STRENGTH, 10, 20, 0, "1d11+9"), new ItemTemplateEffectEntry(Effect.SUB_AGILITY, 3, 5, 0, "1d3+2"));
        final Item item = factory.create(template);

        assertEquals(30, characteristic(item, Characteristic.STRENGTH));
        assertEquals(-3, boost(item, Characteristic.AGILITY));
    }

    @Test
    void weaponDamageAreBoosted() {
        final Item item = factory.create(2416); // damage 4-8 earth and fire, +1 summons

        final List<WeaponEffect> damages = ((Weapon) item).weaponEffects();

        assertEquals(2, damages.size());
        assertEquals(6, damages.get(0).min());
        assertEquals(12, damages.get(0).max());
        assertEquals(6, damages.get(1).min());
        assertEquals(12, damages.get(1).max());
        assertEquals(2, characteristic(item, Characteristic.MAX_SUMMONED_CREATURES));
    }

    @Test
    void weaponWithoutBonus() {
        final Item item = factory.create(40);

        assertTrue(RadiantItemFactory.isRadiant(item));
        assertEquals(2, ((Weapon) item).weaponEffects().get(0).min()); // 1 -> 1.5
        assertEquals(11, ((Weapon) item).weaponEffects().get(0).max()); // 7 -> 10.5
    }

    @Test
    void notRadiantByDefault() {
        assertFalse(RadiantItemFactory.isRadiant(service.create(2411, true)));
    }

    @Test
    void radiantOfRadiantIsSame() {
        final Item item = factory.create(2411);

        assertSame(item, factory.radiant(item));
    }

    @Test
    void shouldSurviveSerialization() {
        for (int id : new int[] {39, 40, 2411, 2414, 2416, 2419, 2422, 2428, 694}) {
            final Item item = factory.create(id);
            final List<ItemTemplateEffectEntry> entries = item.effects().stream().map(ItemEffect::toTemplate).collect(Collectors.toList());
            final Item reloaded = service.retrieve(id, entries);

            assertEquals(item.effects(), reloaded.effects(), "item " + id);
            assertEquals(item, reloaded, "item " + id);
            assertTrue(RadiantItemFactory.isRadiant(reloaded), "item " + id);
        }
    }

    @Test
    void radiantItemsDoNotStackWithNormalItems() {
        assertFalse(service.create(2411, true).equals(factory.create(2411)));
    }

    @Test
    void eligible() {
        assertTrue(factory.eligible(2411));
        assertTrue(factory.eligible(40));
        assertTrue(factory.eligible(694)); // Dofus
        assertFalse(factory.eligible(284)); // Resource
        assertTrue(factory.eligible(service.create(2411)));
        assertFalse(factory.eligible(service.create(284)));
    }

    @Test
    void multiply() {
        assertEquals(0, RadiantItemFactory.multiply(0));
        assertEquals(2, RadiantItemFactory.multiply(1));
        assertEquals(3, RadiantItemFactory.multiply(2));
        assertEquals(5, RadiantItemFactory.multiply(3));
        assertEquals(150, RadiantItemFactory.multiply(100));
    }

    private ItemTemplateEffectEntry effect(Effect effect, int value) {
        return new ItemTemplateEffectEntry(effect, value, 0, 0, "0d0+" + value);
    }

    private ItemTemplate push(int type, int id, ItemTemplateEffectEntry... effects) {
        try {
            return dataSet.pushItemTemplate(new ItemTemplate(id, type, "Test " + id, 10, new ArrayList<>(Arrays.asList(effects)), 1, "", 0, "", 1));
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    private int boost(Item item, Characteristic characteristic) {
        return item.effects().stream()
            .filter(e -> e instanceof CharacteristicEffect)
            .map(e -> (CharacteristicEffect) e)
            .filter(e -> e.characteristic() == characteristic)
            .mapToInt(CharacteristicEffect::boost)
            .sum()
        ;
    }

    private int characteristic(Item item, Characteristic characteristic) {
        return boost(item, characteristic);
    }

    private int special(Item item, Effect effect) {
        return item.specials().stream()
            .filter(e -> e.effect() == effect)
            .mapToInt((SpecialEffect e) -> e.arguments()[0])
            .sum()
        ;
    }
}
