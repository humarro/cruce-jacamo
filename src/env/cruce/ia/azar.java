package cruce.ia;

import java.util.HashMap;
import java.util.Map;
import java.util.Random;

import jason.asSemantics.DefaultInternalAction;
import jason.asSemantics.TransitionSystem;
import jason.asSemantics.Unifier;
import jason.asSyntax.NumberTermImpl;
import jason.asSyntax.NumberTerm;
import jason.asSyntax.Term;

/**
 * cruce.ia.azar(Semilla, X): X es un número uniforme en [0, 1) de un generador propio de cada agente,
 * iniciado con su nombre y la semilla de la ejecución, para que las estrategias mixtas sean reproducibles.
 */
public class azar extends DefaultInternalAction {
    private static final Map<String, Random> GEN = new HashMap<>();

    @Override
    public Object execute(TransitionSystem ts, Unifier un, Term[] args) throws Exception {
        String ag = ts.getAgArch().getAgName();
        long semilla = (long) ((NumberTerm) args[0]).solve();
        Random r;
        synchronized (GEN) {
            r = GEN.computeIfAbsent(ag + "#" + semilla, k -> new Random(semilla * 1_000_003L + ag.hashCode()));
        }
        double x;
        synchronized (r) { x = r.nextDouble(); }
        return un.unifies(args[1], new NumberTermImpl(x));
    }
}
