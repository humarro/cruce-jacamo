"""Calcula las métricas del capítulo 7 a partir de los CSV de resultados/ y las guarda en resultados/analisis/.

Métricas (por ejecución; después, media e IC del 95 % entre semillas):
  coste_viaje   coste social (espera + C por vehículo en conflicto) / viajes, en unidades de w medio
  poa           coste_viaje / coste_viaje del óptimo con el mismo tráfico y semilla
  coop          fracción de decisiones con obligación de ceder según la regla de paso en las que se cede
  conflictos    vehículos implicados en un conflicto por cada 100 viajes
  bloqueos      rondas con vehículos activos en los dos ejes en las que nadie cruza, por cada 100 viajes
  caudal_h      viajes por hora (veh/h), con rondas de 1 s
  retraso       rondas entre la llegada y el cruce, sin contar la ronda de reacción
  paradas       veces que se detiene un vehículo por viaje. Cada parada obliga a volver a acelerar: con el retraso, que es
                el tiempo detenido, aproxima el consumo
  jain          índice de Jain del retraso medio por rama (1 = igual en las cuatro)

En comparaciones.csv guarda la prueba t pareada por semilla de cada comparación que cita la memoria.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(RAIZ, "resultados")


def ic(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    return stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x)) if len(x) > 1 else np.nan


def jain(x):
    x = np.asarray(x, float)
    return x.sum() ** 2 / (len(x) * (x ** 2).sum()) if (x > 0).any() else 1.0


def encuentros(d):
    """Encuentros 1 contra 1: q observada, duración media y probabilidad de conflicto (modelo 2.3.7)."""
    par = d[d.rivales_activos == 1].groupby("ronda").filter(lambda g: len(g) == 2)
    par = par[par.ronda.map(d.groupby("ronda").size()) == 2]
    if par.empty:
        return {}
    r = par.assign(c=par.accion.eq("cruzar")).groupby("ronda").c.sum()
    n, fin = len(r), (r > 0).sum()
    bloqueos, pasos, choques = (r == 0).sum(), (r == 1).sum(), (r == 2).sum()
    C = d.attrs["C"]
    return dict(q=r.sum() / (2 * n), rondas=n / fin, p_col=choques / fin,
                coste_enc=(2 * bloqueos + pasos + 2 * C * choques) / fin, n_enc=fin)


def ejecucion(carpeta):
    nombre, s = carpeta.split(os.sep)[-2:]
    r = pd.read_csv(os.path.join(carpeta, "resumen.csv")).iloc[0]
    d = pd.read_csv(os.path.join(carpeta, "decisiones.csv"))
    v = pd.read_csv(os.path.join(carpeta, "viajes.csv"))
    d.attrs["C"] = r.C
    escala = 5.5 if nombre.startswith("e4") else 1.0
    m = dict(conf=nombre, semilla=int(s[1:]), viajes=r.viajes, caudal=r.viajes / r.rondas, caudal_h=3600 * r.viajes / r.rondas,
             caudal_limpio=(r.viajes - r.veh_colision) / r.rondas, coste_viaje=r.coste_social / r.viajes / escala,
             espera_viaje=r.coste_espera / r.viajes / escala, conflictos=100 * r.veh_colision / r.viajes,
             bloqueos=100 * r.bloqueos / r.viajes, paradas=r.paradas / r.viajes,
             sanciones=100 * r.sanciones / r.viajes, retraso=r.retraso_medio, p95=v.retraso.quantile(.95),
             tau_max=r.tau_max, timeouts=r.timeouts, mensajes=r.mensajes / r.viajes, en_sistema=r.en_sistema)
    ob = d[d.posicion == -1]
    pr = d[(d.posicion == 1) & (d.rivales_activos > 0)]
    m["coop"] = ob.accion.eq("ceder").mean() if len(ob) else np.nan
    m["paso"] = pr.accion.eq("cruzar").mean() if len(pr) else np.nan
    cf = d[d.rivales_activos > 0]
    m["empates"] = 100 * (cf.posicion == 0).mean() if len(cf) else np.nan
    ch = d[d.resultado == "colision"].groupby("ronda").posicion.min()   # rondas con conflicto: ¿alguien debía ceder?
    m["conf_empate"] = 100 * (ch == 0).mean() if len(ch) else np.nan
    ramas = v.groupby("rama").retraso.mean()
    m["jain"] = jain(ramas)
    for k, x in ramas.items():
        m[f"ret_{k}"] = x
    if escala > 1:
        w = d.groupby("agente").apply(lambda g: (g.w / (1 + g.tau)).iloc[0], include_groups=False)
        v["w"] = v.agente.map(w)
        t = pd.cut(v.w, [0, 4, 7, 11], labels=["ret_wbajo", "ret_wmedio", "ret_walto"])
        m.update(v.groupby(t, observed=False).retraso.mean().to_dict())
    for p, g in v.groupby("perfil"):
        m[f"coste_{p}"] = (g.coste_espera + r.C * g.colision).mean() / escala
    m.update(encuentros(d))
    ev = os.path.join(carpeta, "eventos.csv")
    e = pd.read_csv(ev) if os.path.exists(ev) else pd.DataFrame(columns=["tipo", "valor", "ronda"])
    roles = e[e.tipo == "rol"]
    m["cambios_rol"] = (roles.ronda > 0).sum()
    ult = roles.drop_duplicates("agente", keep="last") if len(roles) else roles
    m["incump_final"] = (ult.valor == "incumplidor").mean() if len(ult) else np.nan
    pagos = pd.to_numeric(e[e.tipo == "pago"].valor, errors="coerce")
    m["pago_medio"] = pagos.mean() if len(pagos) else np.nan
    return m


def referencia(conf):
    if conf.startswith("e1") and "cte" in conf:
        return "e1_optimo_cte"
    if conf.startswith("e1") and "alto" in conf:
        return "e1_optimo_alto"
    if conf.startswith("e4"):
        return "e4_optimo_" + conf.split("_")[-1]
    return "e1_optimo_imp"


def comparaciones():
    """Comparaciones del capítulo 7: (descripción, (configuración, métrica) de A, (configuración, métrica) de B)."""
    c = []
    for cw in (5, 20, 100):
        c.append((f"PoA sin y con reputación, C/w = {cw}", (f"e1_puro_imp_cw{cw}", "poa"), (f"e2_rep_cw{cw}", "poa")))
    for cw in (5, 20, 100):
        c.append((f"Caudal sin coordinación y óptimo, tráfico alto, C/w = {cw}", (f"e1_puro_alto_cw{cw}", "caudal"), ("e1_optimo_alto", "caudal")))
    for x in (25, 50, 75):
        for conf, a, b in ((f"e2_coop{x}_puro", "agresivo", "cooperativo"), (f"e2_reac{x}_rep", "agresivo", "reactivo"), (f"e2_coop{x}_ego", "egoista", "cooperativo")):
            c.append((f"Coste de {a} y {b}, {x} % del segundo".replace("egoista", "egoísta"), (conf, f"coste_{a}"), (conf, f"coste_{b}")))
    for f in (2.5, 5, 10):
        c.append((f"PoA con norma y F = {f} y sin norma", (f"e3_norma_F{f}", "poa"), ("e1_puro_imp_cw20", "poa")))
    for s, trafico in (("bajo", "bajo"), ("bal", "normal"), ("asim", "asimétrico")):  # con tráfico alto el semáforo se satura
        c.append((f"Jain con semáforo y con subasta, tráfico {trafico}", (f"e4_semaforo_{s}", "jain"), (f"e4_subasta_{s}", "jain")))
    for m, modo in (("subasta", "subasta"), ("semaforo", "semáforo")):
        c.append((f"Retraso con w bajo y con w alto, {modo}, tráfico normal", (f"e4_{m}_bal", "ret_wbajo"), (f"e4_{m}_bal", "ret_walto")))
    return c


def comparar(t):
    """Prueba t pareada por semilla: medias de A y B, diferencia A - B con su IC del 95 % y valor p."""
    filas = []
    for nombre, (ca, ma), (cb, mb) in comparaciones():
        a, b = t[t.conf == ca].set_index("semilla")[ma], t[t.conf == cb].set_index("semilla")[mb]
        d = (a - b).dropna()
        if len(d) > 1:  # se omite si aún no se ha simulado
            filas.append(dict(comparacion=nombre, media_a=a[d.index].mean(), media_b=b[d.index].mean(), diferencia=d.mean(), ic95=ic(d),
                              p=stats.ttest_rel(a[d.index], b[d.index]).pvalue, semillas=len(d)))
    return pd.DataFrame(filas)


if __name__ == "__main__":
    carpetas = sorted(os.path.dirname(f) for f in glob.glob(os.path.join(RES, "e*", "s*", "resumen.csv")))
    t = pd.DataFrame([ejecucion(c) for c in carpetas])
    ref = t.set_index(["conf", "semilla"]).coste_viaje
    t["poa"] = [x.coste_viaje / ref.get((referencia(x.conf), x.semilla), np.nan) for x in t.itertuples()]
    os.makedirs(os.path.join(RES, "analisis"), exist_ok=True)
    t.to_csv(os.path.join(RES, "analisis", "ejecuciones.csv"), index=False)
    g = t.drop(columns="semilla").groupby("conf")
    pd.concat({"media": g.mean(), "ic95": g.agg(ic)}, axis=1).to_csv(os.path.join(RES, "analisis", "resumen.csv"))
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 100)
    cols = ["viajes", "poa", "coste_viaje", "conflictos", "bloqueos", "sanciones", "retraso", "p95", "tau_max", "paradas", "coop", "paso", "jain",
            "caudal", "caudal_h", "caudal_limpio", "timeouts"]
    print(g.size().to_string() if "-n" in sys.argv else g.mean()[cols].round(3).to_string())
    c = comparar(t)
    c.to_csv(os.path.join(RES, "analisis", "comparaciones.csv"), index=False)
    print("\nPrueba t pareada por semilla\n" + c.round(4).to_string(index=False))
