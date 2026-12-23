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
 * Copyright (c) 2017-2020 Vincent Quatrevieux
 */

package fr.quatrevieux.araknemu.game;

import fr.quatrevieux.araknemu.core.config.ConfigurationModule;
import fr.quatrevieux.araknemu.core.config.Pool;
import fr.quatrevieux.araknemu.core.config.PoolUtils;
import org.apache.commons.lang3.StringUtils;
import org.checkerframework.checker.index.qual.NonNegative;
import org.checkerframework.checker.index.qual.Positive;
import org.checkerframework.common.value.qual.IntRange;

import java.nio.file.Path;
import java.nio.file.Paths;
import java.time.Duration;
import java.time.ZoneId;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

/**
 * Configuration class for game server
 */
public final class GameConfiguration {
    public static final ConfigurationModule<GameConfiguration> MODULE = new ConfigurationModule<GameConfiguration>() {
        @Override
        public GameConfiguration create(Pool pool) {
            return new GameConfiguration(pool);
        }

        @Override
        public String name() {
            return "game";
        }
    };

    private final PoolUtils pool;

    public GameConfiguration(Pool pool) {
        this.pool = new PoolUtils(pool);
    }

    /**
     * Get the server ID. By default 1
     */
    public int id() {
        return pool.integer("id", 1);
    }

    /**
     * Get the server port
     */
    public int port() {
        return pool.integer("server.port", 5555);
    }

    /**
     * Get the server IP address
     */
    public String ip() {
        return pool.string("server.ip", "127.0.0.1");
    }

    /**
     * Get the configured time zone.
     * Default: system default time zone
     */
    public ZoneId timezone() {
        return pool.zoneId("server.timezone", ZoneId.systemDefault());
    }

    /**
     * The maximum inactivity time, as duration
     * By default, 15min ("PT15M" or "15m")
     */
    public Duration inactivityTime() {
        return pool.duration("inactivityTime", Duration.ofMinutes(15));
    }

    /**
     * Maximum number of received packets per seconds per clients
     * When the limit is reached, the client session is closed
     */
    public int packetRateLimit() {
        return pool.integer("packetRateLimit", 100);
    }

    /**
     * Get the shutdown reminder delays, in minutes
     * The values are integer separated by a comma ","
     * Default value : "1,10,30,60,120"
     */
    public long[] shutdownReminderMinutes() {
        return Arrays.stream(StringUtils.split(pool.string("shutdownReminderMinutes", "1,10,30,60,120"), ","))
            .map(String::trim)
            .mapToLong(Long::parseLong)
            .sorted()
            .toArray()
        ;
    }

    /**
     * Cells kept open on exploration maps (mod La Deuxième Flotte) : doors that 1.29 opens for a few seconds
     * when players stand on plates. Format "map:cell,cell|map:cell"
     * Default empty : doors stay closed, like vanilla Araknemu
     */
    public Map<Integer, List<Integer>> openDoors() {
        final Map<Integer, List<Integer>> doors = new HashMap<>();

        for (String entry : StringUtils.split(pool.string("exploration.openDoors", ""), "|")) {
            if (entry.isBlank()) {
                continue;
            }

            final String[] parts = StringUtils.split(entry.trim(), ":");

            doors.put(
                Integer.parseInt(parts[0].trim()),
                Arrays.stream(StringUtils.split(parts[1], ",")).map(String::trim).map(Integer::valueOf).collect(Collectors.toList())
            );
        }

        return doors;
    }

    /**
     * Get the refresh interval for the ban ip table
     * Default: 10 minutes (10m)
     */
    public Duration banIpRefresh() {
        return pool.duration("banip.refresh", Duration.ofMinutes(10));
    }

    /**
     * The interval between two automatic save of connected players
     * Note: Players are regularly saved apart of autosave, so it's not required to set a small value
     * Default: 4 hours (4h)
     */
    public Duration autosaveInterval() {
        return pool.duration("autosave.interval", Duration.ofHours(4));
    }

    /**
     * Enable automatic saving of connected players
     * Default: true
     */
    public boolean autosaveEnabled() {
        return pool.bool("autosave.enabled", true);
    }

    /**
     * Does preload is enabled for the given service
     * By default this value is true
     *
     * In case of submodule (i.e. preload.service.submodule), the preload will be checked on each part.
     * So if "preload.service" is false, "preload.service.submodule" will be considered as false
     *
     * @param service The service name
     *
     * @return true if preload is enabled
     *
     * @see PreloadableService#name() For the name of the server
     */
    public boolean preload(String service) {
        final String key = "preload." + service;

        for (int pos = key.indexOf('.'); pos != -1; pos = key.indexOf('.', pos + 1)) {
            if (!pool.bool(key.substring(0, pos), true)) {
                return false;
            }
        }

        return pool.bool(key, true);
    }

    /**
     * Evaluate the NPC questions conditions (NPC_QUESTION.CONDITIONS) ?
     * Mod La Deuxième Flotte, used by data-driven quests. Default false : conditions ignored, like vanilla Araknemu
     *
     * @see fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition.DialogCondition
     */
    public boolean npcDialogConditions() {
        return pool.bool("npc.dialog.conditions", false);
    }

    /**
     * Multiplier applied to the experience given by quest rewards (NPC action ADD_XP)
     * Mod La Deuxième Flotte. The value should be a positive decimal number, other values are replaced by 1.0
     *
     * Default value : 1.0
     */
    public double questXpRate() {
        final double rate = pool.decimal("quest.rate.xp", 1.0);

        return rate > 0 ? rate : 1.0;
    }

    /**
     * Get player configuration
     */
    public PlayerConfiguration player() {
        return new PlayerConfiguration();
    }

    /**
     * Get the chat configuration
     */
    public ChatConfiguration chat() {
        return new ChatConfiguration();
    }

    /**
     * Get the configuration for the game activity
     */
    public ActivityConfiguration activity() {
        return new ActivityConfiguration();
    }

    /**
     * Get the configuration for the Dofus economy
     */
    public EconomyConfiguration economy() {
        return new EconomyConfiguration();
    }

    /**
     * Get the configuration for the fight system
     */
    public FightConfiguration fight() {
        return new FightConfiguration();
    }

    public final class PlayerConfiguration {
        /**
         * The player name regex
         */
        public String nameRegex() {
            return pool.string("player.name.regex", "[A-Z][a-z]+(-[A-Z]?[a-z]+)?");
        }

        /**
         * Minimal length of player name
         */
        public @Positive int nameMinLength() {
            return pool.positiveInteger("player.name.minLength", 2);
        }

        /**
         * Maximal length of player name
         */
        public @Positive int nameMaxLength() {
            return pool.positiveInteger("player.name.maxLength", 20);
        }

        /**
         * Maximal length for generated name
         */
        public @Positive int maxNameGeneratedLength() {
            return pool.positiveInteger("player.name.generated.maxLength", 8);
        }

        /**
         * Minimal length for generated name
         */
        public @Positive int minNameGeneratedLength() {
            return pool.positiveInteger("player.name.generated.minLength", 4);
        }

        /**
         * Maximum number for characters per account per server
         */
        public int maxPerAccount() {
            return pool.integer("player.max", 5);
        }

        /**
         * Minimum level which needs secret answer for delete the character
         * By default, value is set to 20
         *
         * To change this value, you should also change in lang.swf, the value `C.SECRET_ANSWER_SINCE_LEVEL`
         */
        public @Positive int deleteAnswerLevel() {
            return pool.positiveInteger("player.deleteAnswerLevel", 20);
        }

        /**
         * Get the level up spell points
         * By default, value is set to 1
         */
        public @NonNegative int spellBoostPointsOnLevelUp() {
            return pool.nonNegativeInteger("player.level.spellPoints", 1);
        }

        /**
         * Get the level up characteristic points
         * By default, value is set to 5
         */
        public @NonNegative int characteristicPointsOnLevelUp() {
            return pool.nonNegativeInteger("player.level.characteristicPoints", 5);
        }

        /**
         * The life regeneration rate.
         * This is the number of milliseconds required to regenerate 1 life point. Set to 0 to disable.
         * By default 1000 (1 LP / sec)
         */
        public @NonNegative int baseLifeRegeneration() {
            return pool.nonNegativeInteger("player.lifeRegeneration.base", 1000);
        }

        /**
         * Restore life points when player reach a new level
         * By default true
         */
        public boolean restoreLifeOnLevelUp() {
            return pool.bool("player.restoreLifeOnLevelUp", true);
        }

        /**
         * Get the maximum pods multiplier (mod La Deuxième Flotte)
         * The value is applied on the total computed pods (race base pods + strength + items)
         * The value should be a positive decimal number. Invalid (zero or negative) values fallback to 1.0
         * Default value : 1.0
         */
        public double podsRate() {
            final double rate = pool.decimal("player.rate.pods", 1.0);

            return rate > 0 ? rate : 1.0;
        }

        /**
         * Item type of the Fruits d'Écho (mod La Deuxième Flotte) : a fruit is eaten (consumed) to get a permanent bonus,
         * which replaces the bonus of the previously eaten fruit (characteristics, and attack element of all the damage).
         * Set to 0 (default) to disable : items of this type are normal usable items
         */
        public @NonNegative int fruitItemType() {
            return pool.nonNegativeInteger("player.fruit.itemType", 0);
        }

        /**
         * Check the item template conditions (ITEM_TEMPLATE.CONDITIONS) before using an item (mod La Deuxième Flotte)
         * Ex. "PG=9" : spell scroll reserved to the Crâ class. Default false : conditions ignored, like vanilla Araknemu
         *
         * @see fr.quatrevieux.araknemu.game.exploration.npc.dialog.condition.DialogCondition
         */
        public boolean itemUseConditions() {
            return pool.bool("player.item.useConditions", false);
        }

        /**
         * Allow the player to downgrade a spell, and get back its spell points (mod La Deuxième Flotte)
         * The client mod MOD_SPELL_DOWNGRADE adds a "-" button next to the "+" of the spells window (packet SD)
         * Default false : the request is refused, like vanilla Araknemu
         */
        public boolean spellDowngrade() {
            return pool.bool("player.spell.downgrade", false);
        }

        /**
         * Allow the player to ask for the way to a world map position (mod La Deuxième Flotte)
         * The client mod MOD_TRAVEL walks from map to map after a double click on the world map (packet BaG)
         * Default false : every position is unreachable
         */
        public boolean travel() {
            return pool.bool("player.travel", false);
        }

        /**
         * Enable the zaaps (mod TemporiX) : click on a zaap, discovery, free travel, save position
         * Default false : zaaps do nothing, like vanilla Araknemu
         */
        public boolean zaapsEnabled() {
            return pool.bool("player.zaap.enabled", false);
        }

        /**
         * Are the Dofus linked to the account (mod TemporiX) ? If true, a Dofus cannot be given to another player
         * by an exchange. The bank is always allowed.
         * Default false : Dofus can be exchanged
         */
        public boolean dofusLinked() {
            return pool.bool("player.item.dofusLinked", false);
        }

        /**
         * Item template id of the Infinity Shield (mod TemporiX), which is upgraded with runes
         * Default 0 : the shield is disabled
         */
        public @NonNegative int infinityShieldItem() {
            return pool.nonNegativeInteger("player.infinityShield.item", 0);
        }

        /**
         * Enable the crusher : break equipments to get runes
         * Default false : the crusher does nothing, like vanilla Araknemu
         */
        public boolean crusherEnabled() {
            return pool.bool("player.crusher.enabled", false);
        }
    }

    public final class ChatConfiguration {
        /**
         * Get the waiting time in seconds for global channel flood
         *
         * Set to -1 for deactivate
         */
        public int floodTime() {
            return pool.integer("chat.flood.time", 30);
        }

        /**
         * Get list of default channels to add on character creation
         */
        public String defaultChannels() {
            return pool.string("chat.channels.default", "*#%!pi$:?");
        }

        /**
         * Channels to add on admin characters
         */
        public String adminChannels() {
            return pool.string("chat.channels.admin", "@");
        }

        /**
         * Interval of time for checking spam of messages or smileys
         * During this interval, the player can send a limited number of messages or smileys
         * Once it reached, the player should wait the end of the interval for send a new message
         * By default 30s
         */
        public Duration spamCheckInterval() {
            return pool.duration("chat.spam.interval", Duration.ofSeconds(30));
        }

        /**
         * Maximum number of messages or smileys per spam check interval
         * This value must be a positive integer (> 1)
         * By default 5
         */
        public @Positive int spamCheckMaxCount() {
            return pool.positiveInteger("chat.spam.max", 5);
        }
    }

    public final class ActivityConfiguration {
        /**
         * Number of threads to use for the activity service
         */
        public @Positive int threadsCount() {
            return pool.positiveInteger("activity.threadsCount", 1);
        }

        /**
         * Number of seconds for move monster groups
         * By default 120s = 2min
         */
        public int monsterMoveInterval() {
            return pool.integer("activity.monsters.moveInterval", 120);
        }

        /**
         * Percent of chance that a monster group on a map move
         * The value must be an integer value between ]0, 100]
         * By default 25%
         */
        public @IntRange(from = 0, to = 100) int monsterMovePercent() {
            return pool.percent("activity.monsters.movePercent", 25);
        }

        /**
         * The maximum move distance for monsters
         * By default 5
         */
        public @Positive int monsterMoveDistance() {
            return pool.positiveInteger("activity.monsters.moveDistance", 5);
        }

        /**
         * The delay divisor for respawn a monster group
         * With a factor of 2, the respawn will be 2 times faster
         * By default 1
         */
        public @Positive int monsterRespawnSpeedFactor() {
            return pool.positiveInteger("activity.monsters.respawnSpeedFactor", 1);
        }
    }

    public final class EconomyConfiguration {
        /**
         * Get the selling item to an NPC price multiplier
         * By default 0.1
         *
         * Should corresponds to "C.SELL_PRICE_MULTIPLICATOR" in lang_xx_xxx.swf
         */
        public double npcSellPriceMultiplier() {
            return pool.decimal("economy.npc.sellPriceMultiplier", .1d);
        }

        /**
         * Get the selling price multiplier for resources (items of super type RESOURCE) sold to an NPC
         * Mod La Deuxième Flotte : resources can be sold at a better price than other items
         * By default, or with a negative value, same as {@link EconomyConfiguration#npcSellPriceMultiplier()}
         */
        public double npcResourceSellPriceMultiplier() {
            final double multiplier = pool.decimal("economy.npc.resourceSellPriceMultiplier", -1d);

            return multiplier >= 0 ? multiplier : npcSellPriceMultiplier();
        }

        /**
         * The bank cost per item entries
         * The value must be a positive double
         * Default to 1
         * Set to 0 to disable the bank cost
         */
        public double bankCostPerEntry() {
            return pool.decimal("economy.bank.costPerEntry", 1);
        }
    }

    public final class FightConfiguration {
        /**
         * The threads count for run fight actions and AI
         * This value should be greater than 2. A good value may be around 1 thread per 100 fights
         * By default, 4
         */
        public int threadsCount() {
            return pool.integer("fight.threadsCount", 4);
        }

        /**
         * The fight turn duration
         * The value should be a duration string like 30s, 1m10s
         * Default value : 30s
         */
        public Duration turnDuration() {
            return pool.duration("fight.turnDuration", Duration.ofSeconds(30));
        }

        /**
         * The placement duration for a PVM fight
         * The value should be a duration string like 30s, 1m10s
         * Default value : 45s
         */
        public Duration pvmPlacementDuration() {
            return pool.duration("fight.pvm.placementDuration", Duration.ofSeconds(45));
        }

        /**
         * Get the XP multiplier
         * The value should be a positive decimal number.
         * Default value : 1.0
         */
        public double xpRate() {
            return pool.decimal("fight.rate.xp", 1.0);
        }

        /**
         * Are critical failures (échecs critiques) enabled ?
         * Set to false to remove them (0 % failure rate).
         * Default value : true
         */
        public boolean criticalFailureEnabled() {
            return pool.bool("fight.criticalFailure.enabled", true);
        }

        /**
         * Give one or two challenges on each PvM fight, which increase the experience and the drops if completed ?
         * Default value : false (vanilla)
         */
        public boolean challenges() {
            return pool.bool("fight.challenges.enabled", false);
        }

        /**
         * Apply the area distance attenuation (-10 % per cell from the center) to weapons ?
         * Set to false so that every cell of a weapon area (staff, hammer...) takes 100 % of the damage / heal.
         * Spells are never affected by this option.
         * Default value : true (vanilla)
         */
        public boolean weaponAreaAttenuation() {
            return pool.bool("fight.weapon.areaAttenuation", true);
        }

        /**
         * Restore all life points when a player leaves a fight ?
         * A dead player stays dead, unless {@link #restoreDeadLifeAfterFight()} is also enabled.
         * Default value : false
         */
        public boolean restoreLifeAfterFight() {
            return pool.bool("fight.restoreLife.enabled", false);
        }

        /**
         * Also restore life points of players who died in the fight (i.e. on defeat) ?
         * Has no effect if {@link #restoreLifeAfterFight()} is disabled.
         * Default value : false
         */
        public boolean restoreDeadLifeAfterFight() {
            return pool.bool("fight.restoreLife.dead", false);
        }

        /**
         * Get the drop rate multiplier
         * The value should be a positive decimal number.
         * This value will modify the object drop chance, but not the maximum dropped items per monster
         * nor minimal discernment requirement.
         * Default value : 1.0
         */
        public double dropRate() {
            return pool.decimal("fight.rate.drop", 1.0);
        }

        /**
         * Chance, in percent, to drop each equipment near to the level of a defeated monster (mod TemporiX)
         * For 100 of prospection : multiplied by the prospection of the winner / 100.
         * Not modified by {@link #dropRate()}.
         * Default value : 0 (disabled, only the drops of the monsters are used)
         */
        public double equipmentDropChance() {
            return Math.max(pool.decimal("fight.drop.equipment.chance", 0), 0);
        }

        /**
         * Chance, in percent, for each defeated dungeon boss to drop a Dofus (mod TemporiX)
         * Not modified by {@link #dropRate()}.
         * Default value : 0 (disabled)
         */
        public double dofusDropChance() {
            return Math.max(pool.decimal("fight.drop.dofus.chance", 0), 0);
        }

        /**
         * Chance, in percent, for each defeated dungeon boss to drop a radiant Dofus (mod TemporiX)
         * This is a part of {@link #dofusDropChance()} : with 4 and 1, 4% of Dofus, including 1% of radiant ones.
         * Default value : 0 (disabled)
         */
        public double dofusRadiantChance() {
            return Math.max(pool.decimal("fight.drop.dofus.radiantChance", 0), 0);
        }

        /**
         * Minimal level of the monsters which can drop a Dofus, see {@link #dofusDropChance()}
         * Default value : 30
         */
        public @NonNegative int dofusDropMinLevel() {
            return pool.nonNegativeInteger("fight.drop.dofus.minLevel", 30);
        }

        /**
         * Chance, in percent, for a dropped equipment, or a Dofus of the normal loot, to be "radiant" (mod TemporiX) :
         * perfect stats, multiplied by 1.5
         * Default value : 0 (disabled)
         */
        public double radiantChance() {
            return Math.max(pool.decimal("fight.drop.radiant.chance", 0), 0);
        }

        /**
         * Maximum percent resistance of a player, for each element (mod TemporiX)
         * Monsters are never limited.
         * Default value : 0 (no limit, like vanilla Araknemu)
         */
        public @NonNegative int maxPlayerResistance() {
            return pool.nonNegativeInteger("fight.resistance.maxPercent", 0);
        }

        /**
         * Get the initial erosion rate for fighters
         * This value is a percentage, representing the percent of damage that will be transformed to permanent life loss
         * It must be between 0 and 100, where 0 means no erosion and 100 means all damage are permanent
         * Default value : 10
         */
        public @NonNegative int initialErosion() {
            return pool.nonNegativeInteger("fight.initialErosion", 10);
        }

        /**
         * Maximum time, in milliseconds, to wait for the clients to finish playing the actions of the ended turn
         * before starting the next one.
         * When enabled, the server sends "GTR" after "GTF" (like the official server) and waits for the "GT"
         * of every player fighter. Without it, the next turn starts immediately, and the client drops
         * the actions still queued (damage lines in the chat, end of a move).
         * Default value : 0 (disabled, the next turn starts immediately)
         */
        public @NonNegative int clientTurnReadyTimeout() {
            return pool.nonNegativeInteger("fight.turn.clientReadyTimeout", 0);
        }

        /**
         * Does scripts are enabled for AI ?
         * Default value : true
         */
        public boolean scriptsEnabled() {
            return pool.bool("fight.ai.scripts.enable", true);
        }

        /**
         * Get the path where AI scripts are stored
         * Default value : "scripts/ai"
         */
        public Path scriptsPath() {
            return Paths.get(pool.string("fight.ai.scripts.path", "scripts/ai"));
        }

        /**
         * Enable hot reloading of AI scripts
         * When enabled, modifications of scripts will be taken into account without restarting the server
         * when a new fight is started.
         * It's advised to use this feature only in development environment, as it may have a performance impact.
         * Note that it's not necessary to enable this feature to allow loading of new scripts,
         * because when a new AI is requested, all scripts are reloaded.
         *
         * Default value : false
         */
        public boolean scriptsHotReload() {
            return pool.bool("fight.ai.scripts.hot-reload", false);
        }
    }
}
