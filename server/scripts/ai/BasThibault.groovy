import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Le Bastion du Tampon Humide (flavors/flotte/content/bastion-du-tampon-humide.json, champ "ai").
 * Boss Grand Huissier Thibault : Majoration de Retard (dommages + bouclier) sous 80 %% de vie, convoque un Rat
 * d'Archives s'il a moins de 2 alliés, puis frappe depuis la meilleure case et reste au contact.
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class BasThibault extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    BasThibault(Simulator simulator) {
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
        attackFromBestCell(simulator)
        moveNearEnemy()
    }
}
