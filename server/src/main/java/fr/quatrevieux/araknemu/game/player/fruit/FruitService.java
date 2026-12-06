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

package fr.quatrevieux.araknemu.game.player.fruit;

import fr.quatrevieux.araknemu.core.event.EventsSubscriber;
import fr.quatrevieux.araknemu.core.event.Listener;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerFruit;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerFruitRepository;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.effect.ItemEffect;
import fr.quatrevieux.araknemu.game.item.type.FruitItem;
import fr.quatrevieux.araknemu.game.player.GamePlayer;
import fr.quatrevieux.araknemu.game.player.event.GameJoined;
import fr.quatrevieux.araknemu.game.player.event.PlayerLoaded;
import fr.quatrevieux.araknemu.network.game.out.object.AddItem;
import fr.quatrevieux.araknemu.network.game.out.object.DestroyItem;
import org.apache.logging.log4j.Logger;

import java.util.List;
import java.util.stream.Collectors;

/**
 * Fruits d'Écho (mod La Deuxième Flotte) : a player keeps the bonus of the last eaten fruit, for ever.
 * Eating another fruit replaces it (characteristics, special effects and attack element of the spells).
 * The client shows the fruit in its buff bar ({@link FruitBuffEntry}).
 */
public final class FruitService implements EventsSubscriber {
    private final PlayerFruitRepository repository;
    private final ItemService itemService;
    private final Logger logger;

    public FruitService(PlayerFruitRepository repository, ItemService itemService, Logger logger) {
        this.repository = repository;
        this.itemService = itemService;
        this.logger = logger;
    }

    /**
     * Eat the fruit : save it as the fruit of the player and apply its bonus, replacing the previous one
     * The item must be removed from the inventory by the caller
     */
    public void eat(GamePlayer player, FruitItem fruit) {
        final List<ItemTemplateEffectEntry> effects = fruit.effects().stream()
            .map(ItemEffect::toTemplate)
            .collect(Collectors.toList())
        ;
        final boolean hadFruit = repository.has(PlayerFruit.forPlayer(player.id()));

        repository.add(new PlayerFruit(player.id(), fruit.template().id(), effects));
        player.properties().characteristics().setFruit(fruit.bonus(), fruit.specials(), fruit.element(), true);

        // Buff bar of the client : replace the previous fruit
        final FruitBuffEntry entry = new FruitBuffEntry(fruit);

        if (hadFruit) {
            player.send(new DestroyItem(entry));
        }

        player.send(new AddItem(entry));
    }

    /**
     * Load the eaten fruit of the player, and apply its bonus
     */
    public void load(GamePlayer player) {
        final PlayerFruit criteria = PlayerFruit.forPlayer(player.id());

        if (!repository.has(criteria)) {
            return;
        }

        final PlayerFruit fruit = repository.get(criteria);

        try {
            final Item item = itemService.retrieve(fruit.itemTemplateId(), fruit.effects());

            if (item instanceof FruitItem) {
                final FruitItem fruitItem = (FruitItem) item;
                final boolean fullLife = player.properties().life().current() >= player.properties().life().max();

                player.properties().characteristics().setFruit(fruitItem.bonus(), fruitItem.specials(), fruitItem.element(), false);
                player.properties().life().reinit(fullLife);

                // Show the fruit in the buff bar, once the inventory is sent to the client
                // Named listener : a SimpleListener would replace the one of PlayerService that logs out the
                // player on disconnect (listeners are unique by class), so the player could never log in again
                player.dispatcher().add(new SendFruitBuffOnGameJoined(player, fruitItem));
            } else {
                logger.warn("The eaten fruit {} of player {} is no more a fruit item : ignored", fruit.itemTemplateId(), player.id());
            }
        } catch (RuntimeException e) {
            logger.warn("Cannot load the eaten fruit {} of player {} : {}", fruit.itemTemplateId(), player.id(), e.getMessage());
        }
    }

    /**
     * Send the eaten fruit to the buff bar of the client when the player joins the game
     */
    private static final class SendFruitBuffOnGameJoined implements Listener<GameJoined> {
        private final GamePlayer player;
        private final FruitItem fruit;

        private SendFruitBuffOnGameJoined(GamePlayer player, FruitItem fruit) {
            this.player = player;
            this.fruit = fruit;
        }

        @Override
        public void on(GameJoined event) {
            player.send(new AddItem(new FruitBuffEntry(fruit)));
        }

        @Override
        public Class<GameJoined> event() {
            return GameJoined.class;
        }
    }

    @Override
    public Listener[] listeners() {
        return new Listener[] {
            new Listener<PlayerLoaded>() {
                @Override
                public void on(PlayerLoaded event) {
                    load(event.player());
                }

                @Override
                public Class<PlayerLoaded> event() {
                    return PlayerLoaded.class;
                }
            },
        };
    }
}
