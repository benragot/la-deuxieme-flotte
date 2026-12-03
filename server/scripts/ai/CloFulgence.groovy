import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Les Clochers Engloutis (flavors/flotte/content/clochers-engloutis.json, champ "ai").
 * Boss Père Fulgence le Carillonneur : Vêpres Tardives (bouclier et dommages) sous 70 %% de vie, appelle un corbeau
 * s'il a moins de 2 alliés, frappe au Battant au contact, sinon attire à la Volée de Bourdon, puis s'approche.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class CloFulgence extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    CloFulgence(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        whether({ fighter().life().current() * 100 < fighter().life().max() * 70 }) {
            boostSelf(simulator)
        }
        whether({ helper().allies().count() < 2 }) {
            invoke(simulator)
        }
        // Depuis la case actuelle d'abord : après une attirance, la cible est déjà à portée de Battant.
        attack(simulator)
        attackFromBestCell(simulator)
        moveNearEnemy()
    }
}
