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

package fr.quatrevieux.araknemu.game.item.factory;

import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemType;
import fr.quatrevieux.araknemu.game.item.GameItemSet;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.SuperType;
import fr.quatrevieux.araknemu.game.item.effect.CharacteristicEffect;
import fr.quatrevieux.araknemu.game.item.effect.SpecialEffect;
import fr.quatrevieux.araknemu.game.item.effect.UseEffect;
import fr.quatrevieux.araknemu.game.item.effect.mapping.EffectMapper;
import fr.quatrevieux.araknemu.game.item.type.FruitItem;
import fr.quatrevieux.araknemu.game.item.type.UsableItem;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.List;
import java.util.function.IntSupplier;

/**
 * Factory for usable items.
 */
public final class UsableFactory implements ItemFactory {
    private final EffectMapper<UseEffect> useEffectEffectMapper;
    private final EffectMapper<SpecialEffect> specialEffectEffectMapper;

    private final @Nullable EffectMapper<CharacteristicEffect> characteristicEffectMapper;
    private final IntSupplier fruitItemType;

    public UsableFactory(EffectMapper<UseEffect> useEffectEffectMapper, EffectMapper<SpecialEffect> specialEffectEffectMapper) {
        this(useEffectEffectMapper, specialEffectEffectMapper, null, 0);
    }

    /**
     * @param characteristicEffectMapper Mapper of the characteristics of fruits
     * @param fruitItemType Item type of the fruits (mod La Deuxième Flotte, {@link FruitItem}). 0 to disable
     */
    public UsableFactory(EffectMapper<UseEffect> useEffectEffectMapper, EffectMapper<SpecialEffect> specialEffectEffectMapper, @Nullable EffectMapper<CharacteristicEffect> characteristicEffectMapper, int fruitItemType) {
        this(useEffectEffectMapper, specialEffectEffectMapper, characteristicEffectMapper, () -> fruitItemType);
    }

    /**
     * @param fruitItemType Item type of the fruits, read at each item creation (configuration value)
     */
    public UsableFactory(EffectMapper<UseEffect> useEffectEffectMapper, EffectMapper<SpecialEffect> specialEffectEffectMapper, @Nullable EffectMapper<CharacteristicEffect> characteristicEffectMapper, IntSupplier fruitItemType) {
        this.useEffectEffectMapper = useEffectEffectMapper;
        this.specialEffectEffectMapper = specialEffectEffectMapper;
        this.characteristicEffectMapper = characteristicEffectMapper;
        this.fruitItemType = fruitItemType;
    }

    @Override
    public Item create(ItemTemplate template, ItemType type, @Nullable GameItemSet set, boolean maximize) {
        final EffectMapper<CharacteristicEffect> fruitMapper = fruitMapper(type);

        if (fruitMapper != null) {
            return new FruitItem(template, type, fruitMapper.create(template.effects(), maximize), specialEffectEffectMapper.create(template.effects(), maximize));
        }

        return create(template, type, template.effects());
    }

    @Override
    public Item retrieve(ItemTemplate template, ItemType type, @Nullable GameItemSet set, List<ItemTemplateEffectEntry> effects) {
        final EffectMapper<CharacteristicEffect> fruitMapper = fruitMapper(type);

        if (fruitMapper != null) {
            return new FruitItem(template, type, fruitMapper.create(effects, false), specialEffectEffectMapper.create(effects, false));
        }

        return create(template, type, effects);
    }

    @Override
    public SuperType type() {
        return SuperType.USABLE;
    }

    private @Nullable EffectMapper<CharacteristicEffect> fruitMapper(ItemType type) {
        final int fruitType = fruitItemType.getAsInt();

        return fruitType > 0 && type.id() == fruitType ? characteristicEffectMapper : null;
    }

    private Item create(ItemTemplate template, ItemType type, List<ItemTemplateEffectEntry> effects) {
        return new UsableItem(
            template,
            type,
            useEffectEffectMapper.create(effects),
            specialEffectEffectMapper.create(effects, true)
        );
    }
}
