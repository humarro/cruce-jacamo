package cruce;

import java.util.HashMap;
import java.util.Map;

import cartago.Artifact;
import cartago.LINK;
import cartago.OPERATION;
import cartago.OpFeedbackParam;

/**
 * Historial público de cumplimiento de la regla de paso (apartado 2.3.8).
 * R_j(t+1) = alpha * R_j(t) + (1 - alpha) * I(j respeta la regla).
 */
public class Reputacion extends Artifact {

    private double alpha;
    private double inicial;
    private final Map<String, Double> indice = new HashMap<>();
    private long registros = 0, consultas = 0;

    void init(Object alpha, Object inicial) {
        this.alpha = ((Number) alpha).doubleValue();
        this.inicial = ((Number) inicial).doubleValue();
        defineObsProperty("parametros_reputacion", alpha, inicial);
    }

    /** Lo invoca Interseccion al resolver cada ronda, para cada vehículo que ha decidido. */
    @LINK
    void registrar(String id, boolean cumplio) {
        double r = indice.getOrDefault(id, inicial);
        indice.put(id, alpha * r + (1 - alpha) * (cumplio ? 1.0 : 0.0));
        registros++;
    }

    /** Consulta V2I de un vehículo sobre el índice de un rival. */
    @OPERATION
    void consultar(Object id, OpFeedbackParam<Double> r) {
        consultas++;
        r.set(indice.getOrDefault(id.toString(), inicial));
    }

    @LINK
    void estadisticas(OpFeedbackParam<long[]> res) {
        res.set(new long[] {registros, consultas});
    }
}
