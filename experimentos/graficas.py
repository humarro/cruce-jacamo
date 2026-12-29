"""Dibuja las figuras del capítulo 7 a partir de resultados/analisis/ejecuciones.csv."""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from analizar import RES, ic

AZUL, NARANJA, AGUA = "#257de0", "#f47230", "#00b894"
TINTA, GRIS = "#191919", "#666666"
plt.rcParams.update({"font.family": "Liberation Sans", "font.size": 9, "axes.edgecolor": "#bbbbbb", "axes.labelcolor": GRIS,
                     "xtick.color": GRIS, "ytick.color": GRIS, "text.color": TINTA, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e6e6e6",
                     "axes.axisbelow": True, "axes.titlesize": 9.5, "axes.titleweight": "bold", "axes.titlelocation": "left",
                     "legend.frameon": False, "lines.linewidth": 2, "pdf.fonttype": 42})
t = pd.read_csv(os.path.join(RES, "analisis", "ejecuciones.csv"))
SAL = os.path.join(RES, "analisis")


def m(confs, col):
    g = [t[t.conf == c][col] for c in confs]
    return np.array([x.mean() for x in g]), np.array([ic(x) for x in g])


def es(x, d=1):
    return f"{x:.{d}f}".replace(".", ",")


def linea(ax, x, confs, col, color, nombre, marca="o", k=1):
    y, e = m(confs, col)
    ax.errorbar(x, k * y, k * e, color=color, marker=marca, ms=6, mec="white", mew=1, capsize=2, elinewidth=1, label=nombre)


def coma(f):
    """Coma decimal en los ejes verticales."""
    for ax in f.axes:
        ax.yaxis.set_major_formatter(lambda x, _: f"{x:g}".replace(".", ","))
    f.tight_layout()


def e1():
    cw = [5, 20, 100]
    f, a = plt.subplots(1, 3, figsize=(7.1, 2.5))
    fino = np.linspace(5, 100, 100)
    for ax, col, teo, tit, k in ((a[0], "q", 1 / np.sqrt(fino), "Probabilidad de cruzar (%)", 100),
                                 (a[1], "p_col", 1 / (2 * np.sqrt(fino) - 1), "Conflicto por encuentro (%)", 100),
                                 (a[2], "coste_enc", 2 * np.sqrt(fino), "Coste por encuentro (en w)", 1)):
        ax.plot(fino, k * teo, color=GRIS, lw=1.5, ls="--", label="Modelo")
        linea(ax, cw, [f"e1_puro_cte_cw{c}" for c in cw], col, AZUL, "Simulación", k=k)
        ax.set_xscale("log"); ax.set_xticks(cw, cw); ax.minorticks_off(); ax.set_xlabel("C/w"); ax.set_title(tit); ax.set_ylim(0)
    a[0].legend(loc="upper right")
    coma(f); f.savefig(os.path.join(SAL, "fig_e1.pdf"))


def e2():
    x = [0, 25, 50, 75, 100]
    f, a = plt.subplots(1, 3, figsize=(7.1, 2.6))
    coop = [f"e2_coop{i}_puro" for i in x]
    reac = [coop[0]] + [f"e2_reac{i}_rep" for i in x[1:]]
    linea(a[0], x, coop, "poa", AZUL, "Cooperativos"); linea(a[0], x, reac, "poa", NARANJA, "Reactivos", "s")
    a[0].set_title("PoA empírico"); a[0].legend(loc="lower left")
    for ax, confs, p, c, mk, n in ((a[1], coop, "cooperativo", AZUL, "o", "Cooperativo"), (a[2], reac, "reactivo", NARANJA, "s", "Reactivo")):
        linea(ax, x[:-1], confs[:-1], "coste_agresivo", GRIS, "Agresivo", "^")
        linea(ax, x[1:], confs[1:], f"coste_{p}", c, n, mk)
        ax.set_title("Coste por viaje (en w)"); ax.legend(loc="upper right")
    for ax in a:
        ax.set_ylim(0); ax.set_xticks(x)
    for ax in a[1:]:
        ax.set_ylim(0, 7)
    a[0].set_xlabel("% de no agresivos"); a[1].set_xlabel("% de cooperativos"); a[2].set_xlabel("% de reactivos")
    coma(f); f.savefig(os.path.join(SAL, "fig_e2.pdf"))


def e2_ego():
    """Cooperativos frente a egoístas racionales: ¿le compensa a cada uno su perfil según la composición?"""
    x = [0, 25, 50, 75, 100]
    confs = ["e1_puro_imp_cw20"] + [f"e2_coop{i}_ego" for i in x[1:-1]] + ["e2_coop100_puro"]
    f, a = plt.subplots(1, 2, figsize=(4.9, 2.6))
    linea(a[0], x, confs, "poa", AZUL, "PoA")
    linea(a[1], x[:-1], confs[:-1], "coste_egoista", GRIS, "Egoísta", "^")
    linea(a[1], x[1:], confs[1:], "coste_cooperativo", AZUL, "Cooperativo")
    a[0].set_title("PoA empírico"); a[1].set_title("Coste por viaje (en w)"); a[1].legend(loc="lower left")
    for ax in a:
        ax.set_ylim(0); ax.set_xticks(x); ax.set_xlabel("% de cooperativos")
    coma(f); f.savefig(os.path.join(SAL, "fig_e2_ego.pdf"))


def e34():
    f, a = plt.subplots(1, 3, figsize=(7.1, 2.6), width_ratios=(.8, 1.2, 1.4))
    x = [0, 25, 50, 75, 100]
    linea(a[0], x, ["e3_norma_cw20"] + [f"e3_norma_inc{i}" for i in x[1:]], "poa", AZUL, "Con norma")
    y, _ = m(["e1_puro_imp_cw20"], "poa")
    a[0].axhline(y[0], color=GRIS, ls="--", lw=1.5); a[0].text(0, y[0] * 0.97, "Sin norma", color=GRIS, va="top")
    a[0].set_ylim(0); a[0].set_xticks(x); a[0].set_xlabel("% inicial de incumplidores"); a[0].set_title("PoA empírico (norma)")
    tr, nom = ["bajo", "bal", "asim", "alto"], ["Bajo", "Normal", "Asimétrico", "Alto"]
    for ax, col, tit in ((a[1], "retraso", "Retraso medio (rondas)"), (a[2], "jain", "Equidad entre ramas (Jain)")):
        for k, (mo, c, n) in enumerate((("subasta", AZUL, "Subasta"), ("semaforo", NARANJA, "Semáforo"))):
            y, e = m([f"e4_{mo}_{i}" for i in tr], col)
            if (mo, col) == ("semaforo", "jain"):  # saturado: el reparto depende del orden de asignación
                y[-1] = e[-1] = np.nan
            p = np.arange(len(tr)) + (k - .5) * .36
            ax.bar(p, y, .33, color=c, label=n, yerr=e, error_kw=dict(elinewidth=1, capsize=2, ecolor=TINTA))
            for u, v, s in zip(p, y, e):
                if np.isnan(v):
                    ax.text(u, .02, "n/a", ha="center", color=GRIS, fontsize=7.5)
                    continue
                ax.text(u, v + s + ax.get_ylim()[1] * .01, es(v, 1 if col == "retraso" else 2), ha="center", va="bottom", fontsize=6.8)
        ax.set_xticks(range(len(tr)), nom, fontsize=8); ax.set_title(tit)
    a[2].set_ylim(0, 1.2); a[2].set_yticks([0, .25, .5, .75, 1]); a[1].legend(loc="upper left")
    coma(f); f.savefig(os.path.join(SAL, "fig_e34.pdf"))


if __name__ == "__main__":
    e1(); e2(); e2_ego(); e34()
