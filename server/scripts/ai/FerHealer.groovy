import fr.quatrevieux.araknemu.game.fight.ai.action.util.CastSpell
import fr.quatrevieux.araknemu.game.fight.ai.factory.scripting.AbstractScriptingAiBuilderFactory
import fr.quatrevieux.araknemu.game.fight.ai.simulation.Simulator

/*
 * La Deuxième Flotte - Île de la Ferraille (flavors/flotte/content/ile-de-la-ferraille.json, champ "ai").
 * Soigneur (Marmite qui Fuit) : soigne un allié sous 65 %% de vie, repousse au contact, sinon vapeur à distance et recule.
 * Seul survivant, il ne fuit plus : avec plus de PM que le joueur, il rendait le combat interminable (3/12, boss de l'île 8).
 * Pipeline : chaque action est tentée dans l'ordre, la première possible est jouée, puis on recommence.
 */
class FerHealer extends AbstractScriptingAiBuilderFactory {
    final Simulator simulator

    FerHealer(Simulator simulator) {
        this.simulator = simulator
    }

    @Override
    protected void configure() {
        whether({
            fighter().life().current() * 100 < fighter().life().max() * 65
                || helper().allies().stream().anyMatch { it.life().current() * 100 < it.life().max() * 65 }
        }) {
            heal(simulator)
        }
        whether({ helper().allies().stream().findAny().isPresent() }) {
            whether({ helper().enemies().adjacent().findAny().isPresent() }) {
                attack(simulator)
                moveFarEnemies()
                otherwise {
                    attackFromBestCell(simulator)
                    moveFarEnemies()
                }
            }
            otherwise {
                attackFromBestCell(simulator)
                moveNearEnemy()
            }
        }
    }
}
