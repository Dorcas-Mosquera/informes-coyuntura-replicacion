"""
Informe de coyuntura económica de Arauca 2023-2026.
Paso 6. Comercio exterior, tejido empresarial y turismo.

Los valores se transcribieron del perfil departamental de Arauca del MinCIT (noviembre de 2026), que
se basa en DANE, DIAN, RUES-Confecámaras, Migración Colombia y Aerocivil. Las cifras de comercio están
en miles de dólares.

Entradas: facts.json y los valores escritos en este script (fuente: mincit_perfil_arauca_nov2026.pdf).
Salidas: Figuras c22 a c25, c34 y c62, tablas t_expo_grupos, t_impo_grupos, t_comercio_total, t_tejido_empresarial
y t_turismo, y facts.json actualizado.

Se ejecuta desde la carpeta del departamento:  python 06_comercio_empresas_turismo.py
"""
from estilo import *
import json
from matplotlib.ticker import FuncFormatter

F = json.load(open("facts.json"))
# Comercio exterior: perfil MinCIT Arauca (noviembre de 2026), DANE-DIAN; miles de dólares
grp = pd.DataFrame(
    {
        "Grupo": [
            "Industria básica",
            "Industria liviana",
            "Maquinaria y equipo",
            "Industria automotriz",
            "Agroindustrial",
            "Agropecuario",
            "Minero-energético",
        ],
        "2024": [23, 170, 3, 0, 126, 7, 0],
        "2025": [724, 305, 132, 88, 85, 25, 0],
        "ene-sep 2025": [601, 192, 110, 73, 64, 25, 0],
        "ene-sep 2026": [246, 460, 512, 0, 33, 0, 0],
    }
)
grp.to_csv("tablas/t_expo_grupos.csv", index=False)
impo = pd.DataFrame(
    {
        "Grupo": [
            "Maquinaria y equipo",
            "Industria automotriz",
            "Industria básica",
            "Industria liviana",
            "Agropecuario",
            "Minero-energético",
        ],
        "2024": [827, 122, 325, 437, 0, 8],
        "2025": [923, 440, 420, 239, 0, 0],
        "ene-sep 2025": [782, 440, 385, 181, 0, 0],
        "ene-sep 2026": [1418, 9, 120, 119, 522, 0],
    }
)
impo.to_csv("tablas/t_impo_grupos.csv", index=False)
destinos = pd.Series(
    {
        "Venezuela": 56.1,
        "México": 18.1,
        "República Dominicana": 15.6,
        "España": 6.2,
        "Ecuador": 3.5,
        "Honduras": 0.4,
    }
)
origenes = pd.Series(
    {
        "China": 72.6,
        "España": 12.3,
        "Ecuador": 5.9,
        "Brasil": 5.4,
        "Estados Unidos": 1.6,
        "Alemania": 0.9,
        "India": 0.8,
    }
)
tot = pd.DataFrame(
    {"Exportaciones FOB": [330, 330, 1360, 1066, 1251], "Importaciones CIF": [1477, 1719, 2023, 1789, 2189]},
    index=["2023", "2024", "2025", "ene-sep 2025", "ene-sep 2026"],
)
tot.to_csv("tablas/t_comercio_total.csv")
F["comercio"] = {
    "tot": tot.reset_index().to_dict("records"),
    "destinos": destinos.to_dict(),
    "origenes": origenes.to_dict(),
}
fig, ax = new()
x = np.arange(len(tot))
ax.bar(x - 0.2, tot.iloc[:, 0], 0.4, color=MH, label="Exportaciones (FOB)", zorder=3)
ax.bar(x + 0.2, tot.iloc[:, 1], 0.4, color=ACC, label="Importaciones (CIF)", zorder=3)
for i, (a, b) in enumerate(zip(tot.iloc[:, 0], tot.iloc[:, 1])):
    ax.text(i - 0.2, a + 30, es(a, 0), ha="center", fontsize=7.5, color=TOP)
    ax.text(i + 0.2, b + 30, es(b, 0), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(tot.index, fontsize=8.5)
ax.set_ylabel("Miles de dólares")
ax.set_ylim(0, 2700)
ax.legend(frameon=False, loc="upper left")
ax.yaxis.set_major_formatter(FuncFormatter(lambda t, _: f"{int(t):,}".replace(",", ".")))
save(fig, "c22_comercio_total")
nm = grp.set_index("Grupo").drop("Minero-energético")
fig, ax = new()
x = np.arange(len(nm))
w = 0.27
for off, col, cc in [(-w, "2024", SEC), (0, "2025", MH), (w, "ene-sep 2026", TOP)]:
    ax.bar(x + off, nm[col], w, color=cc, label=col, zorder=3)
ax.set_xticks(x)
ax.set_xticklabels(
    [
        "Industria\nbásica",
        "Industria\nliviana",
        "Maquinaria\ny equipo",
        "Industria\nautomotriz",
        "Agro-\nindustrial",
        "Agropecuario",
    ],
    fontsize=8,
)
ax.set_ylabel("Miles de dólares FOB")
ax.set_ylim(0, 850)
ax.legend(frameon=False, loc="upper right")
save(fig, "c23_expo_no_minero")
bars_h(
    list(destinos.index[::-1]),
    list(destinos.values[::-1]),
    "Participación en las exportaciones, enero a septiembre de 2026 (%)",
    "c24_destinos",
    hi=["Venezuela"],
)
bars_h(
    list(origenes.index[::-1]),
    list(origenes.values[::-1]),
    "Participación en las importaciones, enero a septiembre de 2026 (%)",
    "c25_origenes",
    hi=["China"],
)
emp = pd.Series(
    {
        "Comercio y reparación de vehículos": 4395,
        "Alojamiento y servicios de comida": 1072,
        "Industrias manufactureras": 903,
        "Construcción": 501,
        "Profesionales, científicas y técnicas": 406,
        "Agropecuario": 312,
        "Otras actividades de servicios": 312,
        "Servicios administrativos y de apoyo": 247,
        "Transporte y almacenamiento": 216,
        "Salud humana y asistencia social": 164,
        "Información y comunicaciones": 162,
        "Artísticas y de entretenimiento": 120,
        "Educación": 87,
        "Financieras y de seguros": 78,
        "Agua y gestión de desechos": 47,
        "Inmobiliarias": 33,
        "Minas y canteras": 16,
        "Electricidad y gas": 11,
        "Administración pública": 5,
        "Sin identificar": 1,
    }
)
emp.to_csv("tablas/t_tejido_empresarial.csv")
F["empresas_total"] = int(emp.sum())
F["empresas"] = emp.to_dict()
e2 = emp[emp >= 100].sort_values()
bars_h(
    list(e2.index),
    list(e2.values.astype(float)),
    "Empresas con matrícula mercantil activa, 2025",
    "c34_tejido_empresarial",
    fmt=0,
    hi=["Comercio y reparación de vehículos"],
    fs=(6.5, 4.6),
)
tur = pd.DataFrame(
    {
        "2024": [0, 1355, 93380],
        "2025": [281, 1208, 112036],
        "ene-sep 2025": [281, 781, 82222],
        "ene-sep 2026": [0, 902, 77589],
    },
    index=[
        "Área licenciada para alojamiento (m²)",
        "Visitantes extranjeros no residentes",
        "Pasajeros aéreos nacionales",
    ],
)
tur.to_csv("tablas/t_turismo.csv")
F["turismo"] = tur.to_dict()
fig, ax = new()
x = np.arange(4)
v = tur.loc["Pasajeros aéreos nacionales"].values / 1000
ax.bar(x, v, color=[SEC, MH, SEC, TOP], zorder=3, width=0.65)
for i, a in enumerate(v):
    ax.text(i, a + 2, es(a), ha="center", fontsize=8, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(tur.columns)
ax.set_ylabel("Pasajeros aéreos nacionales (miles)")
ax.set_ylim(0, v.max() * 1.18)
save(fig, "c62_pasajeros_aereos")
json.dump(F, open("facts.json", "w"), ensure_ascii=False, indent=1)
print(emp.sum())
