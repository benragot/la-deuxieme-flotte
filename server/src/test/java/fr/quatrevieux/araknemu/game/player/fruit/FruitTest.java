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

import fr.quatrevieux.araknemu.data.constant.Characteristic;
import fr.quatrevieux.araknemu.data.constant.Effect;
import fr.quatrevieux.araknemu.data.living.entity.player.PlayerFruit;
import fr.quatrevieux.araknemu.data.living.repository.player.PlayerFruitRepository;
import fr.quatrevieux.araknemu.data.value.ItemTemplateEffectEntry;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemTemplate;
import fr.quatrevieux.araknemu.data.world.entity.item.ItemType;
import fr.quatrevieux.araknemu.game.GameBaseCase;
import fr.quatrevieux.araknemu.game.exploration.ExplorationPlayer;
import fr.quatrevieux.araknemu.game.fight.castable.effect.Element;
import fr.quatrevieux.araknemu.game.handler.object.UseObject;
import fr.quatrevieux.araknemu.game.item.Item;
import fr.quatrevieux.araknemu.game.item.ItemService;
import fr.quatrevieux.araknemu.game.item.SuperType;
import fr.quatrevieux.araknemu.game.item.effect.mapping.EffectToCharacteristicMapping;
import fr.quatrevieux.araknemu.game.item.effect.mapping.EffectToSpecialMapping;
import fr.quatrevieux.araknemu.game.item.effect.mapping.EffectToUseMapping;
import fr.quatrevieux.araknemu.game.item.factory.UsableFactory;
import fr.quatrevieux.araknemu.game.item.type.FruitItem;
import fr.quatrevieux.araknemu.game.item.type.UsableItem;
import fr.quatrevieux.araknemu.game.player.inventory.InventoryEntry;
import fr.quatrevieux.araknemu.game.world.creature.characteristics.DefaultCharacteristics;
import fr.quatrevieux.araknemu.network.game.in.object.ObjectUseRequest;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;

import java.util.Arrays;
import java.util.Collections;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertInstanceOf;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

class FruitTest extends GameBaseCase {
    private ExplorationPlayer player;
    private FruitService service;
    private ItemService itemService;

    @Override
    @BeforeEach
    public void setUp() throws Exception {
        super.setUp();
        setConfigValue("player.fruit.itemType", "42");

        dataSet.pushItemTemplates();
        dataSet.use(PlayerFruit.class);
        dataSet.pushItemTemplate(new ItemTemplate(90001, 42, "Fruit de Force", 10, Arrays.asList(
            new ItemTemplateEffectEntry(Effect.ADD_STRENGTH, 10, 0, 0, "0d0+10"),
            new ItemTemplateEffectEntry(Effect.ADD_VITALITY, 20, 0, 0, "0d0+20")
        ), 1, "", 0, null, 0));
        dataSet.pushItemTemplate(new ItemTemplate(90002, 42, "Fruit de la Braise", 10, Collections.singletonList(
            new ItemTemplateEffectEntry(Effect.CHANGE_ATTACK_ELEMENT, 99, 0, 0, "0d0+99")
        ), 1, "", 0, null, 0));
        dataSet.pushItemTemplate(new ItemTemplate(90003, 42, "Fruit du Cordage", 10, Arrays.asList(
            new ItemTemplateEffectEntry(Effect.ADD_AGILITY, 5, 0, 0, "0d0+5"),
            new ItemTemplateEffectEntry(Effect.ADD_INITIATIVE, 150, 0, 0, "0d0+150")
        ), 1, "", 0, null, 0));

        player = explorationPlayer();
        service = container.get(FruitService.class);
        itemService = container.get(ItemService.class);
        requestStack.clear();
    }

    private void eat(int templateId) throws Exception {
        final InventoryEntry entry = player.inventory().add(itemService.create(templateId));

        new UseObject(service, false).handle(session, new ObjectUseRequest(entry.id(), 0, 0, false));

        assertEquals(0, entry.quantity());
    }

    @Test
    void fruitItem() {
        final Item fruit = itemService.create(90001);
        final Item fire = itemService.create(90002);

        assertInstanceOf(FruitItem.class, fruit);
        assertEquals(SuperType.USABLE, fruit.type().superType());
        assertEquals(2, fruit.effects().size());
        assertNull(((FruitItem) fruit).element());
        assertEquals(10, ((FruitItem) fruit).bonus().get(Characteristic.STRENGTH));

        // The element is shown with effect 700 and the element name as text
        assertEquals(1, fire.effects().size());
        assertEquals(Effect.CHANGE_ATTACK_ELEMENT, fire.effects().get(0).toTemplate().effect());
        assertEquals(99, fire.effects().get(0).toTemplate().min());
        assertEquals("Feu", fire.effects().get(0).toTemplate().text());
        assertEquals(0, ((FruitItem) fire).specials().size());
        assertEquals(Element.FIRE, ((FruitItem) fire).element());

        final FruitItem initiative = (FruitItem) itemService.create(90003);
        assertEquals(1, initiative.specials().size());
        assertEquals(2, initiative.effects().size());
    }

    @Test
    void disabledByDefault() throws Exception {
        final UsableFactory factory = new UsableFactory(container.get(EffectToUseMapping.class), container.get(EffectToSpecialMapping.class));
        final ItemTemplate template = container.get(fr.quatrevieux.araknemu.data.world.repository.item.ItemTemplateRepository.class).get(90001);
        final ItemType type = new ItemType(42, "Friandise", SuperType.USABLE, null);

        assertInstanceOf(UsableItem.class, factory.create(template, type, null, false));

        final UsableFactory enabled = new UsableFactory(
            container.get(EffectToUseMapping.class),
            container.get(EffectToSpecialMapping.class),
            container.get(EffectToCharacteristicMapping.class),
            () -> 42
        );

        assertInstanceOf(FruitItem.class, enabled.create(template, type, null, false));
        assertInstanceOf(UsableItem.class, enabled.create(template, new ItemType(12, "Potion", SuperType.USABLE, null), null, false));
    }

    @Test
    void eatGivesPermanentBonus() throws Exception {
        final int strength = player.player().properties().characteristics().get(Characteristic.STRENGTH);
        final int maxLife = player.player().properties().life().max();

        eat(90001);

        assertEquals(strength + 10, player.player().properties().characteristics().get(Characteristic.STRENGTH));
        assertEquals(10, player.player().properties().characteristics().feats().get(Characteristic.STRENGTH));
        assertEquals(maxLife + 20, player.player().properties().life().max());
        assertNull(player.player().properties().characteristics().fruitElement());

        final PlayerFruit saved = container.get(PlayerFruitRepository.class).get(PlayerFruit.forPlayer(player.id()));
        assertEquals(90001, saved.itemTemplateId());
        assertEquals(2, saved.effects().size());

        // Shown in the buff bar of the client
        requestStack.assertOne("OAKO" + Integer.toHexString(FruitBuffEntry.ID) + "~15f91~1~14~76#a#0#0#0d0+10,7d#14#0#0#0d0+20");
    }

    @Test
    void initiativeAndBuffBarReplaced() throws Exception {
        final int initiative = player.player().properties().characteristics().initiative();

        eat(90003);

        assertEquals(150, player.player().properties().characteristics().specials().get(fr.quatrevieux.araknemu.game.player.characteristic.SpecialEffects.Type.INITIATIVE));

        // Kept when the stuff specials are rebuilt
        player.player().properties().characteristics().rebuildSpecialEffects();
        assertEquals(150, player.player().properties().characteristics().specials().get(fr.quatrevieux.araknemu.game.player.characteristic.SpecialEffects.Type.INITIATIVE));
        assertTrue(player.player().properties().characteristics().initiative() > initiative);

        requestStack.clear();
        eat(90002);

        assertEquals(0, player.player().properties().characteristics().specials().get(fr.quatrevieux.araknemu.game.player.characteristic.SpecialEffects.Type.INITIATIVE));
        requestStack.assertOne("OR" + FruitBuffEntry.ID);
        requestStack.assertOne("OAKO" + Integer.toHexString(FruitBuffEntry.ID) + "~15f92~1~14~2bc#63#0#0#Feu");
    }

    @Test
    void loadSendsTheBuffOnGameJoined() throws Exception {
        eat(90002);
        requestStack.clear();

        service.load(player.player());
        requestStack.assertEmpty();
        // A SimpleListener would replace the logout listener of PlayerService (player never logged out)
        assertFalse(player.player().dispatcher().has(fr.quatrevieux.araknemu.core.event.SimpleListener.class));

        player.player().dispatch(new fr.quatrevieux.araknemu.game.player.event.GameJoined());
        requestStack.assertOne("OAKO" + Integer.toHexString(FruitBuffEntry.ID) + "~15f92~1~14~2bc#63#0#0#Feu");
    }

    @Test
    void eatAnotherFruitReplacesTheBonus() throws Exception {
        final int strength = player.player().properties().characteristics().get(Characteristic.STRENGTH);

        eat(90001);
        eat(90002);

        assertEquals(strength, player.player().properties().characteristics().get(Characteristic.STRENGTH));
        assertEquals(0, player.player().properties().characteristics().feats().get(Characteristic.STRENGTH));
        assertEquals(Element.FIRE, player.player().properties().characteristics().fruitElement());
        assertEquals(90002, container.get(PlayerFruitRepository.class).get(PlayerFruit.forPlayer(player.id())).itemTemplateId());

        eat(90001);

        assertEquals(strength + 10, player.player().properties().characteristics().get(Characteristic.STRENGTH));
        assertNull(player.player().properties().characteristics().fruitElement());
    }

    @Test
    void loadRestoresTheBonusWithFullLife() throws Exception {
        eat(90002);
        eat(90001);

        // Simulate a new login : bonus not yet loaded, life clamped to the max without the fruit
        player.player().properties().characteristics().setFruit(new DefaultCharacteristics(), Collections.emptyList(), null, false);
        player.player().properties().life().reinit(true);
        final int maxWithoutFruit = player.player().properties().life().max();

        service.load(player.player());

        assertEquals(10, player.player().properties().characteristics().feats().get(Characteristic.STRENGTH));
        assertEquals(maxWithoutFruit + 20, player.player().properties().life().max());
        assertEquals(player.player().properties().life().max(), player.player().properties().life().current());
    }

    @Test
    void loadWithoutFruit() {
        service.load(player.player());

        assertEquals(0, player.player().properties().characteristics().feats().get(Characteristic.STRENGTH));
        assertNull(player.player().properties().characteristics().fruitElement());
        assertFalse(container.get(PlayerFruitRepository.class).has(PlayerFruit.forPlayer(player.id())));
    }

    @Test
    void repository() {
        final PlayerFruitRepository repository = container.get(PlayerFruitRepository.class);

        assertFalse(repository.has(PlayerFruit.forPlayer(5)));
        repository.add(new PlayerFruit(5, 90001, Collections.singletonList(new ItemTemplateEffectEntry(Effect.ADD_STRENGTH, 12, 0, 0, ""))));
        repository.add(new PlayerFruit(5, 90002, Collections.emptyList()));

        assertTrue(repository.has(PlayerFruit.forPlayer(5)));
        assertEquals(90002, repository.get(PlayerFruit.forPlayer(5)).itemTemplateId());
        assertEquals(0, repository.get(PlayerFruit.forPlayer(5)).effects().size());

        repository.delete(PlayerFruit.forPlayer(5));
        assertFalse(repository.has(PlayerFruit.forPlayer(5)));
    }
}
