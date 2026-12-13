"""
Informe de coyuntura económica de Vichada 2023-2026.
Paso 6. Comercio exterior, tejido empresarial y turismo.

Los valores se transcribieron del perfil departamental de Vichada del MinCIT (noviembre de 2026), que
se basa en DANE, DIAN, RUES-Confecámaras, Migración Colombia y Aerocivil. Las cifras de comercio están
en miles de dólares.

Entradas: facts.json y los valores escritos en este script (fuente: mincit_perfil_vichada_nov2026.pdf).
Salidas: Figuras c22, c34 y c62, tablas t_expo_grupos, t_impo_grupos, t_comercio_total, t_tejido_empresarial
y t_turismo, y facts.json actualizado.

Se ejecuta desde la carpeta del departamento:  python 06_comercio_empresas_turismo.py
"""

import json

from matplotlib.ticker import FuncFormatter

from estilo import *  # paleta, utilidades de figuras y lectura de TerriData

F = json.load(open("facts.json"))

# ---------- Comercio exterior: perfil MinCIT de Vichada (noviembre de 2026), DANE-DIAN ----------
# Cifras en miles de dólares (FOB para exportaciones y CIF para importaciones)
grp = pd.DataFrame(
    {
        "Grupo": [
            "Industria básica",
            "Minero-energético",
            "Maquinaria y equipo",
            "Demás productos",
            "Agropecuario",
            "Industria liviana",
        ],
        "2024": [0, 0, 0, 0, 0, 0],
        "2025": [0, 0, 0, 4, 1, 0],
        "ene-sep 2025": [0, 0, 0, 4, 1, 0],
        "ene-sep 2026": [657, 22, 2, 0, 0, 0],
    }
)
grp.to_csv("tablas/t_expo_grupos.csv", index=False)
impo = pd.DataFrame(
    {
        "Grupo": ["Maquinaria y equipo", "Agropecuario", "Industria liviana", "Industria básica"],
        "2024": [90, 0, 0, 0],
        "2025": [547, 0, 10, 2],
        "ene-sep 2025": [4, 0, 0, 0],
        "ene-sep 2026": [62, 152, 0, 0],
    }
)
impo.to_csv("tablas/t_impo_grupos.csv", index=False)
tot = pd.DataFrame(
    {"Exportaciones FOB": [0, 5, 5, 681], "Importaciones CIF": [90, 560, 4, 214]},
    index=["2024", "2025", "ene-sep 2025", "ene-sep 2026"],
)
tot.to_csv("tablas/t_comercio_total.csv")
F["comercio"] = {"tot": tot.reset_index().to_dict("records")}
fig, ax = new()
x = np.arange(len(tot))
ax.bar(x - 0.2, tot.iloc[:, 0], 0.4, color=MH, label="Exportaciones (FOB)", zorder=3)
ax.bar(x + 0.2, tot.iloc[:, 1], 0.4, color=ACC, label="Importaciones (CIF)", zorder=3)
for i, (a, b) in enumerate(zip(tot.iloc[:, 0], tot.iloc[:, 1])):
    ax.text(i - 0.2, a + 10, es(a, 0), ha="center", fontsize=7.5, color=TOP)
    ax.text(i + 0.2, b + 10, es(b, 0), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(tot.index, fontsize=8.5)
ax.set_ylabel("Miles de dólares")
ax.set_ylim(0, 800)
ax.legend(frameon=False, loc="upper left")
save(fig, "c22_comercio_total")

# ---------- Tejido empresarial: RUES-Confecámaras, corte 31 de diciembre de 2025 ----------
emp = pd.Series(
    {
        "Comercio y reparación de vehículos": 959,
        "Alojamiento y servicios de comida": 305,
        "Industrias manufactureras": 116,
        "Transporte y almacenamiento": 94,
        "Agropecuario": 84,
        "Construcción": 73,
        "Servicios administrativos y de apoyo": 62,
        "Otras actividades de servicios": 42,
        "Profesionales, científicas y técnicas": 41,
        "Información y comunicaciones": 21,
        "Agua y gestión de desechos": 18,
        "Artísticas y de entretenimiento": 18,
        "Salud humana y asistencia social": 12,
        "Inmobiliarias": 10,
        "Electricidad y gas": 4,
        "Educación": 4,
        "Minas y canteras": 3,
        "Financieras y de seguros": 3,
    }
)
emp.to_csv("tablas/t_tejido_empresarial.csv")
F["empresas_total"] = int(emp.sum())
F["empresas"] = emp.to_dict()
e2 = emp[emp >= 18].sort_values()
bars_h(
    list(e2.index),
    list(e2.values.astype(float)),
    "Empresas con matrícula mercantil activa, 2025",
    "c34_tejido_empresarial",
    fmt=0,
    hi=["Comercio y reparación de vehículos"],
    fs=(6.5, 4.6),
)

# ---------- Turismo: MinCIT con base en DANE, Migración Colombia y Aerocivil ----------
tur = pd.DataFrame(
    {
        "2024": [99, 281, 29395],
        "2025": [0, 327, 34506],
        "ene-sep 2025": [0, 244, 25531],
        "ene-sep 2026": [0, 207, 24305],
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
    ax.text(i, a + 0.6, es(a), ha="center", fontsize=8, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(tur.columns)
ax.set_ylabel("Pasajeros aéreos nacionales (miles)")
ax.set_ylim(0, v.max() * 1.18)
save(fig, "c62_pasajeros_aereos")
json.dump(F, open("facts.json", "w"), ensure_ascii=False, indent=1)
print(emp.sum())
