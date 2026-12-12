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

import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTemplateRepository;
import fr.quatrevieux.araknemu.data.world.repository.item.ItemTypeRepository;
import fr.quatrevieux.araknemu.game.fight.castable.effect.EffectsUtils;
import fr.quatrevieux.araknemu.game.item.effect.CharacteristicEffect;
import fr.quatrevieux.araknemu.game.item.effect.ItemEffect;
import fr.quatrevieux.araknemu.game.item.effect.SpecialEffect;
import fr.quatrevieux.araknemu.game.item.effect.WeaponEffect;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.List;
import java.util.Set;

/**
 * Create "radiant" items (mod TemporiX) : perfect rolls, then every positive bonus multiplied by 1.5 (rounded up)
 *
 * - A bonus is a positive characteristic, or an initiative, prospection or pods bonus. Negative bonuses keep their
 *   (maximized, i.e. least bad) value
 * - If the item has only one positive bonus, it is doubled instead (e.g. 1 AP -> 2 AP)
 * - Minimal and maximal damage of weapons are always multiplied by 1.5 (rounded up), and do not count as bonus
 * - The item receives the marker effect {@link Effect#RADIANT_ITEM}
 *
 * The radiant item is built from effects entries, so it is kept as is by the database, the exchange and the bank
 */
public final class RadiantItemFactory {
    private static final Set<Effect> SPECIAL_BONUSES = EnumSet.of(Effect.ADD_PODS, Effect.ADD_INITIATIVE, Effect.ADD_DISCERNMENT);
    private static final Set<SuperType> ELIGIBLE = EnumSet.of(
        SuperType.AMULET, SuperType.WEAPON, SuperType.RING, SuperType.BELT, SuperType.BOOT, SuperType.SHIELD,
        SuperType.HELMET, SuperType.MANTLE, SuperType.PET, SuperType.DOFUS
    );

    private final ItemService service;
    private final ItemTemplateRepository templateRepository;
    private final ItemTypeRepository typeRepository;

    public RadiantItemFactory(ItemService service, ItemTemplateRepository templateRepository, ItemTypeRepository typeRepository) {
        this.service = service;
        this.templateRepository = templateRepository;
        this.typeRepository = typeRepository;
    }

    /**
     * Check if an item can be radiant : equipments, Dofus and pets
     */
    public boolean eligible(Item item) {
        return ELIGIBLE.contains(item.type().superType());
    }

    /**
     * Check if the item template can be radiant, see {@link #eligible(Item)}
     *
     * @throws fr.quatrevieux.araknemu.core.dbal.repository.EntityNotFoundException When the template do not exists
     */
    public boolean eligible(int itemTemplateId) {
        return ELIGIBLE.contains(typeRepository.get(templateRepository.get(itemTemplateId).type()).superType());
    }

    /**
     * Check if the item is radiant
     */
    public static boolean isRadiant(Item item) {
        for (SpecialEffect effect : item.specials()) {
            if (effect.effect() == Effect.RADIANT_ITEM) {
                return true;
            }
        }

        return false;
    }

    /**
     * Create a new radiant item
     */
    public Item create(ItemTemplate template) {
        return radiant(service.create(template, true));
    }

    /**
     * Create a new radiant item
     *
     * @param itemTemplateId The item template id
     */
    public Item create(int itemTemplateId) {
        return create(templateRepository.get(itemTemplateId));
    }

    /**
     * Create the radiant version of the item
     *
     * The item should be created with maximized stats (see {@link ItemService#create(ItemTemplate, boolean)}).
     * An item which is already radiant is returned as is.
     */
    public Item radiant(Item item) {
        if (isRadiant(item)) {
            return item;
        }

        final List<? extends ItemEffect> effects = item.effects();
        int bonuses = 0;

        for (ItemEffect effect : effects) {
            if (isBonus(effect)) {
                ++bonuses;
            }
        }

        // Only one bonus : doubled. Else : x1.5 rounded up
        final boolean single = bonuses == 1;
        final List<ItemTemplateEffectEntry> entries = new ArrayList<>(effects.size() + 1);

        for (ItemEffect effect : effects) {
            entries.add(boost(effect, single));
        }

        entries.add(new ItemTemplateEffectEntry(Effect.RADIANT_ITEM, 0, 0, 0, "0d0+0"));

        return service.retrieve(item.template().id(), entries);
    }

    private static boolean isBonus(ItemEffect effect) {
        if (effect instanceof CharacteristicEffect) {
            return ((CharacteristicEffect) effect).boost() > 0;
        }

        if (effect instanceof SpecialEffect) {
            return SPECIAL_BONUSES.contains(effect.effect()) && ((SpecialEffect) effect).arguments()[0] > 0;
        }

        return false;
    }

    private static ItemTemplateEffectEntry boost(ItemEffect effect, boolean single) {
        if (effect instanceof WeaponEffect) {
            final WeaponEffect weapon = (WeaponEffect) effect;

            if (!EffectsUtils.isDamageEffect(weapon.effect().id())) {
                return weapon.toTemplate();
            }

            return new WeaponEffect(weapon.effect(), multiply(weapon.min(), false), multiply(weapon.max(), false), weapon.extra()).toTemplate();
        }

        if (!isBonus(effect)) {
            return effect.toTemplate();
        }

        final ItemTemplateEffectEntry entry = effect.toTemplate();
        final int value = multiply(entry.min(), single);

        return new ItemTemplateEffectEntry(entry.effect(), value, entry.max(), entry.special(), "0d0+" + value);
    }

    /**
     * Multiply by 1.5 (or 2) and round up
     */
    static int multiply(int value, boolean doubled) {
        return doubled ? value * 2 : (value * 3 + 1) / 2;
    }
}
