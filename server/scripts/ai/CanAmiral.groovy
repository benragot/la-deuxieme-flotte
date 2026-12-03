import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - La Canopée des Mâts Pendus (flavors/flotte/content/canopee-des-mats-pendus.json, champ "ai").
 * Boss Amiral Borgne-des-Deux-Yeux : boost sous 80 %% de vie, appelle une Vigie s'il a moins de 2 alliés, harponne
 * (Harpon de Vergue : attire) tant que personne n'est au contact, puis frappe et s'approche.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class CanAmiral extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    CanAmiral(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        whether({ fighter().life().current() * 100 < fighter().life().max() * 80 }) {
            boostSelf(simulator)
        }
        whether({ helper().allies().count() < 2 }) {
            invoke(simulator)
        }
        // Sans effet si un ennemi est déjà au contact (AttractEnemy#valid)
        attractEnemy()
        attackFromBestCell(simulator)
        moveNearEnemy()
    }
}
