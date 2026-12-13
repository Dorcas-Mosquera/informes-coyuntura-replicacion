"""
Informe de coyuntura económica de Casanare 2023-2026.
Paso 3. Inflación, comercio exterior, finanzas públicas y competitividad.

Yopal no es una de las 23 ciudades del IPC, por lo que se comparan Villavicencio, otras áreas urbanas y
el total nacional. El comercio exterior se transcribe del perfil departamental del MinCIT de noviembre
de 2026. Las finanzas vienen de TerriData y del histórico de operaciones efectivas de caja del DNP, y la
competitividad del Índice Departamental de Competitividad 2026.

Entradas: Anexos del IPC del DANE, histórico OEC del DNP, PDF del IDC 2026 y .cache/td.pkl.
Salidas: Figuras c20 a c34, tablas t_ipc*, t_expo*, t_impo*, t_oec*, t_idf, t_sgp, t_finanzas_municipios, t_idc* y
t_tejido_empresarial, y facts.json actualizado.

Se ejecuta desde la carpeta del departamento:  python 03_precios_comercio_finanzas_competitividad.py
"""
import json, re, os, unicodedata

from estilo import *  # paleta, utilidades de figuras y lectura de TerriData
from matplotlib.patches import Patch
from rutas import archivo, archivos

F = json.load(open("facts.json"))


def sheet(f, s, h=None):
    return pd.read_excel(archivo(f), sheet_name=s, header=h)


# ---------- IPC: Yopal no hace parte de las 23 ciudades del DANE ----------
d6 = sheet("dane_ipc/anex-IPC-nov2026.xlsx", "6")
ih = [i for i in range(15) if str(d6.iloc[i, 0]).strip() == "Ciudades"][0]
row = lambda lab: [i for i in range(len(d6)) if str(d6.iloc[i, 0]).strip() == lab][0]
ipc_div = pd.DataFrame(
    {
        "division": d6.iloc[ih, 1:14].tolist(),
        "Villavicencio": pd.to_numeric(d6.iloc[row("Villavicencio"), 1:14]).values,
        "Nacional": pd.to_numeric(d6.iloc[row("Total IPC"), 1:14]).values,
    }
)
ipc_div.to_csv("tablas/t_ipc_divisiones.csv", index=False)
print(ipc_div.round(2).to_string())
c = sheet("dane_ipc/anex-IPC-CiudadesAnuales-nov2026.xlsx", 0)
rc = lambda lab: [i for i in range(len(c)) if str(c.iloc[i, 1]).strip().replace("\xa0", " ") == lab][0]
hdr = [i for i in range(15) if str(c.iloc[i, 1]).strip() == "Ciudad"][0]
ipc_m = pd.DataFrame(
    {
        "mes": ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov"],
        "Villavicencio": pd.to_numeric(c.iloc[rc("Villavicencio"), 2:13]).values,
        "Otras áreas urbanas": pd.to_numeric(c.iloc[rc("Otras áreas urbanas"), 2:13]).values,
        "Nacional": pd.to_numeric(c.iloc[rc("IPC Total"), 2:13]).values,
    }
)
ipc_m.to_csv("tablas/t_ipc_mensual.csv", index=False)
print(ipc_m.round(2).to_string())
cities = pd.DataFrame(
    {
        "ciudad": [
            str(c.iloc[i, 1]).strip().replace("\xa0", " ") for i in range(hdr + 1, rc("IPC Total") + 1)
        ],
        "nov": [pd.to_numeric(c.iloc[i, 12], errors="coerce") for i in range(hdr + 1, rc("IPC Total") + 1)],
    }
).dropna()
cities.to_csv("tablas/t_ipc_ciudades.csv", index=False)
F["ipc"] = {
    "mensual": ipc_m.round(2).to_dict("records"),
    "div": ipc_div.round(2).to_dict("records"),
    "ciudades": cities.round(2).to_dict("records"),
}
fig, ax = new()
x = np.arange(len(ipc_m))
for col, cc, mk, ls in [
    ("Nacional", TOP, "s", "--"),
    ("Otras áreas urbanas", MH, "o", "-"),
    ("Villavicencio", MID, "^", "-"),
]:
    ax.plot(x, ipc_m[col], color=cc, lw=2.2, marker=mk, ms=5, ls=ls, label=col)
for col, cc in [("Nacional", TOP), ("Otras áreas urbanas", MH), ("Villavicencio", MID)]:
    ax.annotate(
        es(ipc_m[col].iloc[-1], 2),
        (x[-1], ipc_m[col].iloc[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        va="center",
        fontsize=7.5,
        color=cc,
    )
ax.set_xticks(x)
ax.set_xticklabels([str(m)[:3] for m in ipc_m.mes])
ax.set_ylabel("Variación anual del IPC (%)")
lo = ipc_m[["Nacional", "Otras áreas urbanas", "Villavicencio"]].min().min()
hi = ipc_m[["Nacional", "Otras áreas urbanas", "Villavicencio"]].max().max()
ax.set_ylim(lo - 0.6, hi + 0.8)
ax.set_xlim(-0.4, len(x) - 0.3)
ax.legend(frameon=False, loc="upper right", ncol=3, fontsize=8)
save(fig, "c20_ipc_mensual")
SH = {
    "alimentos y bebidas no alcohólicas": "Alimentos",
    "bebidas alcohólicas y tabaco": "Alcohol y tabaco",
    "prendas de vestir y calzado": "Vestuario y calzado",
    "alojamiento, agua, electricidad, gas y otros combustibles": "Vivienda y servicios",
    "muebles, artículos para el hogar y para la conservación ordinaria del hogar": "Muebles y hogar",
    "salud": "Salud",
    "transporte": "Transporte",
    "información y comunicación": "Información y comunicación",
    "recreación y cultura": "Recreación y cultura",
    "educación": "Educación",
    "restaurantes y hoteles": "Restaurantes y hoteles",
    "bienes y servicios diversos": "Bienes y servicios diversos",
}
dv = ipc_div.copy()
dv["short"] = dv.division.astype(str).str.lower().map(SH)
dv = dv.dropna(subset=["short"]).sort_values("Nacional")
fig, ax = new((6.5, 4.6))
hgrid(ax)
y = np.arange(len(dv))
ax.axvline(0, color=HI, lw=0.8)
ax.barh(y + 0.2, dv["Villavicencio"], 0.4, color=MH, label="Villavicencio", zorder=3)
ax.barh(y - 0.2, dv["Nacional"], 0.4, color=SEC, label="Nacional", zorder=3)
ax.set_yticks(y)
ax.set_yticklabels(dv.short, fontsize=8)
ax.set_xlabel("Variación anual a noviembre de 2026 (%)")
ax.legend(frameon=False, loc="lower right")
save(fig, "c21_ipc_divisiones")

# ---------- Comercio exterior: perfil MinCIT (noviembre de 2026), DANE-DIAN ----------
expo = pd.DataFrame(
    {"2023": [1058346, 1057108], "2024": [751039, 724822], "2025": [648524, 620963]},
    index=["Total", "Petróleo crudo"],
)
grp = pd.DataFrame(
    {
        "Grupo": [
            "Minero-energético",
            "No minero-energético",
            "Agropecuario",
            "Industria liviana",
            "Agroindustrial",
            "Maquinaria y equipo",
            "Industria automotriz",
            "Industria básica",
        ],
        "2024": [724822, 26217, 25376, 576, 73, 182, 0, 10],
        "2025": [621001, 27522, 25514, 1464, 169, 193, 142, 34],
        "ene-sep 2025": [510543, 21640, 20013, 1153, 135, 169, 142, 22],
        "ene-sep 2026": [484595, 14586, 13152, 1040, 68, 82, 0, 244],
    }
)
grp.to_csv("tablas/t_expo_grupos.csv", index=False)
impo = pd.DataFrame(
    {
        "Grupo": [
            "Maquinaria y equipo",
            "Industria básica",
            "Industria automotriz",
            "Industria liviana",
            "Minero-energético",
            "Agropecuario",
            "Agroindustrial",
        ],
        "2024": [41711, 5990, 3344, 1216, 134, 20, 23],
        "2025": [29724, 4741, 2832, 1444, 105, 45, 0],
        "ene-sep 2025": [26135, 4266, 1627, 802, 79, 45, 0],
        "ene-sep 2026": [11307, 4085, 1763, 945, 264, 0, 181],
    }
)
impo.to_csv("tablas/t_impo_grupos.csv", index=False)
destinos = pd.Series(
    {
        "Panamá": 33.8,
        "Estados Unidos": 25.2,
        "Turquía": 14.6,
        "Grecia": 10.6,
        "Costa de Marfil": 9.9,
        "Jamaica": 5.2,
        "Italia": 0.4,
    }
)
origenes = pd.Series(
    {
        "China": 45.2,
        "Estados Unidos": 32.6,
        "Malasia": 3.9,
        "Japón": 3.3,
        "India": 2.1,
        "México": 2.0,
        "Portugal": 1.5,
        "Arabia Saudita": 1.4,
        "Brasil": 1.3,
        "Canadá": 1.0,
    }
)
tot = pd.DataFrame(
    {
        "Exportaciones FOB": [1058346, 751039, 648524, 532184, 499181],
        "Importaciones CIF": [42185, 52438, 38891, 32954, 18568],
    },
    index=["2023", "2024", "2025", "ene-sep 2025", "ene-sep 2026"],
)
tot["Balanza (aprox.)"] = tot.iloc[:, 0] - tot.iloc[:, 1]
tot.to_csv("tablas/t_comercio_total.csv")
print(tot.to_string())
F["comercio"] = {
    "tot": tot.reset_index().to_dict("records"),
    "destinos": destinos.to_dict(),
    "origenes": origenes.to_dict(),
    "part_expo_nac_2025": 1.29,
    "part_nme_2025": 0.10,
    "part_impo_nac_2025": 0.06,
    "expo_pc_2025": 1345.7,
    "expo_pc_nac": 945.2,
    "impo_pc_2025": 80.7,
    "impo_pc_nac": 1327.5,
    "crudo_part_2026": 97.1,
    "arroz_part_2026": 2.6,
    "balanza_mincit": {
        "2023": 1019466,
        "2024": 703326,
        "2025": 611193,
        "ene-sep 2024": 531096,
        "ene-sep 2025": 500318,
        "ene-sep 2026": 481928,
    },
}
fig, ax = new()
x = np.arange(len(tot))
ax.bar(x - 0.2, tot.iloc[:, 0] / 1000, 0.4, color=MH, label="Exportaciones (FOB)", zorder=3)
ax.bar(x + 0.2, tot.iloc[:, 1] / 1000, 0.4, color=ACC, label="Importaciones (CIF)", zorder=3)
for i, (a, b) in enumerate(zip(tot.iloc[:, 0] / 1000, tot.iloc[:, 1] / 1000)):
    ax.text(i - 0.2, a + 12, es(a, 0), ha="center", fontsize=7.5, color=TOP)
    ax.text(i + 0.2, b + 12, es(b, 1), ha="center", fontsize=7, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(tot.index, fontsize=8.5)
ax.set_ylabel("Millones de dólares")
ax.set_ylim(0, 1200)
ax.legend(frameon=False, loc="upper right")
save(fig, "c22_comercio_total")
nm = grp.set_index("Grupo").loc[
    [
        "Agropecuario",
        "Industria liviana",
        "Maquinaria y equipo",
        "Agroindustrial",
        "Industria automotriz",
        "Industria básica",
    ]
]
fig, ax = new()
x = np.arange(len(nm))
w = 0.27
for off, col, cc in [(-w, "2024", SEC), (0, "2025", MH), (w, "ene-sep 2026", TOP)]:
    ax.bar(x + off, nm[col] / 1000, w, color=cc, label=col, zorder=3)
for i, v in enumerate(nm["2025"] / 1000):
    ax.text(i, v + 0.5, es(v, 1), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(
    [
        "Agropecuario",
        "Industria\nliviana",
        "Maquinaria\ny equipo",
        "Agro-\nindustrial",
        "Industria\nautomotriz",
        "Industria\nbásica",
    ],
    fontsize=8,
)
ax.set_ylabel("Millones de dólares FOB")
ax.set_ylim(0, 30)
ax.legend(frameon=False, loc="upper right")
save(fig, "c23_expo_no_minero")
bars_h(
    list(destinos.index[::-1]),
    list(destinos.values[::-1]),
    "Participación en las exportaciones, enero a septiembre de 2026 (%)",
    "c24_destinos",
    hi=["Panamá"],
)
bars_h(
    list(origenes.index[::-1]),
    list(origenes.values[::-1]),
    "Participación en las importaciones, enero a septiembre de 2026 (%)",
    "c25_origenes",
    hi=["China"],
)

# ---------- Finanzas públicas: Gobernación de Casanare (TerriData, DNP) ----------
t = td()


def tdtab(sub=None, dim=None, inds=None, y0=2018, terr=(DEP, "Colombia")):
    q = t[t.terr.isin(terr) & (t.anio >= y0)]
    if sub:
        q = q[q["Subcategoría"] == sub]
    if dim:
        q = q[q["Dimensión"] == dim]
    if inds:
        q = q[q.Indicador.isin(inds)]
    return q.dropna(subset=["valor"]).pivot_table(
        index=["Indicador", "terr"], columns="anio", values="valor", aggfunc="last"
    )


order = [
    "Ingresos totales",
    "Ingresos corrientes",
    "Ingresos tributarios",
    "Ingresos no tributarios",
    "Transferencias de los ingresos corrientes",
    "Ingresos de capital",
    "Gastos totales",
    "Gastos corrientes",
    "Funcionamiento",
    "Intereses de deuda pública",
    "Gastos de capital (Inversión)",
    "Déficit o ahorro corriente",
    "Déficit o superávit total",
    "Financiamiento",
]
O = tdtab(sub="Operaciones efectivas de caja", y0=2015, terr=(DEP,)).droplevel(1)
O = O.loc[[o for o in order if o in O.index]] / 1000
O.round(1).to_csv("tablas/t_oec_gobernacion.csv")
print(O.loc[:, 2019:].round(0).to_string())
F["oec"] = {
    k: {int(y): round(float(v), 1) for y, v in O.loc[k].dropna().items() if y >= 2015} for k in O.index
}
fig, ax = new()
yy = [y for y in O.columns if y >= 2015]
x = np.arange(len(yy))
ax.bar(x - 0.2, O.loc["Ingresos totales", yy] / 1000, 0.4, color=MH, label="Ingresos totales", zorder=3)
ax.bar(x + 0.2, O.loc["Gastos totales", yy] / 1000, 0.4, color=SEC, label="Gastos totales", zorder=3)
for i, y in enumerate(yy):
    b = O.loc["Déficit o superávit total", y] / 1000 if "Déficit o superávit total" in O.index else np.nan
    if pd.notna(b):
        ax.text(
            i,
            max(O.loc["Ingresos totales", y], O.loc["Gastos totales", y]) / 1000 + 0.05,
            es(b, 2),
            ha="center",
            fontsize=7,
            color=ACC if b < 0 else TOP,
        )
ax.set_xticks(x)
ax.set_xticklabels(yy, fontsize=8)
ax.set_ylabel("Billones de pesos corrientes")
ax.set_ylim(0, O.loc[["Ingresos totales", "Gastos totales"], yy].max().max() / 1000 * 1.25)
ax.legend(frameon=False, loc="upper left", ncol=2)
save(fig, "c26_gobernacion_finanzas")
fig, ax = new()
x = np.arange(len(yy))
ax.bar(x - 0.2, O.loc["Funcionamiento", yy], 0.4, color=SEC, label="Funcionamiento", zorder=3)
ax.bar(
    x + 0.2,
    O.loc["Gastos de capital (Inversión)", yy],
    0.4,
    color=MH,
    label="Inversión (gastos de capital)",
    zorder=3,
)
ax.set_xticks(x)
ax.set_xticklabels(yy, fontsize=8)
ax.set_ylabel("Miles de millones de pesos corrientes")
ax.set_ylim(0, O.loc[["Funcionamiento", "Gastos de capital (Inversión)"], yy].max().max() * 1.2)
ax.legend(frameon=False, loc="upper left")
save(fig, "c27_gobernacion_gastos")
idf = tdtab(sub="Nuevo Índice de Desempeño Fiscal", y0=2020, terr=(DEP,)).droplevel(1)
idf.round(2).to_csv("tablas/t_idf.csv")
print(idf.round(1).to_string())
F["idf"] = {k: {int(y): round(float(v), 2) for y, v in idf.loc[k].dropna().items()} for k in idf.index}
sgp = tdtab(sub="SGP - Distribución asignaciones SGP por sectores", y0=2018, terr=(DEP,)).droplevel(1) / 1000
sgp.round(1).to_csv("tablas/t_sgp.csv")
print(sgp.round(0).to_string())
F["sgp"] = {k: {int(y): round(float(v), 1) for y, v in sgp.loc[k].dropna().items()} for k in sgp.index}
k_idf = [k for k in idf.index if k.startswith("Puntaje")]
if k_idf:
    s = idf.loc[k_idf[0]].dropna()
    fig, ax = new()
    x = s.index.values
    ax.plot(x, s.values, color=MH, lw=2.6, marker="o", ms=6, markeredgecolor=HI)
    ax.fill_between(x, s.values, 0, color=BG)
    for a, b in zip(x, s.values):
        ax.annotate(
            es(b), (a, b), xytext=(0, 8), textcoords="offset points", ha="center", fontsize=LBL, color=TOP
        )
    ax.set_xticks(x)
    ax.set_ylabel("Puntaje IDF (0 a 100)")
    ax.set_ylim(0, 100)
    save(fig, "c28_idf")
# Regalías y municipios: histórico OEC con SGR (DNP)
oe = pd.read_excel(archivo("HistoricoOEC_Con_SGR_Para_Municipios_Periodo_2000_2025.xlsx"), header=17)
oe.columns = [str(c) for c in oe.columns]
mo = oe[oe.Departamento.astype(str).str.strip() == DEP].copy()
mo["Entidad"] = mo.Entidad.astype(str).str.strip()
yl = int(mo["Año"].max())
m25 = mo[mo["Año"] == yl].set_index("Entidad")
cols = [
    c
    for c in oe.columns
    if c.strip()
    in (
        "INGRESOS TOTALES",
        "Ingresos tributarios",
        "Predial",
        "Industria y comercio",
        "GASTOS TOTALES",
        "Gastos de funcionamiento",
    )
]
reg = [c for c in oe.columns if "egal" in c]
inv = [c for c in oe.columns if "apital" in c or "nversi" in c]
bal = [c for c in oe.columns if "éficit" in c or "uperávit" in c]
T = m25[cols + reg[:1] + inv[:1] + bal[-1:]].copy().sort_values(cols[0], ascending=False)
T.round(0).to_csv("tablas/t_finanzas_municipios.csv")
print(yl, len(T))
print((T / 1000).round(1).to_string())
F["oec_munis_year"] = yl
F["oec_munis"] = (T / 1000).round(1).reset_index().to_dict("records")
F["oec_cols"] = list(T.columns)
b = (T[bal[-1]] / 1000).sort_values()
fig, ax = new((6.5, 5.2))
hgrid(ax)
y = np.arange(len(b))
ax.barh(y, b, color=[ACC if v < 0 else MH for v in b], height=0.72, zorder=3)
ax.axvline(0, color=HI, lw=0.8)
rng = b.abs().max()
for i, v in enumerate(b):
    ax.text(
        v + (rng * 0.02 if v >= 0 else -rng * 0.02),
        i,
        es(v),
        va="center",
        ha="left" if v >= 0 else "right",
        fontsize=7.5,
        color=TOP,
    )
ax.set_yticks(y)
ax.set_yticklabels(b.index, fontsize=8)
ax.set_xlabel(f"Déficit (-) o superávit total, {yl} (miles de millones de pesos)")
ax.set_xlim(b.min() - rng * 0.25, max(b.max(), 0) + rng * 0.25)
save(fig, "c29_balance_municipios")
ry = mo.groupby("Año")[reg[0]].sum() / 1000
ry = ry[ry.index >= 2012]
ry.to_csv("tablas/t_regalias_municipios.csv")
F["regalias_munis"] = {int(k): round(float(v), 1) for k, v in ry.items()}
fig, ax = new()
x = ry.index.values
ax.bar(x, ry.values, color=grad(ry.values), zorder=3, width=0.7)
ax.set_xticks(x)
ax.set_xticklabels([str(a) for a in x], rotation=45, fontsize=8)
ax.set_ylabel("Miles de millones de pesos corrientes")
ax.set_ylim(0, ry.max() * 1.15)
save(fig, "c30_regalias_municipios")

# ---------- Competitividad: IDC 2026 (CPC y Universidad del Rosario) ----------
import pdfplumber

tx = pdfplumber.open(archivo("indice-departamental-de-competitividad-2026.pdf")).pages[15].extract_text()
rows = []
for line in tx.split("\n"):
    m = re.match(r"^([\d,]+) (\d+) (.+?) \((\d+)\)(?: ([\d,]+))? (-?\d+)$", line.strip())
    if m:
        rows.append(
            dict(
                p2025=float(m.group(1).replace(",", ".")),
                r2025=int(m.group(2)),
                depto=m.group(3),
                r2026=int(m.group(4)),
                p2026=float(m.group(5).replace(",", ".")) if m.group(5) else np.nan,
                cambio=int(m.group(6)),
            )
        )
idc = pd.DataFrame(rows)
idc.loc[idc.depto == "Norte de Santander", "p2026"] = 5.39
idc.to_csv("tablas/t_idc_departamentos.csv", index=False)
F["idc"] = idc[idc.depto.isin([DEP, "Meta", "Arauca", "Vichada", "Guaviare"])].to_dict("records")
ii = idc.sort_values("p2026", ascending=False).reset_index(drop=True)
fig, ax = new()
x = np.arange(len(ii))
orin = {"Meta", "Arauca", "Vichada", "Guaviare"}
ax.bar(
    x,
    ii.p2026,
    color=[ACC if d == DEP else (MID if d in orin else SEC) for d in ii.depto],
    zorder=3,
    width=0.75,
)
ax.axhline(ii.p2026.mean(), color=HI, lw=0.9, ls="--")
ax.text(
    len(ii) - 1,
    ii.p2026.mean() + 0.15,
    "Promedio " + es(ii.p2026.mean(), 2),
    ha="right",
    fontsize=7.5,
    color=HI,
)
ax.set_xticks(x)
ax.set_xticklabels(
    [
        d.replace("Archipiélago de ", "")
        .replace("Bogotá D. C.", "Bogotá")
        .replace("Norte de Santander", "N. Santander")
        .replace("Valle del Cauca", "Valle")
        for d in ii.depto
    ],
    rotation=90,
    fontsize=7.5,
)
ax.set_ylabel("Puntaje IDC 2026 (0 a 10)")
ax.set_ylim(0, 9)
ax.legend(
    handles=[
        Patch(fc=ACC, label=DEP),
        Patch(fc=MID, label="Otros departamentos de la Orinoquía"),
        Patch(fc=SEC, label="Resto"),
    ],
    frameon=False,
    loc="upper right",
    fontsize=8,
)
save(fig, "c31_idc_ranking")
pil = [
    "Instituciones",
    "Infraestructura",
    "Adopción TIC",
    "Sostenibilidad ambiental",
    "Salud",
    "Educación básica y media",
    "Educación superior y formación para el trabajo",
    "Entorno para los negocios",
    "Mercado laboral",
    "Sistema financiero",
    "Tamaño del mercado",
    "Sofisticación y diversificación",
    "Innovación",
]
pos = [17, 12, 21, 22, 14, 5, 23, 4, 7, 17, 18, 28, 26]
sc = [5.66, 5.18, 3.80, 4.65, 6.88, 7.83, 3.21, 7.25, 7.53, 3.82, 5.55, 2.94, 1.67]
ch = [-0.1, -0.5, 0.1, 0.2, 0.0, 0.4, -0.5, 1.3, 0.1, 0.1, -0.1, -0.6, 0.3]
I = pd.DataFrame(
    {"Pilar": pil, "Puntaje 2026 (0 a 10)": sc, "Cambio frente a 2025": ch, "Posición 2026 (entre 33)": pos}
)
I.to_csv("tablas/t_idc_pilares.csv", index=False)
F["idc_pilares"] = I.to_dict("records")
F["idc_dep"] = dict(
    p2026=5.08, r2026=17, p2025=5.03, r2025=16, pib_trabajador_2024=287465732, poblacion_2026=477966
)
q = I.sort_values("Posición 2026 (entre 33)", ascending=False)
fig, ax = new((6.5, 4.6))
hgrid(ax)
y = np.arange(len(q))
v = q["Posición 2026 (entre 33)"].values
ax.barh(y, v, color=[ACC if p >= 20 else c for p, c in zip(v, grad(-v))], height=0.7, zorder=3)
for i, (p, s_) in enumerate(zip(v, q["Puntaje 2026 (0 a 10)"])):
    ax.text(p + 0.4, i, f"{p}  ({es(s_, 2)})", va="center", fontsize=8, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(q["Pilar"].str.replace(" y formación para el trabajo", " y FpT"), fontsize=8.5)
ax.set_xlabel("Posición entre 33 territorios (1 = mejor); puntaje entre paréntesis")
ax.set_xlim(0, 38)
save(fig, "c32_idc_pilares")
# IDIC y tejido empresarial (RUES-Confecámaras vía MinCIT)
tdlines(
    "Puntaje del IDIC",
    "Puntaje IDIC (0 a 100)",
    "c33_idic",
    fmt=1,
    y0=2015,
    ylim=(0, 45),
    ind_col="Promedio nacional del IDIC",
)
emp = pd.Series(
    {
        "Comercio y reparación de vehículos": 8123,
        "Alojamiento y servicios de comida": 3745,
        "Industrias manufactureras": 1893,
        "Construcción": 1380,
        "Profesionales, científicas y técnicas": 1133,
        "Agropecuario": 1056,
        "Otras actividades de servicios": 831,
        "Transporte y almacenamiento": 780,
        "Servicios administrativos y de apoyo": 738,
        "Salud humana y asistencia social": 364,
        "Artísticas y de entretenimiento": 310,
        "Información y comunicaciones": 304,
        "Inmobiliarias": 246,
        "Educación": 246,
        "Agua y gestión de desechos": 173,
        "Financieras y de seguros": 139,
        "Minas y canteras": 93,
        "Electricidad y gas": 34,
        "Administración pública": 12,
        "Hogares como empleadores": 2,
        "Sin identificar": 7,
    }
)
emp.to_csv("tablas/t_tejido_empresarial.csv")
F["empresas_total"] = int(emp.sum())
F["empresas"] = emp.to_dict()
e2 = emp[emp >= 240].sort_values()
bars_h(
    list(e2.index),
    list(e2.values.astype(float)),
    "Empresas con matrícula mercantil activa, 2025",
    "c34_tejido_empresarial",
    fmt=0,
    hi=["Comercio y reparación de vehículos"],
    fs=(6.5, 4.6),
)
json.dump(F, open("facts.json", "w"), ensure_ascii=False, indent=1, default=float)
