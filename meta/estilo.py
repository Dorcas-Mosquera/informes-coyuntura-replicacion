# Estilo de las figuras del informe y utilidades de TerriData.
import os
import numpy as np, pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Patch


# Ajustes de estilo de matplotlib que se usaron al generar las figuras publicadas
def apply_figure_style(sizes=(9, 8, 7)):
    base, secundario, ticks = sizes
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.size": base,
            "axes.labelsize": base,
            "axes.titlesize": base,
            "legend.fontsize": secundario,
            "xtick.labelsize": ticks,
            "ytick.labelsize": ticks,
            "axes.linewidth": 0.6,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "xtick.major.size": 3,
            "ytick.major.size": 3,
            "xtick.major.width": 0.6,
            "ytick.major.width": 0.6,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": True,
            "axes.spines.bottom": True,
            "axes.grid": False,
            "legend.frameon": False,
            "figure.dpi": 200,
            "savefig.dpi": 400,
            "savefig.bbox": "tight",
            "axes.titleweight": "normal",
            "axes.titlelocation": "left",
            "axes.labelweight": "normal",
            "lines.linewidth": 1.5,
            "patch.linewidth": 0.6,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
        }
    )


def render_check(*args, **kwargs):
    """Revisión automática de solapamientos que se usó durante el análisis; aquí no hace nada."""
    return {}


def panel_letter(ax, letter, dx=-0.18, dy=1.02):
    """Escribe la letra del panel (a, b, ...) arriba a la izquierda del gráfico."""
    ax.text(
        dx,
        dy,
        letter,
        transform=ax.transAxes,
        fontweight="bold",
        fontsize=plt.rcParams["font.size"] + 1,
        va="bottom",
    )


apply_figure_style(sizes=(10, 9, 8.5))
BG, SEC, MID, MH, HI, TOP, ACC = "#daf8e3", "#97ebdb", "#00c2c7", "#0086ad", "#005582", "#00304a", "#ff8a7a"
CM = LinearSegmentedColormap.from_list("pal", [SEC, MID, MH, HI, TOP])
plt.rcParams.update(
    {
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "savefig.facecolor": "white",
        "text.color": HI,
        "axes.labelcolor": HI,
        "xtick.color": HI,
        "ytick.color": HI,
        "axes.edgecolor": HI,
        "axes.linewidth": 0.8,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9,
        "savefig.dpi": 300,
        "axes.titlesize": 10,
    }
)
FS = (6.5, 3.6)
LBL = 8.5
OUT = "figuras3"
os.makedirs(OUT, exist_ok=True)
os.makedirs("tablas3", exist_ok=True)


def new(fs=FS):
    fig, ax = plt.subplots(figsize=fs)
    ax.grid(axis="y", color=SEC, ls="--", lw=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def hgrid(ax):
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=SEC, ls="--", lw=0.6, alpha=0.8)


def save(fig, name):
    fig.savefig(f"{OUT}/{name}.png", bbox_inches=None)
    f_ = {k: v for k, v in render_check(fig, final_width_in=6.5, min_pt=7).items() if v}
    print(name, f_ or "ok")
    plt.close(fig)


def es(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def grad(vals):
    v = np.asarray(vals, float)
    n = (v - v.min()) / (v.max() - v.min() + 1e-9)
    return [CM(0.25 + 0.75 * x) for x in n]


TD = None


def td():
    global TD
    if TD is None:
        TD = pd.read_pickle(".cache/td.pkl")
    return TD


def ser(ind, terr="Meta", y0=2000, sub=None):
    t = td()
    s = t[(t.Indicador == ind) & (t.terr == terr) & (t.anio >= y0)]
    if sub:
        s = s[s["Subcategoría"] == sub]
    s = s.dropna(subset=["valor"]).sort_values("anio").drop_duplicates("anio", keep="last")
    return s.anio.values.astype(int), s.valor.values


def tdlines(ind, ylab, name, fmt=1, y0=2015, ylim=None, ind_col=None, sub=None, scale=1):
    fig, ax = new()
    xm, ym = ser(ind, "Meta", y0, sub)
    xc, yc = ser(ind_col or ind, "Colombia", y0, sub)
    ym = ym / scale
    yc = yc / scale
    ax.fill_between(xm, ym, (ylim[0] if ylim else 0), color=BG, zorder=1)
    up = (len(yc) == 0) or ym[-1] >= yc[-1]
    if len(xc):
        ax.plot(xc, yc, color=TOP, ls="--", lw=1.5, marker="s", ms=5, label="Colombia", zorder=3)
        ax.annotate(
            es(yc[-1], fmt),
            (xc[-1], yc[-1]),
            xytext=(9, -9 if up else 7),
            textcoords="offset points",
            fontsize=LBL,
            color=TOP,
        )
    ax.plot(xm, ym, color=MH, lw=2.6, marker="o", ms=6.5, markeredgecolor=HI, label="Meta", zorder=4)
    ax.scatter([xm[-1]], [ym[-1]], s=90, color=ACC, edgecolor=TOP, zorder=5)
    ax.annotate(
        es(ym[-1], fmt),
        (xm[-1], ym[-1]),
        xytext=(9, 7 if up else -11),
        textcoords="offset points",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
    ax.set_ylabel(ylab)
    ax.set_xticks(xm[:: max(1, len(xm) // 8)])
    ax.set_xlim(xm.min() - 0.5, xm.max() + 1.0)
    if ylim:
        ax.set_ylim(*ylim)
    ax.legend(frameon=False, loc="best")
    save(fig, name)
    return xm, ym, xc, yc


def lines2(x, ym, yc, ylab, name, fmt=1, ylim=None, lm="Meta", lc="Colombia", xt=None):
    fig, ax = new()
    x = np.asarray(x)
    ax.fill_between(x, ym, (ylim[0] if ylim else 0), color=BG, zorder=1)
    up = ym[-1] >= yc[-1]
    ax.plot(x, yc, color=TOP, ls="--", lw=1.5, marker="s", ms=5, label=lc, zorder=3)
    ax.annotate(
        es(yc[-1], fmt),
        (x[-1], yc[-1]),
        xytext=(9, -9 if up else 7),
        textcoords="offset points",
        fontsize=LBL,
        color=TOP,
    )
    ax.plot(x, ym, color=MH, lw=2.6, marker="o", ms=6.5, markeredgecolor=HI, label=lm, zorder=4)
    ax.scatter([x[-1]], [ym[-1]], s=90, color=ACC, edgecolor=TOP, zorder=5)
    ax.annotate(
        es(ym[-1], fmt),
        (x[-1], ym[-1]),
        xytext=(9, 7 if up else -11),
        textcoords="offset points",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
    ax.set_ylabel(ylab)
    ax.set_xlim(x.min() - 0.5, x.max() + 1.0)
    if xt is not None:
        ax.set_xticks(x)
        ax.set_xticklabels(xt, fontsize=8)
    else:
        ax.set_xticks(x[:: max(1, len(x) // 10)])
    if ylim:
        ax.set_ylim(*ylim)
    ax.legend(frameon=False, loc="best")
    save(fig, name)


def bars_h(labels, vals, xlab, name, fmt=1, hi=None, xlim=None, fs=FS):
    fig, ax = new(fs)
    hgrid(ax)
    y = np.arange(len(vals))
    cols = grad(vals)
    if hi is not None:
        cols = [ACC if l in hi else c for l, c in zip(labels, cols)]
    ax.barh(y, vals, color=cols, zorder=3, height=0.72)
    for i, v in enumerate(vals):
        ax.text(v + max(vals) * 0.01, i, es(v, fmt), va="center", fontsize=8.5, color=TOP)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=8.5)
    ax.set_xlabel(xlab)
    ax.set_xlim(*(xlim or (0, max(vals) * 1.12)))
    save(fig, name)
