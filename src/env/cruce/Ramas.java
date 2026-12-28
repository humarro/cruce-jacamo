package cruce;

import jason.asSyntax.Atom;

/** Geometría del cruce: cuatro ramas de un carril y solo movimientos de frente (apartado 1.2). */
public final class Ramas {
    public static final String[] NOMBRES = {"norte", "este", "sur", "oeste"};
    public static final Atom[] ATOMOS = {new Atom("norte"), new Atom("este"), new Atom("sur"), new Atom("oeste")};

    private Ramas() {}

    /** 0 = eje Norte-Sur, 1 = eje Este-Oeste. */
    public static int eje(int rama) { return rama % 2; }

    /** Las trayectorias de dos ramas se cortan si son perpendiculares. */
    public static boolean perpendiculares(int a, int b) { return eje(a) != eje(b); }

    /** Rama situada a la derecha de quien llega por 'rama' (Este tiene prioridad sobre Sur, Norte sobre Este...). */
    public static int derecha(int rama) { return (rama + 3) % 4; }

    public static int indice(String nombre) {
        for (int i = 0; i < 4; i++) if (NOMBRES[i].equals(nombre)) return i;
        throw new IllegalArgumentException("rama desconocida: " + nombre);
    }
}
