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


package fr.quatrevieux.araknemu.game.player.infinity;

import fr.quatrevieux.araknemu.game.account.bank.Bank;
import fr.quatrevieux.araknemu.game.account.bank.BankEntry;
import fr.quatrevieux.araknemu.game.account.bank.BankService;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.exploration.crusher.RuneTable;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.inventory.ItemEntry;
import fr.quatrevieux.araknemu.game.player.characteristic.PlayerLife;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.player.inventory.PlayerInventory;
import fr.quatrevieux.araknemu.network.game.out.chat.ServerMessage;
import fr.quatrevieux.araknemu.network.game.out.info.Information;
import org.apache.logging.log4j.Logger;
import org.checkerframework.checker.nullness.qual.Nullable;

import java.util.ArrayList;
import java.util.List;

/**
 * Give and feed the Infinity Shield (mod TemporiX), see {@link InfinityShield} for the rules
 *
 * Used by the NPC dialog actions. All the results are told to the player by a message.
 *
 * Feeding never loses anything : the new state is computed and the new item is created before any change, the
 * shield is replaced (restoring the old one if it fails), and only then the runes are consumed.
 */
public final class InfinityShieldService {
    private final int itemId;
    private final ItemService itemService;
    private final BankService bankService;
    private final Logger logger;

    /**
     * @param itemId The item template id of the shield. Zero to disable
     */
    public InfinityShieldService(int itemId, ItemService itemService, BankService bankService, Logger logger) {
        this.itemId = itemId;
        this.itemService = itemService;
        this.bankService = bankService;
        this.logger = logger;
    }

    /**
     * Is the shield enabled ?
     */
    public boolean enabled() {
        return itemId != 0;
    }

    /**
     * Give the shield at rank 1, if the player has none (inventory, equipment or bank)
     *
     * @return true if the shield has been given
     */
    public boolean give(ExplorationPlayer player) {
        if (!enabled()) {
            tell(player, "Le Bouclier de l'Infini n'est pas disponible.");
            return false;
        }

        if (find(player) != null) {
            tell(player, "Tu possèdes déjà ton Bouclier de l'Infini.");
            return false;
        }

        final Bank bank = bankService.load(player.account());

        for (BankEntry entry : bank) {
            if (entry.templateId() == itemId) {
                tell(player, "Ton Bouclier de l'Infini est à la banque : va le récupérer.");
                return false;
            }
        }

        final Item shield;

        try {
            shield = itemService.retrieve(itemId, InfinityShield.effects(InfinityShield.State.START));
        } catch (RuntimeException e) {
            logger.error("Infinity shield : cannot create the item " + itemId, e);
            tell(player, "Le Bouclier de l'Infini est introuvable : rien n'a été donné.");
            return false;
        }

        player.inventory().add(shield, 1);
        player.send(new Information(21, 1, itemId));
        tell(player, "Voici ton Bouclier de l'Infini, au rang 1. Donne-lui des runes pour le faire grandir.");

        return true;
    }

    /**
     * Feed the shield with all the runes of the player (the runes of the inventory, not the bank)
     *
     * @return true if the shield has eaten at least a rune
     */
    public boolean feed(ExplorationPlayer player) {
        if (!enabled()) {
            tell(player, "Le Bouclier de l'Infini n'est pas disponible.");
            return false;
        }

        final PlayerInventory inventory = player.inventory();
        final InventoryEntry shield = find(player);

        if (shield == null) {
            tell(player, "Tu n'as pas de Bouclier de l'Infini : demande-le moi d'abord.");
            return false;
        }

        final List<InventoryEntry> stacks = new ArrayList<>();

        for (InventoryEntry entry : inventory) {
            if (entry.quantity() > 0 && RuneTable.byItem(entry.templateId()) != null) {
                stacks.add(entry);
            }
        }

        if (stacks.isEmpty()) {
            tell(player, "Tu n'as aucune rune à donner à ton bouclier.");
            return false;
        }

        final InfinityShield.State before = InfinityShield.state(shield.item());

        if (before.maxed()) {
            tell(player, "Ton Bouclier de l'Infini a atteint le rang maximal (" + InfinityShield.MAX_RANK + ") : il n'a plus besoin de runes.");
            return false;
        }

        final long[] weights = new long[stacks.size()];
        final int[] quantities = new int[stacks.size()];

        for (int i = 0; i < weights.length; ++i) {
            weights[i] = RuneTable.byItem(stacks.get(i).templateId()).weight();
            quantities[i] = stacks.get(i).quantity();
        }

        final int[] consumed = InfinityShield.consume(weights, quantities, before.remaining());
        long weight = 0;
        int runes = 0;

        for (int i = 0; i < consumed.length; ++i) {
            weight += consumed[i] * weights[i];
            runes += consumed[i];
        }

        final InfinityShield.State after = before.add(weight);
        final Item upgraded;

        try {
            upgraded = itemService.retrieve(shield.templateId(), InfinityShield.effects(after));
        } catch (RuntimeException e) {
            logger.error("Infinity shield : cannot create the upgraded item", e);
            tell(player, "Une erreur est survenue : le bouclier et les runes sont intacts.");
            return false;
        }

        if (!replace(player, shield, upgraded)) {
            tell(player, "Une erreur est survenue : le bouclier et les runes sont intacts.");
            return false;
        }

        for (int i = 0; i < consumed.length; ++i) {
            if (consumed[i] > 0) {
                stacks.get(i).remove(consumed[i]);
            }
        }

        tell(player, report(before, after, runes, weight));

        return true;
    }

    /**
     * Find the shield of the player, equipped or not
     */
    private @Nullable InventoryEntry find(ExplorationPlayer player) {
        for (InventoryEntry entry : player.inventory()) {
            if (entry.templateId() == itemId) {
                return entry;
            }
        }

        return null;
    }

    /**
     * Replace the shield by the upgraded one, at the same position
     *
     * When the shield is equipped, the characteristics and the life are recomputed and sent by the equipment events,
     * then the life is raised by the gain of maximum life (no life lost by the swap).
     *
     * @return false if the replacement failed, the old shield being restored
     */
    private boolean replace(ExplorationPlayer player, InventoryEntry entry, Item upgraded) {
        final PlayerInventory inventory = player.inventory();
        final PlayerLife life = player.player().properties().life();
        final Item old = entry.item();
        final int position = entry.position();
        final int lifeBefore = life.current();
        final int maxBefore = life.max();

        inventory.delete(entry.id());

        try {
            inventory.add(upgraded, 1, position);
        } catch (RuntimeException e) {
            logger.error("Infinity shield : cannot set the upgraded item, restore the old one", e);
            inventory.add(old, 1, position);

            return false;
        }

        if (position != ItemEntry.DEFAULT_POSITION && lifeBefore > 0) {
            life.set(lifeBefore + Math.max(0, life.max() - maxBefore));
        }

        return true;
    }

    private static String report(InfinityShield.State before, InfinityShield.State after, int runes, long weight) {
        final StringBuilder message = new StringBuilder("Ton Bouclier de l'Infini a mangé ")
            .append(runes).append(runes > 1 ? " runes" : " rune")
            .append(" (").append(points(weight)).append(" points) : ")
        ;

        if (after.maxed()) {
            return message.append("rang maximal ").append(InfinityShield.MAX_RANK).append(" atteint !").toString();
        }

        message.append("rang ").append(after.rank());

        if (after.rank() > before.rank()) {
            message.append(" (+").append(after.rank() - before.rank()).append(')');
        }

        return message
            .append(", ").append(points(after.progress())).append(" / ").append(points(InfinityShield.costToNext(after.rank())))
            .append(" points vers le rang suivant.")
            .toString()
        ;
    }

    /**
     * Format a weight in centi-points : 1275 -> "12,75"
     */
    static String points(long centi) {
        return centi % 100 == 0
            ? Long.toString(centi / 100)
            : (centi / 100) + "," + (centi % 100 < 10 ? "0" : "") + (centi % 100)
        ;
    }

    private static void tell(ExplorationPlayer player, String message) {
        player.send(new ServerMessage(message));
    }
}
