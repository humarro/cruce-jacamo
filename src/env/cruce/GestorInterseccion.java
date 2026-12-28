package cruce;

import cartago.Artifact;
import cartago.LINK;
import cartago.ObsProperty;
import jason.asSyntax.Atom;

/**
 * Lógica de la RSU en los modos con control externo.
 * semaforo: semáforo virtual de dos fases de duracionFase rondas cada una (línea base).
 * optimo: coordinador ideal que da paso al eje con mayor coste de espera (referencia para el PoA empírico).
 * ninguno: el artefacto no interviene.
 */
public class GestorInterseccion extends Artifact {

    private static final Atom NS = new Atom("ns"), EO = new Atom("eo"), NINGUNA = new Atom("ninguna");
    private String modo;
    private int duracionFase;
    private int faseActual = 0; // 0 = ns, 1 = eo
    private ObsProperty fase;

    void init(String modo, Object duracionFase) {
        this.modo = modo;
        this.duracionFase = ((Number) duracionFase).intValue();
        fase = defineObsProperty("fase", modo.equals("ninguno") ? NINGUNA : NS);
    }

    /** Lo invoca Interseccion al empezar cada ronda, antes de publicarla. */
    @LINK
    void actualizarFase(int ronda, double costeNS, double costeEO) {
        if (modo.equals("semaforo")) {
            faseActual = ((ronda - 1) / duracionFase) % 2;
        } else if (modo.equals("optimo")) {
            if (costeNS > costeEO) faseActual = 0;
            else if (costeEO > costeNS) faseActual = 1;
            // empate: se mantiene la fase anterior
        } else {
            return;
        }
        fase.updateValue(faseActual == 0 ? NS : EO);
    }
}
