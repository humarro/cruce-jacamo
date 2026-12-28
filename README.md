# Cruce inteligente con vehículos autónomos (JaCaMo)

Sistema multiagente que simula un cruce de cuatro ramas sin semáforos en el que cada vehículo autónomo decide, ronda a ronda, si **cede** o **cruza**. Compara el juego sin coordinación con tres mecanismos (norma de prioridad a la derecha, reputación y subasta de segundo precio), con un semáforo fijo como línea base y un coordinador óptimo como referencia.

Proyecto de Multiagent Systems Foundations.

## Estructura

| Ruta | Contenido |
|---|---|
| `cruce.jcm` | Proyecto JaCaMo de ejemplo (40 vehículos, modo con reputación) |
| `src/agt/vehiculo.asl` | Agente vehículo: percepción, comunicación, decisión y cambio de rol |
| `src/agt/monitor.asl` | Agente auxiliar que detiene el sistema al terminar |
| `src/env/cruce/` | Artefactos CArtAgO: `Interseccion`, `GeneradorTrafico`, `GestorInterseccion`, `Reputacion`, `Logger` |
| `src/org/org.xml` | Organización Moise: roles `cumplidor` e `incumplidor` y norma de prioridad |
| `experimentos/simular.py` | Genera el `.jcm` de una configuración y la ejecuta |
| `experimentos/plan.py` | Plan experimental completo: escenarios 1 a 4, 10 semillas |
| `experimentos/analizar.py`, `graficas.py` | Métricas y figuras de la memoria |
| `experimentos/datos/` | Métricas de las 470 simulaciones y su resumen (media e IC del 95 %) |

## Requisitos

Java 21 (JDK) y, para los experimentos, Python 3.10 o posterior con numpy, pandas, scipy y matplotlib.

## Ejecución

No hace falta instalar Gradle: el lanzador incluido (`gradlew`) lo descarga la primera vez.

```bash
.\gradlew.bat run           # Windows: ejecuta cruce.jcm
./gradlew run               # Linux y Mac
```

Para lanzar una configuración concreta:

```bash
./gradlew copiarLibs        # en Windows, .\gradlew.bat copiarLibs; copia las dependencias a lib/ (solo la primera vez)
python3 experimentos/simular.py --compilar --modo subasta --cw 20 --rondas 500
```

Para repetir todos los experimentos (unas 2 horas con 2 procesos; se puede interrumpir y reanudar):

```bash
python3 experimentos/plan.py 2
python3 experimentos/analizar.py
python3 experimentos/graficas.py
```

Modos: `puro`, `reputacion`, `subasta`, `semaforo`, `optimo`. La opción `--norma` activa la prioridad a la derecha. Los CSV se guardan en `resultados/`. La misma semilla produce las mismas decisiones, salvo cuando hay incumplidores iniciales: el momento de su cambio de rol puede variar una ronda según la carga del ordenador.
