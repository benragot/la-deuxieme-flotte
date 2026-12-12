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
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.SuperType;
import fr.quatrevieux.araknemu.game.item.effect.CharacteristicEffect;
import fr.quatrevieux.araknemu.game.item.effect.ItemEffect;
import fr.quatrevieux.araknemu.game.item.effect.SpecialEffect;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShield;

import java.util.ArrayList;
import java.util.EnumSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;

/**
 * Rules of the crusher (mod TemporiX) : break an equipment to get runes
 *
 * For each positive bonus of the item whose characteristic has runes, the value is multiplied by a random yield
 * between {@link #MIN_YIELD} and {@link #MAX_YIELD}, then converted into runes : the biggest first (Ra, Pa, then
 * the base rune), the remainder of the base rune being randomly rounded. An item with a positive bonus
 * always gives at least one rune. An effect without rune gives nothing. A radiant item has bigger bonuses,
 * so it gives more runes.
 *
 * The service never touches the inventory : it only computes what an item would give.
 */
public final class CrusherService {
    public static final double MIN_YIELD = 0.5;
    public static final double MAX_YIELD = 0.8;

    // Same as the radiant items, except the Dofus. The Infinity Shield is excluded by its effect
    private static final Set<SuperType> BREAKABLE = EnumSet.of(
        SuperType.AMULET, SuperType.WEAPON, SuperType.RING, SuperType.BELT, SuperType.BOOT, SuperType.SHIELD,
        SuperType.HELMET, SuperType.MANTLE, SuperType.PET
    );

    private final boolean enabled;
    private final Random random;

    public CrusherService(boolean enabled) {
        this(enabled, new Random());
    }

    public CrusherService(boolean enabled, Random random) {
        this.enabled = enabled;
        this.random = random;
    }

    /**
     * Is the crusher enabled ?
     */
    public boolean enabled() {
        return enabled;
    }

    /**
     * Check if the item type can be broken : equipments and pets, but not the Dofus nor the Infinity Shield
     */
    public boolean eligible(Item item) {
        return BREAKABLE.contains(item.type().superType()) && !InfinityShield.isShield(item);
    }

    /**
     * Check if the item can be broken, and gives at least one rune
     */
    public boolean breakable(Item item) {
        return eligible(item) && !bonuses(item).isEmpty();
    }

    /**
     * Compute the runes given by breaking the item
     *
     * @return Number of runes by rune item template id. Empty if the item is not breakable
     */
    public Map<Integer, Integer> crush(Item item) {
        final Map<Integer, Integer> runes = new LinkedHashMap<>();

        if (!eligible(item)) {
            return runes;
        }

        final List<Bonus> bonuses = bonuses(item);

        for (Bonus bonus : bonuses) {
            final List<RuneTable.Rune> candidates = RuneTable.forEffect(bonus.effect);
            double remaining = bonus.value * (MIN_YIELD + (MAX_YIELD - MIN_YIELD) * random.nextDouble());

            for (int i = 0; i < candidates.size(); ++i) {
                final RuneTable.Rune rune = candidates.get(i);
                final double count = remaining / rune.bonus();
                final int whole;

                if (i == candidates.size() - 1) {
                    whole = (int) count + (random.nextDouble() < count - (int) count ? 1 : 0);
                } else {
                    whole = (int) count;
                    remaining -= whole * rune.bonus();
                }

                if (whole > 0) {
                    runes.merge(rune.itemTemplateId(), whole, Integer::sum);
                }
            }
        }

        if (runes.isEmpty() && !bonuses.isEmpty()) {
            // Never break an item for nothing : the base rune of the strongest bonus
            Bonus strongest = bonuses.get(0);

            for (Bonus bonus : bonuses) {
                if (bonus.weight() > strongest.weight()) {
                    strongest = bonus;
                }
            }

            final List<RuneTable.Rune> candidates = RuneTable.forEffect(strongest.effect);

            runes.put(candidates.get(candidates.size() - 1).itemTemplateId(), 1);
        }

        return runes;
    }

    /**
     * The positive bonuses of the item which have a rune
     */
    private static List<Bonus> bonuses(Item item) {
        final List<Bonus> bonuses = new ArrayList<>();

        for (ItemEffect effect : item.effects()) {
            final int value;

            if (effect instanceof CharacteristicEffect) {
                value = ((CharacteristicEffect) effect).boost();
            } else if (effect instanceof SpecialEffect) {
                value = ((SpecialEffect) effect).arguments()[0];
            } else {
                continue;
            }

            if (value > 0 && !RuneTable.forEffect(effect.effect()).isEmpty()) {
                bonuses.add(new Bonus(effect.effect(), value));
            }
        }

        return bonuses;
    }

    private static final class Bonus {
        private final Effect effect;
        private final int value;

        private Bonus(Effect effect, int value) {
            this.effect = effect;
            this.value = value;
        }

        /**
         * Weight of the bonus, in hundredths of weight points
         */
        private double weight() {
            final List<RuneTable.Rune> runes = RuneTable.forEffect(effect);
            final RuneTable.Rune base = runes.get(runes.size() - 1);

            return (double) value * base.weight() / base.bonus();
        }
    }
}
