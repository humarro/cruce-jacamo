package cruce.ia;

import java.util.HashMap;
import java.util.Map;
import java.util.Random;
import java.util.SplittableRandom;

import jason.asSemantics.DefaultInternalAction;
import jason.asSemantics.TransitionSystem;
import jason.asSemantics.Unifier;
import jason.asSyntax.NumberTermImpl;
import jason.asSyntax.NumberTerm;
import jason.asSyntax.Term;

/**
 * cruce.ia.azar(Semilla, X): X es un número uniforme en [0, 1) de un generador propio de cada agente,
 * iniciado con su nombre y la semilla de la ejecución, para que las estrategias mixtas sean reproducibles.
 * SplittableRandom mezcla los bits de la semilla: los nombres de los vehículos dan valores casi consecutivos, con los
 * que Random devuelve casi el mismo primer número y los agentes dejarían de decidir de forma independiente.
 */
public class azar extends DefaultInternalAction {
    private static final Map<String, Random> GEN = new HashMap<>();

    @Override
    public Object execute(TransitionSystem ts, Unifier un, Term[] args) throws Exception {
        String ag = ts.getAgArch().getAgName();
        long semilla = (long) ((NumberTerm) args[0]).solve();
        Random r;
        synchronized (GEN) {
            r = GEN.computeIfAbsent(ag + "#" + semilla,
                k -> new Random(new SplittableRandom(semilla * 1_000_003L + ag.hashCode()).nextLong()));
        }
        double x;
        synchronized (r) { x = r.nextDouble(); }
        return un.unifies(args[1], new NumberTermImpl(x));
    }
}
