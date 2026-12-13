"""
Informe de coyuntura económica de Vichada 2023-2026.
Paso 7. Víctimas por año de ocurrencia y eventos con minas antipersonal.

Dibuja en una sola figura las víctimas por año (barras, eje izquierdo) y los eventos con minas
antipersonal (línea, eje derecho), a partir de los indicadores de paz de TerriData guardados en facts.json.

Entradas: facts.json.
Salidas: Figura c73_victimas_anual.png.

Se ejecuta desde la carpeta del departamento:  python 07_victimas_por_anio.py
"""
from estilo import *
from matplotlib.ticker import FuncFormatter
import json

F = json.load(open("facts.json"))
p = F["paz"]
yrs = [str(y) for y in range(2018, 2026)]
v = [p["Víctimas por ocurrencia"].get(y, np.nan) for y in yrs]
m = [p["Eventos de Minas Antipersonal"].get(y, np.nan) for y in yrs]
fig, ax = new()
x = np.arange(len(yrs))
b = ax.bar(x, v, color=HI, width=0.62, label="Víctimas por ocurrencia (eje izquierdo)")
for xi, vi in zip(x, v):
    ax.text(xi, vi + np.nanmax(v) * 0.015, es(vi, 0), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(yrs)
ax.set_ylabel("Personas")
ax.yaxis.set_major_formatter(FuncFormatter(lambda t, _: f"{int(t):,}".replace(",", ".")))
ax.set_ylim(0, np.nanmax(v) * 1.35)  # margen para la leyenda
a2 = ax.twinx()
a2.plot(x, m, color=ACC, marker="o", lw=2, label="Eventos con minas antipersonal (eje derecho)")
for xi, mi in zip(x, m):
    if mi == mi:
        a2.annotate(
            es(mi, 0),
            (xi, mi),
            textcoords="offset points",
            xytext=(0, 7),
            ha="center",
            fontsize=7.5,
            color=ACC,
            fontweight="bold",
        )
a2.set_ylim(0, max(10, np.nanmax(m) * 1.6))
a2.set_ylabel("Eventos")
a2.spines["right"].set_visible(True)
a2.grid(False)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = a2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left", fontsize=8)
save(fig, "c73_victimas_anual")
