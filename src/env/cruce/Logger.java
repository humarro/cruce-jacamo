package cruce;

import java.io.File;
import java.io.FileWriter;
import java.io.IOException;
import java.io.PrintWriter;
import java.util.HashMap;
import java.util.Map;

import cartago.Artifact;
import cartago.LINK;
import cartago.OPERATION;

/**
 * Registra los eventos de la simulación en ficheros CSV dentro de la carpeta de resultados:
 * decisiones.csv, viajes.csv, eventos.csv y resumen.csv (una fila por ejecución).
 * Cuenta además el número y el tamaño de los mensajes V2V.
 */
public class Logger extends Artifact {

    private String carpeta, etiqueta;
    private final Map<String, PrintWriter> ficheros = new HashMap<>();
    private long mensajes = 0, bytes = 0;

    private static final Map<String, String> CABECERAS = Map.of(
        "decisiones", "etiqueta,ronda,agente,perfil,rama,tau,w,rho,rivales_activos,cabezas,accion,resultado,sancion,cumplio,posicion",
        "viajes", "etiqueta,agente,perfil,rama,llegada,cabeza,salida,retraso,coste_espera,colision,sanciones,paradas",
        "eventos", "etiqueta,ronda,agente,tipo,valor",
        "rondas", "etiqueta,ronda,cabezas,activas,cruzan,choque,bloqueo");

    void init(String carpeta, String etiqueta) {
        this.carpeta = carpeta;
        this.etiqueta = etiqueta;
        new File(carpeta).mkdirs();
    }

    private PrintWriter fichero(String tipo) {
        return ficheros.computeIfAbsent(tipo, k -> {
            try {
                File f = new File(carpeta, k + ".csv");
                boolean nuevo = !f.exists();
                PrintWriter w = new PrintWriter(new FileWriter(f, true));
                if (nuevo && CABECERAS.containsKey(k)) w.println(CABECERAS.get(k));
                return w;
            } catch (IOException e) {
                throw new RuntimeException(e);
            }
        });
    }

    /** Registro de un evento de un tipo (decisiones, viajes o eventos) por parte de otro artefacto. */
    @LINK
    void registrar(String tipo, String linea) {
        fichero(tipo).println(etiqueta + "," + linea);
    }

    /** Lo invocan los vehículos: cambio de rol u otros eventos del agente. */
    @OPERATION
    void registrarEvento(int ronda, String tipo, Object valor) {
        fichero("eventos").println(etiqueta + "," + ronda + "," + getCurrentOpAgentId().getAgentName() + "," + tipo + "," + valor);
    }

    /** Lo invocan los vehículos cada vez que difunden un mensaje V2V. */
    @OPERATION
    void registrarMensaje(int tamano) {
        mensajes++;
        bytes += tamano;
    }

    /** Escribe la fila de resumen de la ejecución y cierra los ficheros. */
    @LINK
    void exportarMetricas(String cabecera, String fila) {
        File f = new File(carpeta, "resumen.csv");
        boolean nuevo = !f.exists();
        try (PrintWriter w = new PrintWriter(new FileWriter(f, true))) {
            if (nuevo) w.println("etiqueta," + cabecera + ",mensajes,bytes_mensajes");
            w.println(etiqueta + "," + fila + "," + mensajes + "," + bytes);
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
        for (PrintWriter w : ficheros.values()) w.close();
        ficheros.clear();
    }
}
