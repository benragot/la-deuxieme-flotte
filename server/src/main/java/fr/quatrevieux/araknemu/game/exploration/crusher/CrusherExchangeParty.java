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

import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.exchange.ExchangeParty;
import fr.quatrevieux.araknemu.game.exploration.exchange.ExchangeType;
import fr.quatrevieux.araknemu.game.exploration.interaction.exchange.ExchangeDialog;
import fr.quatrevieux.araknemu.game.exploration.interaction.exchange.ExchangeInteraction;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.inventory.exception.InventoryException;
import fr.quatrevieux.araknemu.game.player.infinity.InfinityShield;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.world.creature.Creature;
import fr.quatrevieux.araknemu.network.game.out.chat.ServerMessage;
import fr.quatrevieux.araknemu.network.game.out.exchange.CraftCreated;
import fr.quatrevieux.araknemu.network.game.out.exchange.CraftResult;
import fr.quatrevieux.araknemu.network.game.out.exchange.ExchangeLeaved;
import fr.quatrevieux.araknemu.network.game.out.exchange.movement.local.LocalExchangeObject;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.apache.logging.log4j.Logger;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Exchange party of the crusher : the player puts equipments in the craft window ({@code EMO}), then breaks them ({@code EK})
 *
 * Nothing is taken from the inventory until the break is validated, so leaving or disconnecting loses nothing.
 * When the player validates, everything is checked again (the items may have been moved or deleted while the window
 * was open), the runes are computed and created before the first item is removed, and a failure restores the
 * inventory.
 */
public final class CrusherExchangeParty implements ExchangeParty {
    /**
     * Number of cells announced to the client : its native craft window is built for 8 cells (8 x 38 pixels)
     * The client mod MOD_CRUSHER ignores it and shows MAX_LINES objects
     */
    public static final int WINDOW_SLOTS = 8;

    /**
     * Maximum number of inventory lines broken at once
     */
    public static final int MAX_LINES = 1000;

    private final ExplorationPlayer player;
    private final CrusherService service;
    private final ItemService itemService;
    private final Logger logger;

    /**
     * Quantity put in the window by inventory entry id
     */
    private final Map<Integer, Integer> lines = new LinkedHashMap<>();

    public CrusherExchangeParty(ExplorationPlayer player, CrusherService service, ItemService itemService, Logger logger) {
        this.player = player;
        this.service = service;
        this.itemService = itemService;
        this.logger = logger;
    }

    @Override
    public ExchangeType type() {
        return ExchangeType.FACTORY_TABLE;
    }

    @Override
    public Creature actor() {
        return player;
    }

    @Override
    public @Nullable Creature target() {
        return null;
    }

    @Override
    public Object created() {
        return new CraftCreated(WINDOW_SLOTS, CrusherHandler.SKILL_BREAK);
    }

    @Override
    public ExchangeInteraction dialog() {
        return new ExchangeDialog(this);
    }

    @Override
    public void leave() {
        player.interactions().remove();
        send(ExchangeLeaved.cancelled());
    }

    /**
     * Break the items of the window
     */
    @Override
    public synchronized void toggleAccept() {
        if (lines.isEmpty()) {
            return;
        }

        final List<Line> resolved = new ArrayList<>();
        final Map<Item, Integer> runes = new LinkedHashMap<>();
        final Map<Integer, Integer> runeCounts = new LinkedHashMap<>();

        try {
            for (Map.Entry<Integer, Integer> line : lines.entrySet()) {
                final InventoryEntry entry = player.inventory().get(line.getKey());

                if (!entry.isDefaultPosition() || entry.quantity() < line.getValue() || !service.breakable(entry.item())) {
                    throw new InventoryException("The item cannot be broken anymore");
                }

                resolved.add(new Line(entry, line.getValue()));

                for (int i = 0; i < line.getValue(); ++i) {
                    service.crush(entry.item()).forEach((rune, count) -> runeCounts.merge(rune, count, Integer::sum));
                }
            }

            // Create all the runes before the first removal : an unknown rune template must not destroy anything
            for (Map.Entry<Integer, Integer> rune : runeCounts.entrySet()) {
                runes.put(itemService.create(rune.getKey()), rune.getValue());
            }
        } catch (InventoryException e) {
            reject("Un des objets de la fenêtre a changé : l'échange est annulé, rien n'a été brisé.");
            return;
        } catch (RuntimeException e) {
            logger.error("Crusher : cannot compute the runes", e);
            reject("Impossible de calculer les runes : rien n'a été brisé.");
            return;
        }

        if (!apply(resolved, runes)) {
            reject("Une erreur est survenue : rien n'a été brisé.");
            return;
        }

        lines.clear();
        send(new CraftResult());

        for (Map.Entry<Integer, Integer> rune : runeCounts.entrySet()) {
            send(new Information(21, rune.getValue(), rune.getKey()));
        }
    }

    @Override
    public void kamas(long quantity) {
        // There is no kamas in the crusher window
    }

    @Override
    public synchronized void item(int itemEntryId, int quantity) {
        if (quantity > 0) {
            put(itemEntryId, quantity);
        } else if (quantity < 0) {
            take(itemEntryId, -quantity);
        }
    }

    @Override
    public void send(Object packet) {
        player.send(packet);
    }

    private void put(int entryId, int quantity) {
        final InventoryEntry entry;

        try {
            entry = player.inventory().get(entryId);
        } catch (InventoryException e) {
            return;
        }

        final Item item = entry.item();

        if (!entry.isDefaultPosition()) {
            tell("Retire cet objet de ton équipement avant de le briser.");
            return;
        }

        if (InfinityShield.isShield(item)) {
            tell("Le Bouclier de l'Infini ne peut pas être brisé.");
            return;
        }

        if (!service.eligible(item)) {
            tell("Le concasseur ne brise que les équipements.");
            return;
        }

        if (!service.breakable(item)) {
            tell("Cet objet ne donnerait aucune rune.");
            return;
        }

        final int current = lines.getOrDefault(entryId, 0);

        if (current == 0 && lines.size() >= MAX_LINES) {
            tell("Le concasseur est plein.");
            return;
        }

        final int newQuantity = (int) Math.min((long) current + quantity, entry.quantity());

        if (newQuantity == current) {
            return;
        }

        lines.put(entryId, newQuantity);
        send(new LocalExchangeObject(entryId, newQuantity));
    }

    private void take(int entryId, int quantity) {
        final int current = lines.getOrDefault(entryId, 0);

        if (current == 0) {
            return;
        }

        final int newQuantity = current - quantity;

        if (newQuantity <= 0) {
            lines.remove(entryId);
        } else {
            lines.put(entryId, newQuantity);
        }

        send(new LocalExchangeObject(entryId, Math.max(newQuantity, 0)));
    }

    /**
     * Remove the items and add the runes. On failure, restore the inventory
     *
     * @return true on success
     */
    private boolean apply(List<Line> items, Map<Item, Integer> runes) {
        final List<Removed> removed = new ArrayList<>();
        final List<Line> added = new ArrayList<>();

        try {
            for (Line line : items) {
                final Item item = line.entry.item();

                line.entry.remove(line.quantity);
                removed.add(new Removed(item, line.quantity));
            }

            for (Map.Entry<Item, Integer> rune : runes.entrySet()) {
                final InventoryEntry entry = player.inventory().add(rune.getKey(), rune.getValue());

                added.add(new Line(entry, rune.getValue()));
            }

            return true;
        } catch (RuntimeException e) {
            logger.error("Crusher : failure while breaking, restore the inventory", e);

            try {
                for (Line line : added) {
                    line.entry.remove(line.quantity);
                }

                for (Removed line : removed) {
                    player.inventory().add(line.item, line.quantity);
                }
            } catch (RuntimeException restore) {
                logger.error("Crusher : cannot restore the inventory", restore);
            }

            return false;
        }
    }

    /**
     * Empty the window and tell why nothing has been broken
     */
    private void reject(String message) {
        for (int entryId : lines.keySet()) {
            send(new LocalExchangeObject(entryId, 0));
        }

        lines.clear();
        tell(message);
    }

    private void tell(String message) {
        send(new ServerMessage(message));
    }

    /**
     * An inventory entry, with the quantity to break (or to restore)
     */
    private static final class Line {
        private final InventoryEntry entry;
        private final int quantity;

        private Line(InventoryEntry entry, int quantity) {
            this.entry = entry;
            this.quantity = quantity;
        }
    }

    /**
     * An item removed from the inventory
     */
    private static final class Removed {
        private final Item item;
        private final int quantity;

        private Removed(Item item, int quantity) {
            this.item = item;
            this.quantity = quantity;
        }
    }
}
