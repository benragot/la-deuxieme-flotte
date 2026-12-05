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

package fr.quatrevieux.araknemu.game.item.type;

import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemType;
import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;
import fr.quatrevieux.araknemu.game.item.GameItemSet;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.effect.CharacteristicEffect;
import fr.quatrevieux.araknemu.game.item.effect.ItemEffect;
import fr.quatrevieux.araknemu.game.item.effect.SpecialEffect;
import fr.quatrevieux.araknemu.game.item.effect.special.NullEffectHandler;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.DefaultCharacteristics;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.MutableCharacteristics;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.stream.Collectors;

/**
 * Fruit d'Écho (mod La Deuxième Flotte) : consumable item which gives a permanent bonus when eaten.
 * Eating another fruit replaces the previous bonus.
 *
 * The bonus is made of the rolled characteristics of the item, its special effects (ex: initiative), and of
 * an optional attack element (all spell damage of the eater is converted to this element), declared on the
 * template with effect 700 (CHANGE_ATTACK_ELEMENT), the first parameter being the damage effect id of the
 * element (96 to 100). The element is shown to the client as effect 700 with the element name as text
 * (the text of effect 700 is given by the client mod MOD_FRUITS).
 */
public final class FruitItem implements Item {
    private final ItemTemplate template;
    private final ItemType type;
    private final List<CharacteristicEffect> characteristics;
    private final List<SpecialEffect> specials;
    private final @Nullable Element element;

    public FruitItem(ItemTemplate template, ItemType type, List<CharacteristicEffect> characteristics) {
        this(template, type, characteristics, Collections.emptyList());
    }

    /**
     * @param specials Special effects of the fruit. Effects without handler (ex: 700) are ignored
     */
    public FruitItem(ItemTemplate template, ItemType type, List<CharacteristicEffect> characteristics, List<SpecialEffect> specials) {
        this.template = template;
        this.type = type;
        this.characteristics = characteristics;
        this.specials = specials.stream()
            .filter(effect -> effect.effect() != Effect.CHANGE_ATTACK_ELEMENT)
            .collect(Collectors.toList())
        ;
        this.element = elementOf(template);
    }

    @Override
    public ItemTemplate template() {
        return template;
    }

    @Override
    public Optional<GameItemSet> set() {
        return Optional.empty();
    }

    @Override
    public List<? extends ItemEffect> effects() {
        final List<ItemEffect> effects = new ArrayList<>(characteristics);

        effects.addAll(specials);

        if (element != null) {
            effects.add(elementEffect(element));
        }

        return effects;
    }

    @Override
    public List<SpecialEffect> specials() {
        return specials;
    }

    @Override
    public ItemType type() {
        return type;
    }

    /**
     * The characteristics given by the fruit
     */
    public List<CharacteristicEffect> characteristics() {
        return characteristics;
    }

    /**
     * The attack element given by the fruit, or null if the fruit does not change the element
     */
    public @Nullable Element element() {
        return element;
    }

    /**
     * Compute the characteristics bonus of the fruit
     */
    public MutableCharacteristics bonus() {
        final MutableCharacteristics bonus = new DefaultCharacteristics();

        for (CharacteristicEffect effect : characteristics) {
            bonus.add(effect.characteristic(), effect.boost());
        }

        return bonus;
    }

    /**
     * Display effect of the element : effect 700, the damage effect id as first parameter, and the name of the element as text
     */
    public static SpecialEffect elementEffect(Element element) {
        return new SpecialEffect(NullEffectHandler.INSTANCE, Effect.CHANGE_ATTACK_ELEMENT, new int[] {damageEffectOf(element), 0, 0}, elementName(element));
    }

    /**
     * Get the direct damage effect id of an element (96 to 100)
     */
    public static int damageEffectOf(Element element) {
        switch (element) {
            case WATER: return 96;
            case EARTH: return 97;
            case AIR: return 98;
            case FIRE: return 99;
            default: return 100;
        }
    }

    /**
     * French name of the element, shown to the player
     */
    public static String elementName(Element element) {
        switch (element) {
            case WATER: return "Eau";
            case EARTH: return "Terre";
            case AIR: return "Air";
            case FIRE: return "Feu";
            default: return "Neutre";
        }
    }

    /**
     * Get the element declared by the template (effect 700, first parameter = damage effect id)
     */
    public static @Nullable Element elementOf(ItemTemplate template) {
        for (ItemTemplateEffectEntry entry : template.effects()) {
            if (entry.effect() == Effect.CHANGE_ATTACK_ELEMENT) {
                return elementOfDamageEffect(entry.min());
            }
        }

        return null;
    }

    /**
     * Get the element of a damage effect (96 to 100) or steal life effect (91 to 95)
     */
    public static @Nullable Element elementOfDamageEffect(int effectId) {
        switch (effectId) {
            case 96: case 91: return Element.WATER;
            case 97: case 92: return Element.EARTH;
            case 98: case 93: return Element.AIR;
            case 99: case 94: return Element.FIRE;
            case 100: case 95: return Element.NEUTRAL;
            default: return null;
        }
    }

    @Override
    public boolean equals(@Nullable Object obj) {
        if (this == obj) {
            return true;
        }

        if (obj == null || getClass() != obj.getClass()) {
            return false;
        }

        final FruitItem other = (FruitItem) obj;

        return template.equals(other.template) && characteristics.equals(other.characteristics) && specials.equals(other.specials);
    }

    @Override
    public int hashCode() {
        return Objects.hash(template, characteristics, specials);
    }

    @Override
    public String toString() {
        return "FruitItem{template=" + template.id() + ", characteristics=" + characteristics + ", specials=" + specials + ", element=" + element + "}";
    }
}
