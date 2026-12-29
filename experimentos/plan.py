"""Plan experimental de la memoria (capítulo 6): cuatro escenarios, 10 semillas y 2000 rondas por configuración.

python3 experimentos/plan.py [procesos]      # se puede interrumpir y reanudar
"""
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

import simular
from simular import Config, RAIZ

SEMILLAS = range(1, 11)
RONDAS = 2000
BAJO, BALANCEADO, ALTO, ASIMETRICO = "0.05", "0.1", "0.3", "0.15,0.05,0.15,0.05"
EGO, REA = {"egoista": 1.0}, {"reactivo": 1.0}


def configuraciones():
    c = {}
    # Escenario 1 (H1): población egoísta frente al óptimo. "cte" = coste de espera constante, como en el modelo 2.3.7
    for imp in (False, True):
        s = "imp" if imp else "cte"
        for cw in (5, 20, 100):
            c[f"e1_puro_{s}_cw{cw}"] = dict(modo="puro", cw=cw, impaciencia=imp, perfiles=EGO)
        c[f"e1_optimo_{s}"] = dict(modo="optimo", impaciencia=imp, perfiles=EGO)
    for cw in (5, 20, 100):
        c[f"e1_puro_alto_cw{cw}"] = dict(modo="puro", cw=cw, lam=ALTO, perfiles=EGO)
    c["e1_optimo_alto"] = dict(modo="optimo", lam=ALTO, perfiles=EGO)
    # Escenario 2 (H2): reputación y composición de la población
    for cw in (5, 20, 100):
        c[f"e2_rep_cw{cw}"] = dict(modo="reputacion", cw=cw, perfiles=REA)
    for x in (0, 25, 50, 75, 100):
        c[f"e2_coop{x}_puro"] = dict(modo="puro", perfiles={"cooperativo": x / 100, "agresivo": 1 - x / 100})
        if x:
            c[f"e2_reac{x}_rep"] = dict(modo="reputacion", perfiles={"reactivo": x / 100, "agresivo": 1 - x / 100})
    # cooperativos frente a egoístas racionales; los extremos ya están: 0 % es e1_puro_imp_cw20 y 100 %, e2_coop100_puro
    for x in (25, 50, 75):
        c[f"e2_coop{x}_ego"] = dict(modo="puro", perfiles={"cooperativo": x / 100, "egoista": 1 - x / 100})
    # Escenario 3: norma de prioridad a la derecha y roles
    for cw in (5, 20, 100):
        c[f"e3_norma_cw{cw}"] = dict(modo="puro", norma=True, cw=cw, perfiles=EGO)
    for inc in (25, 50, 75, 100):
        c[f"e3_norma_inc{inc}"] = dict(modo="puro", norma=True, incumplidores=inc / 100, perfiles=EGO)
    for F in (2.5, 5, 10):  # con F = 2 la impaciencia ya incumple F > w_i(tau) en la primera decisión
        c[f"e3_norma_F{F}"] = dict(modo="puro", norma=True, F=float(F), perfiles=EGO)
    for inc in (0, 50):
        c[f"e3_rep_inc{inc}"] = dict(modo="reputacion", norma=True, incumplidores=inc / 100, perfiles=REA)
        c[f"e3_sub_inc{inc}"] = dict(modo="subasta", norma=True, incumplidores=inc / 100, perfiles=EGO)
    # Escenario 4 (H3): subasta frente a semáforo fijo, con costes de espera heterogéneos
    for t, lam in (("bajo", BAJO), ("bal", BALANCEADO), ("alto", ALTO), ("asim", ASIMETRICO)):
        for m in ("puro", "subasta", "semaforo", "optimo"):
            c[f"e4_{m}_{t}"] = dict(modo=m, lam=lam, w_uniforme=True, perfiles=EGO)
    return c


def lanzar(nombre, kw, semilla):
    destino = os.path.join(RAIZ, "resultados", nombre, f"s{semilla}")
    if os.path.exists(os.path.join(destino, "resumen.csv")):
        return
    shutil.rmtree(destino, ignore_errors=True)
    cfg = Config(etiqueta=f"{nombre}_s{semilla}", semilla=semilla, rondas=RONDAS,
                 carpeta=f"resultados/{nombre}/s{semilla}", **kw)
    try:
        r = simular.ejecutar(cfg, timeout=300)
        fallos = [x for x in (r.stdout + r.stderr).splitlines() if "fallo en" in x or "no se pudo" in x or "No failure" in x]
        estado = "ok" if not fallos else f"AVISOS {len(fallos)}: {fallos[0]}"
    except Exception as e:  # noqa: BLE001
        estado = f"ERROR {type(e).__name__}"
    print(cfg.etiqueta, estado, flush=True)


if __name__ == "__main__":
    procesos = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    confs = configuraciones()
    print(len(confs), "configuraciones", flush=True)
    with ThreadPoolExecutor(procesos) as ex:
        for s in SEMILLAS:
            for n, kw in confs.items():
                ex.submit(lanzar, n, kw, s)
