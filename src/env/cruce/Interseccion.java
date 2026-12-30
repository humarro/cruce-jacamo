package cruce;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

import cartago.Artifact;
import cartago.ArtifactId;
import cartago.INTERNAL_OPERATION;
import cartago.OPERATION;
import cartago.ObsProperty;
import cartago.OpFeedbackParam;
import cartago.OperationException;
import jason.asSyntax.Atom;

/**
 * Cruce físico (apartado 4.4 b). Hace de reloj de la simulación: en cada ronda pide las llegadas a
 * GeneradorTrafico, las asigna a vehículos libres de la población, actualiza GestorInterseccion,
 * publica el estado, espera las decisiones de las cabezas activas y resuelve la ronda.
 * No evalúa utilidades: la matriz está en cada agente. Los costes que declara un vehículo al unirse solo se usan
 * para medir el coste social y para la fase del óptimo de referencia.
 */
public class Interseccion extends Artifact {

    // ---- parámetros
    private String modo;            // puro, reputacion, subasta, semaforo, optimo
    private boolean norma;          // prioridad a la derecha
    private boolean impaciencia;    // w_i(tau) = w_i (1 + tau)
    private int rondas, poblacion;
    private long esperaMaxMs = 3000;

    // ---- estado del cruce
    @SuppressWarnings("unchecked")
    private final ArrayDeque<String>[] cola = new ArrayDeque[4];
    private final String[] cabeza = new String[4];
    private final int[] orden = new int[4];          // ronda en la que llegó a la cabeza
    private final List<String> libres = new ArrayList<>();
    private final Map<String, Vehiculo> veh = new LinkedHashMap<>();
    private final Map<String, Boolean> decisiones = new HashMap<>();
    private final List<String> esperadas = new ArrayList<>();
    private int ronda = 0;
    private Random rng;

    // ---- propiedades observables
    private ObsProperty pRonda;
    private final ObsProperty[] pCabeza = new ObsProperty[4];
    private final ObsProperty[] pCola = new ObsProperty[4];
    private final int[] ordenPublicado = {-1, -1, -1, -1};
    @SuppressWarnings("unchecked")
    private final List<String>[] colaPublicada = new List[] {List.of(), List.of(), List.of(), List.of()};

    // ---- métricas agregadas
    private long viajes, vehColision, conflictos, sanciones, perdidas, timeouts, decisionesTot, decisionesConflicto, cumplen;
    private long bloqueos;          // rondas con cabezas activas en los dos ejes en las que nadie cruza
    private long paradas;           // veces que se han detenido los vehículos que ya han cruzado (aproxima el consumo)
    private double costeEspera, costeColisiones;
    private long retrasoTotal;
    private int tauMax;

    private ArtifactId trafico, reputacion, gestor, logger;

    private static final class Vehiculo {
        double w, c; String perfil;     // w y c: costes que declara al unirse
        int rama = -1, llegada, llegadaCabeza; double coste; int sanciones, paradas;
    }

    void init(Object modoObj, Object norma, Object impaciencia, Object rondas, Object poblacion, Object semillaObj) {
        this.modo = modoObj.toString(); this.norma = Boolean.parseBoolean(norma.toString());
        this.impaciencia = Boolean.parseBoolean(impaciencia.toString());
        this.rondas = ((Number) rondas).intValue(); this.poblacion = ((Number) poblacion).intValue();
        int semilla = ((Number) semillaObj).intValue();
        rng = new Random(semilla * 104729L + 3);
        for (int i = 0; i < 4; i++) {
            cola[i] = new ArrayDeque<>();
            orden[i] = -1;
            pCabeza[i] = defineObsProperty("cabeza", Ramas.ATOMOS[i], -1);
            pCola[i] = defineObsProperty("cola", Ramas.ATOMOS[i], (Object) new Object[0]);
        }
        defineObsProperty("config", new Atom(modo), new Atom(String.valueOf(this.norma)), new Atom(String.valueOf(this.impaciencia)));
        pRonda = defineObsProperty("ronda", 0);
    }

    // ------------------------------------------------------------------ operaciones de los agentes

    /** El vehículo se une a la población libre y declara sus costes. Cuando está toda la población, empieza la simulación. */
    @OPERATION
    void unirse(double w, double c, Object perfil) {
        String id = getCurrentOpAgentId().getAgentName();
        Vehiculo v = new Vehiculo();
        v.w = w; v.c = c; v.perfil = perfil.toString();
        veh.put(id, v);
        libres.add(id);
        if (veh.size() == poblacion) {
            Collections.sort(libres); // orden fijo: el de registro depende de los hilos de los agentes
            execInternalOp("ciclo");
        }
    }

    @OPERATION
    void ceder() { decidir(false); }

    @OPERATION
    void cruzar() { decidir(true); }

    private void decidir(boolean cruza) {
        String id = getCurrentOpAgentId().getAgentName();
        if (!esperadas.contains(id) || decisiones.containsKey(id)) {
            failed("no le corresponde decidir en la ronda " + ronda);
            return;
        }
        decisiones.put(id, cruza);
    }

    // ------------------------------------------------------------------ reloj de la simulación

    @INTERNAL_OPERATION
    void ciclo() {
        try {
            trafico = lookupArtifact("trafico");
            gestor = lookupArtifact("gestor");
            logger = lookupArtifact("logger");
            if (modo.equals("reputacion")) reputacion = lookupArtifact("reputacion");
        } catch (OperationException e) {
            failed("faltan artefactos: " + e.getMessage());
            return;
        }
        for (ronda = 1; ronda <= rondas; ronda++) {
            asignarLlegadas();
            for (int i = 0; i < 4; i++) {
                if (cabeza[i] == null && !cola[i].isEmpty()) {
                    cabeza[i] = cola[i].peek();
                    orden[i] = ronda;
                    veh.get(cabeza[i]).llegadaCabeza = ronda;
                }
            }
            esperadas.clear();
            decisiones.clear();
            double[] costeEje = new double[2];
            for (int i = 0; i < 4; i++) {
                if (activa(i)) {
                    esperadas.add(cabeza[i]);
                    costeEje[Ramas.eje(i)] += coste(cabeza[i], ronda - orden[i]);
                }
            }
            try {
                execLinkedOp(gestor, "actualizarFase", ronda, costeEje[0], costeEje[1]);
            } catch (OperationException e) { /* sin gestor */ }
            publicar();
            long inicio = System.currentTimeMillis();
            while (decisiones.size() < esperadas.size() && System.currentTimeMillis() - inicio < esperaMaxMs) {
                await_time(1);
            }
            resolverRonda();
            await_time(2); // deja a los agentes procesar las señales antes de la ronda siguiente
        }
        exportar();
        defineObsProperty("fin", true);
    }

    private boolean activa(int i) { return cabeza[i] != null && orden[i] < ronda; }

    private double coste(String id, int tau) {
        Vehiculo v = veh.get(id);
        return impaciencia ? v.w * (1 + tau) : v.w;
    }

    private void asignarLlegadas() {
        OpFeedbackParam<int[]> res = new OpFeedbackParam<>();
        try {
            execLinkedOp(trafico, "llegadas", ronda, res);
        } catch (OperationException e) {
            return;
        }
        int[] n = res.get();
        for (int i = 0; i < 4; i++) {
            for (int k = 0; k < n[i]; k++) {
                if (libres.isEmpty()) { perdidas++; continue; }
                String id = libres.remove(rng.nextInt(libres.size()));
                Vehiculo v = veh.get(id);
                v.rama = i; v.llegada = ronda; v.coste = 0; v.sanciones = 0;
                v.paradas = cola[i].size(); // avanza puesto a puesto: se detiene una vez por cada vehículo que tiene delante
                cola[i].add(id);
            }
        }
    }

    /** Publica el estado; solo actualiza las propiedades que cambian, para no generar eventos inútiles en los agentes. */
    private void publicar() {
        for (int i = 0; i < 4; i++) {
            int o = cabeza[i] == null ? -1 : orden[i];
            if (o != ordenPublicado[i]) {
                pCabeza[i].updateValues(Ramas.ATOMOS[i], o);
                ordenPublicado[i] = o;
            }
            List<String> actual = new ArrayList<>(cola[i]);
            if (!actual.equals(colaPublicada[i])) {
                Object[] l = new Object[actual.size()];
                for (int k = 0; k < l.length; k++) l[k] = new Atom(actual.get(k));
                pCola[i].updateValues(Ramas.ATOMOS[i], (Object) l);
                colaPublicada[i] = actual;
            }
        }
        pRonda.updateValue(ronda);
    }

    /** Posición de prioridad de la cabeza de la rama i (apartado 2.2.9): +1, -1 o 0. */
    private int rho(int i) {
        int presentes = 0;
        for (int j = 0; j < 4; j++) if (cabeza[j] != null) presentes++;
        if (presentes == 4) return 0;
        return cabeza[Ramas.derecha(i)] != null ? -1 : 1;
    }

    private void resolverRonda() {
        for (String id : esperadas) {
            if (!decisiones.containsKey(id)) { decisiones.put(id, false); timeouts++; }
        }
        int cabezas = 0;
        for (int i = 0; i < 4; i++) if (cabeza[i] != null) cabezas++;
        List<Integer> cruzan = new ArrayList<>();
        boolean[] eje = new boolean[2], ejeActivo = new boolean[2];
        for (int i = 0; i < 4; i++) {
            if (!activa(i)) continue;
            ejeActivo[Ramas.eje(i)] = true;
            if (decisiones.get(cabeza[i])) { cruzan.add(i); eje[Ramas.eje(i)] = true; }
        }
        boolean bloqueo = ejeActivo[0] && ejeActivo[1] && cruzan.isEmpty();
        if (bloqueo) bloqueos++;
        boolean choque = eje[0] && eje[1];
        if (choque) {
            int ns = 0, eo = 0;
            for (int i : cruzan) { if (Ramas.eje(i) == 0) ns++; else eo++; }
            conflictos += (long) ns * eo;
        }

        // decisiones, sanciones y reputación. Las señales llevan la ronda en la que ocurren: un agente puede procesarlas
        // cuando ya se ha publicado la siguiente
        List<Integer> salen = new ArrayList<>();
        for (int i = 0; i < 4; i++) {
            if (!activa(i)) continue;
            String id = cabeza[i];
            Vehiculo v = veh.get(id);
            int tau = ronda - orden[i];
            double w = coste(id, tau);
            boolean cruza = decisiones.get(id);
            int r = norma ? rho(i) : 0;
            int rivales = 0;
            boolean llegoAntesRival = false;
            for (int j = 0; j < 4; j++) {
                if (j != i && activa(j) && Ramas.perpendiculares(i, j)) {
                    rivales++;
                    if (orden[j] < orden[i]) llegoAntesRival = true;
                }
            }
            boolean controlExterno = modo.equals("semaforo") || modo.equals("optimo");
            boolean incumple = controlExterno ? false : (norma && r != 0 ? r == -1 : llegoAntesRival);
            boolean cumplio = !(cruza && incumple);
            boolean sancion = cruza && norma && r == -1;
            // posición según la regla de paso: debe ceder (-1), tiene paso (1) o la regla no decide (0)
            boolean empate = false;
            for (int j = 0; j < 4; j++) if (activa(j) && Ramas.perpendiculares(i, j) && orden[j] == orden[i]) empate = true;
            int posicion = norma && r != 0 ? r : (llegoAntesRival ? -1 : (rivales == 0 || empate ? 0 : 1));
            String resultado;
            decisionesTot++;
            if (rivales > 0) { decisionesConflicto++; if (cumplio) cumplen++; }
            if (cruza) {
                resultado = choque ? "colision" : "cruce";
                if (sancion) { sanciones++; v.sanciones++; signal("sancion", new Atom(id), Ramas.ATOMOS[i], ronda); }
                salen.add(i);
            } else {
                resultado = "espera";
                if (tau == 1) v.paradas++; // se detiene en la cabeza; si vuelve a ceder, ya estaba parado
                v.coste += w;
                costeEspera += w;
                tauMax = Math.max(tauMax, tau);
            }
            if (reputacion != null) {
                try { execLinkedOp(reputacion, "registrar", id, cumplio); } catch (OperationException e) { }
            }
            log("decisiones", ronda + "," + id + "," + v.perfil + "," + Ramas.NOMBRES[i] + "," + tau + "," + w + "," + r + ","
                + rivales + "," + cabezas + "," + (cruza ? "cruzar" : "ceder") + "," + resultado + "," + (sancion ? 1 : 0) + "," + (cumplio ? 1 : 0) + "," + posicion);
        }

        // señales de cruce y colisión, y salida del cruce
        if (choque) {
            for (int a : cruzan) for (int b : cruzan)
                if (a < b && Ramas.perpendiculares(a, b)) signal("colision", new Atom(cabeza[a]), new Atom(cabeza[b]), ronda);
        }
        for (int i : salen) {
            String id = cabeza[i];
            Vehiculo v = veh.get(id);
            if (!choque) signal("cruce", new Atom(id));
            int retraso = ronda - v.llegada - 1;
            viajes++;
            retrasoTotal += retraso;
            paradas += v.paradas;
            if (choque) { vehColision++; costeColisiones += v.c; }
            log("viajes", id + "," + v.perfil + "," + Ramas.NOMBRES[i] + "," + v.llegada + "," + v.llegadaCabeza + "," + ronda + ","
                + retraso + "," + v.coste + "," + (choque ? 1 : 0) + "," + v.sanciones + "," + v.paradas);
            cola[i].poll();
            cabeza[i] = null;
            orden[i] = -1;
            v.rama = -1;
            libres.add(id);
        }

        // los vehículos que esperan detrás de la cabeza también pagan su coste base
        for (int i = 0; i < 4; i++) {
            boolean primero = true;
            for (String id : cola[i]) {
                if (primero) { primero = false; continue; }
                Vehiculo v = veh.get(id);
                v.coste += v.w;
                costeEspera += v.w;
            }
        }
        log("rondas", ronda + "," + cabezas + "," + esperadas.size() + "," + cruzan.size() + "," + (choque ? 1 : 0) + "," + (bloqueo ? 1 : 0));
    }

    private void log(String tipo, String linea) {
        try { execLinkedOp(logger, "registrar", tipo, linea); } catch (OperationException e) { }
    }

    private void exportar() {
        int enSistema = 0;
        for (int i = 0; i < 4; i++) enSistema += cola[i].size();
        double costeSocial = costeEspera + costeColisiones;
        double cMedio = veh.values().stream().mapToDouble(v -> v.c).average().orElse(0);
        String cab = "modo,norma,C,impaciencia,rondas,poblacion,viajes,veh_colision,conflictos,sanciones,coste_espera,coste_social,"
            + "retraso_medio,tau_max,decisiones,decisiones_conflicto,cumplimiento,perdidas,timeouts,en_sistema,bloqueos,paradas";
        String fila = modo + "," + norma + "," + cMedio + "," + impaciencia + "," + rondas + "," + poblacion + "," + viajes + ","
            + vehColision + "," + conflictos + "," + sanciones + "," + costeEspera + "," + costeSocial + ","
            + (viajes == 0 ? 0 : (double) retrasoTotal / viajes) + "," + tauMax + "," + decisionesTot + "," + decisionesConflicto + ","
            + (decisionesConflicto == 0 ? 1.0 : (double) cumplen / decisionesConflicto) + "," + perdidas + "," + timeouts + "," + enSistema
            + "," + bloqueos + "," + paradas;
        try { execLinkedOp(logger, "exportarMetricas", cab, fila); } catch (OperationException e) { }
    }
}
