package cruce;

import java.util.Random;

import cartago.Artifact;
import cartago.LINK;
import cartago.OPERATION;
import cartago.OpFeedbackParam;

/**
 * Genera las llegadas de cada rama como procesos de Poisson independientes.
 * Parámetro lambdas: una intensidad común ("0.1") o una por rama en el orden
 * norte, este, sur, oeste ("0.15,0.05,0.15,0.05").
 */
public class GeneradorTrafico extends Artifact {

    private double[] lambda = new double[4];
    private Random rng;
    private long generadas = 0;

    void init(Object lambdas, Object semilla) {
        iniciar(lambdas, semilla);
    }

    @OPERATION
    void iniciar(Object lambdasObj, Object semillaObj) {
        int semilla = ((Number) semillaObj).intValue();
        String lambdas = lambdasObj.toString();
        String[] p = lambdas.split(",");
        for (int i = 0; i < 4; i++) lambda[i] = Double.parseDouble(p[p.length == 1 ? 0 : i].trim());
        rng = new Random(semilla * 7919L + 17);
        defineObsProperty("lambda", lambdas);
    }

    /** Número de llegadas de cada rama en la ronda t (operación enlazada que invoca Interseccion). */
    @LINK
    void llegadas(int t, OpFeedbackParam<int[]> res) {
        int[] n = new int[4];
        for (int i = 0; i < 4; i++) {
            n[i] = poisson(lambda[i]);
            generadas += n[i];
        }
        res.set(n);
    }

    private int poisson(double l) {
        double limite = Math.exp(-l), p = 1.0;
        int k = 0;
        do { k++; p *= rng.nextDouble(); } while (p > limite);
        return k - 1;
    }
}
