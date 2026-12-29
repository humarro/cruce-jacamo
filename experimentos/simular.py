"""Genera el fichero .jcm de una configuración y ejecuta la simulación JaCaMo.

Uso como módulo:  ejecutar(Config(...))
Uso desde la línea de comandos:  python3 experimentos/simular.py --modo puro --cw 20 --rondas 500
"""
import argparse
import os
import random
import subprocess
import sys
from dataclasses import dataclass, field

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@dataclass
class Config:
    etiqueta: str = "prueba"
    modo: str = "puro"              # puro, reputacion, subasta, semaforo, optimo
    norma: bool = False
    cw: float = 20.0                # C / w (con w = 1, C = cw)
    F: float = 2.0
    impaciencia: bool = True
    rondas: int = 2000
    poblacion: int = 40
    lam: str = "0.1"
    semilla: int = 1
    perfiles: dict = field(default_factory=lambda: {"egoista": 1.0})
    incumplidores: float = 0.0      # fracción inicial de vehículos con rol incumplidor
    w_uniforme: bool = False        # w_i ~ U[1, 10] (experimentos de la subasta)
    carpeta: str = "resultados/prueba"

    def gestor(self):
        return self.modo if self.modo in ("semaforo", "optimo") else "ninguno"


def poblacion(cfg):
    """Lista de (nombre, perfil, w, rol) reproducible a partir de la semilla."""
    rng = random.Random(cfg.semilla * 31 + 7)
    n = cfg.poblacion
    perfiles = []
    for p, f in cfg.perfiles.items():
        perfiles += [p] * round(f * n)
    while len(perfiles) < n:
        perfiles.append(list(cfg.perfiles)[0])
    perfiles = perfiles[:n]
    rng.shuffle(perfiles)
    roles = ["incumplidor"] * round(cfg.incumplidores * n) + ["cumplidor"] * n
    roles = roles[:n]
    rng.shuffle(roles)
    vehs = []
    for i in range(n):
        w = round(rng.uniform(1, 10), 3) if cfg.w_uniforme else 1.0
        vehs.append((f"vehiculo{i + 1}", perfiles[i], w, roles[i]))
    return vehs


def jcm(cfg):
    # con w_i uniforme, C se escala con el coste medio (5,5) para mantener el cociente C/w
    C = cfg.cw * (5.5 if cfg.w_uniforme else 1.0)
    F = cfg.F * (5.5 if cfg.w_uniforme else 1.0)
    b = lambda x: "true" if x else "false"
    agentes = []
    for nombre, perfil, w, rol in poblacion(cfg):
        agentes.append(f"""  agent {nombre} : vehiculo.asl {{
    beliefs: perfil({perfil}), w({w}), c({C}), f({F}), semilla({cfg.semilla})
    focus: cruce.interseccion, cruce.gestor, cruce.reputacion, cruce.logger
    roles: {rol} in g
  }}""")
    return f"""mas cruce {{
{chr(10).join(agentes)}
  agent monitor : monitor.asl {{
    focus: cruce.interseccion
  }}
  workspace cruce {{
    artifact interseccion: cruce.Interseccion("{cfg.modo}", "{b(cfg.norma)}", "{b(cfg.impaciencia)}", {cfg.rondas}, {cfg.poblacion}, {cfg.semilla})
    artifact trafico: cruce.GeneradorTrafico("{cfg.lam}", {cfg.semilla})
    artifact gestor: cruce.GestorInterseccion("{cfg.gestor()}", 10)
    artifact reputacion: cruce.Reputacion(0.8, 0.5)
    artifact logger: cruce.Logger("{cfg.carpeta}", "{cfg.etiqueta}")
  }}
  organisation o : org.xml {{
    group g : cruce
  }}
}}
"""


def classpath():
    lib = os.environ.get("JACAMO_LIB", os.path.join(RAIZ, "lib"))
    jars = sorted(os.path.join(lib, f) for f in os.listdir(lib) if f.endswith(".jar"))
    extra = [os.path.join(RAIZ, "build", "shim"), os.path.join(RAIZ, "build", "classes")]
    return os.pathsep.join(extra + jars)


def compilar():
    fuentes = []
    for d, _, fs in os.walk(os.path.join(RAIZ, "src")):
        fuentes += [os.path.join(d, f) for f in fs if f.endswith(".java")]
    os.makedirs(os.path.join(RAIZ, "build", "classes"), exist_ok=True)
    subprocess.run(["javac", "-nowarn", "-encoding", "UTF-8", "-cp", classpath(), "-d",
                    os.path.join(RAIZ, "build", "classes")] + fuentes, check=True)


def ejecutar(cfg, timeout=1800, verbose=False):
    os.makedirs(os.path.join(RAIZ, "build", "jcm"), exist_ok=True)
    fichero = os.path.join(RAIZ, "build", "jcm", f"{cfg.etiqueta}.jcm")
    with open(fichero, "w", encoding="utf-8") as f:
        f.write(jcm(cfg))
    env = dict(os.environ, JAVA_TOOL_OPTIONS="")
    cmd = ["java", "-Xss8m", "-Djava.awt.headless=true", "-cp", classpath(), "jacamo.infra.JaCaMoLauncher", fichero]
    r = subprocess.run(cmd, cwd=RAIZ, env=env, capture_output=True, text=True, timeout=timeout)
    if verbose or r.returncode != 0:
        print(r.stdout[-4000:], r.stderr[-4000:])
    return r


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--modo", default="puro")
    a.add_argument("--norma", action="store_true")
    a.add_argument("--cw", type=float, default=20)
    a.add_argument("--rondas", type=int, default=300)
    a.add_argument("--semilla", type=int, default=1)
    a.add_argument("--perfil", default="egoista")
    a.add_argument("--compilar", action="store_true")
    o = a.parse_args()
    if o.compilar:
        compilar()
    c = Config(modo=o.modo, norma=o.norma, cw=o.cw, rondas=o.rondas, semilla=o.semilla, perfiles={o.perfil: 1.0})
    ejecutar(c, verbose=True)
