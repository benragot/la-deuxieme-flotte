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

package fr.quatrevieux.araknemu.game.player.characteristic;

import fr.quatrevieux.araknemu.core.event.Dispatcher;
import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.data.living.entity.player.Player;
import fr.quatrevieux.araknemu.data.value.BoostStatsData;
import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;
import fr.quatrevieux.araknemu.game.item.effect.SpecialEffect;
import fr.quatrevieux.araknemu.game.item.type.AbstractEquipment;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.game.player.characteristic.event.CharacteristicsChanged;
import fr.quatrevieux.araknemu.game.player.inventory.PlayerInventory;
import fr.quatrevieux.araknemu.game.player.race.GamePlayerRace;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.Characteristics;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.DefaultCharacteristics;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.MutableCharacteristics;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.Collections;
import java.util.List;

/**
 * Characteristic map for player
 * This class will handle aggregation of stats, and computed stats
 */
public final class PlayerCharacteristics implements CharacterCharacteristics {
    private final MutableCharacteristics base;
    private final Dispatcher dispatcher;
    private final Player entity;
    private final GamePlayerRace race;
    private final GamePlayer player;
    private final double podsRate;

    private final SpecialEffects specials = new SpecialEffects();

    private Characteristics stuff;
    private Characteristics fruit = new DefaultCharacteristics();
    private @Nullable Element fruitElement = null;
    private List<SpecialEffect> fruitSpecials = Collections.emptyList();

    public PlayerCharacteristics(Dispatcher dispatcher, GamePlayer player, Player entity) {
        this(dispatcher, player, entity, 1.0);
    }

    /**
     * @param podsRate Multiplier applied on the computed maximum pods (see {@link #pods()})
     */
    public PlayerCharacteristics(Dispatcher dispatcher, GamePlayer player, Player entity, double podsRate) {
        this.podsRate = podsRate;
        this.dispatcher = dispatcher;
        this.player = player;
        this.entity = entity;
        this.race = player.race();
        this.base = new MutableComputedCharacteristics(new BaseCharacteristics(dispatcher, race, entity));

        this.stuff = computeStuffStats(player.inventory());
    }

    @Override
    public int get(Characteristic characteristic) {
        return base.get(characteristic) + stuff.get(characteristic) + fruit.get(characteristic);
    }

    @Override
    public MutableCharacteristics base() {
        return base;
    }

    @Override
    public Characteristics stuff() {
        return stuff;
    }

    @Override
    public Characteristics feats() {
        // Mod La Deuxième Flotte : bonus of the eaten fruit, shown in the "feats" column
        return fruit;
    }

    /**
     * Set the bonus of the eaten fruit (mod La Deuxième Flotte), replacing the previous one
     *
     * @param characteristics The characteristics bonus
     * @param element The attack element, or null to keep the element of each damage
     */
    public void setFruit(Characteristics characteristics, @Nullable Element element) {
        setFruit(characteristics, element, true);
    }

    /**
     * Set the bonus of the eaten fruit (mod La Deuxième Flotte), replacing the previous one
     *
     * @param characteristics The characteristics bonus
     * @param element The attack element, or null to keep the element of each damage
     * @param notify Dispatch {@link CharacteristicsChanged} (false while loading the player)
     */
    public void setFruit(Characteristics characteristics, @Nullable Element element, boolean notify) {
        setFruit(characteristics, Collections.emptyList(), element, notify);
    }

    /**
     * Set the bonus of the eaten fruit (mod La Deuxième Flotte), replacing the previous one
     *
     * @param characteristics The characteristics bonus
     * @param specials The special effects of the fruit (ex: initiative), applied like the ones of the stuff
     * @param element The attack element of the spells, or null to keep the element of each damage
     * @param notify Dispatch {@link CharacteristicsChanged} (false while loading the player)
     */
    public void setFruit(Characteristics characteristics, List<SpecialEffect> specials, @Nullable Element element, boolean notify) {
        for (SpecialEffect effect : fruitSpecials) {
            effect.relieve(player);
        }

        this.fruit = characteristics;
        this.fruitElement = element;
        this.fruitSpecials = specials;

        for (SpecialEffect effect : fruitSpecials) {
            effect.apply(player);
        }

        if (notify) {
            dispatcher.dispatch(new CharacteristicsChanged());
        }
    }

    /**
     * The attack element given by the eaten fruit, or null if none
     */
    public @Nullable Element fruitElement() {
        return fruitElement;
    }

    @Override
    public Characteristics boost() {
        // @todo #218
        return new DefaultCharacteristics();
    }

    /**
     * Get the current special effects
     */
    public SpecialEffects specials() {
        return specials;
    }

    /**
     * Boost a characteristic
     *
     * @throws IllegalStateException When the character has no enough points for boost the required characteristic
     */
    public void boostCharacteristic(Characteristic characteristic) {
        final BoostStatsData.Interval interval = race.boost(
            characteristic,
            base.get(characteristic)
        );

        final int points = entity.boostPoints() - interval.cost();

        if (points < 0) {
            throw new IllegalStateException("Not enough points for boost stats");
        }

        entity.setBoostPoints(points);
        base.add(characteristic, interval.boost());
    }

    @Override
    public int boostPoints() {
        return entity.boostPoints();
    }

    @Override
    public int initiative() {
        final int value =
            race.initiative(player.properties().life().max())
            + get(Characteristic.STRENGTH)
            + get(Characteristic.LUCK)
            + get(Characteristic.AGILITY)
            + get(Characteristic.INTELLIGENCE)
            + specials.get(SpecialEffects.Type.INITIATIVE)
        ;

        return Math.max(
            value * player.properties().life().current() / player.properties().life().max(),
            1
        );
    }

    @Override
    public int discernment() {
        return race.startDiscernment()
            + get(Characteristic.LUCK) / 10
            + specials.get(SpecialEffects.Type.DISCERNMENT)
        ;
    }

    @Override
    public int pods() {
        final int pods = race.startPods()
            + specials.get(SpecialEffects.Type.PODS)
            + get(Characteristic.STRENGTH) * 5
        ;

        if (podsRate == 1.0) {
            return pods;
        }

        return (int) Math.min(Integer.MAX_VALUE, Math.floor(pods * podsRate));
    }

    /**
     * Rebuild the stuff stats
     */
    public void rebuildStuffStats() {
        stuff = computeStuffStats(player.inventory());

        dispatcher.dispatch(new CharacteristicsChanged());
    }

    /**
     * Rebuild the special effects
     */
    public void rebuildSpecialEffects() {
        specials.clear();

        for (AbstractEquipment equipment : player.inventory().equipments()) {
            for (SpecialEffect effect : equipment.specials()) {
                effect.apply(player);
            }
        }

        player.inventory().itemSets().applySpecials(player);

        for (SpecialEffect effect : fruitSpecials) {
            effect.apply(player);
        }
    }

    /**
     * Compute the stuff stats
     */
    private static Characteristics computeStuffStats(PlayerInventory inventory) {
        final MutableCharacteristics characteristics = new DefaultCharacteristics();

        for (AbstractEquipment equipment : inventory.equipments()) {
            equipment.apply(characteristics);
        }

        inventory.itemSets().apply(characteristics);

        return new ComputedCharacteristics<>(characteristics);
    }
}
