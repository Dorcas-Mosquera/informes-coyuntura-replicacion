"""
Informe de coyuntura económica de Casanare 2023-2026.
Paso 1. Producto interno bruto y estructura productiva.

Calcula el PIB departamental a precios corrientes y constantes, su crecimiento real, la participación
en el PIB nacional, el PIB por habitante, el valor agregado por rama de actividad y el peso del
departamento en cada rama nacional. Al final guarda las series demográficas de TerriData.

Entradas: Anexos de cuentas departamentales del DANE (anex-PIBDep-*.xlsx) y .cache/td.pkl.
Salidas: Figuras c01 a c11, tablas t_pib_*.csv y t_va_*.csv, y el archivo facts.json con las cifras citadas en el texto.

Se ejecuta desde la carpeta del departamento:  python 01_pib.py
"""
import json, re, glob, os

from estilo import *  # paleta, utilidades de figuras y lectura de TerriData
from matplotlib.patches import Patch
from rutas import archivo, archivos

F = json.load(open("facts.json")) if os.path.exists("facts.json") else {}


def sheet(f, s, h=None):
    return pd.read_excel(archivo(f), sheet_name=s, header=h)


def isyear(v):
    s = str(v).replace("pr", "").replace("p", "").strip()
    try:
        return 1990 <= float(s) <= 2030
    except:
        return False


# ---------- PIB total: Cuadro 1 corrientes, Cuadro 2 constantes, Cuadro 3 per cápita ----------
def blocks(df, labels=(DEP, "COLOMBIA")):
    hr = max(range(min(len(df), 20)), key=lambda i: sum(isyear(v) for v in df.iloc[i]))
    hdr = df.iloc[hr]
    out = {}
    labcols = [c for c in df.columns if df[c].astype(str).str.strip().str.upper().eq("COLOMBIA").any()]
    for k, lc in enumerate(labcols):
        nxt = labcols[k + 1] if k + 1 < len(labcols) else df.columns[-1] + 1
        yc = [c for c in df.columns if lc < c < nxt and isyear(hdr[c])]
        rows = {}
        for lab in labels:
            r = df[df[lc].astype(str).str.strip().str.upper() == lab.upper()]
            if len(r):
                rows[lab] = pd.to_numeric(r.iloc[0][yc], errors="coerce").values
        out[k] = pd.DataFrame(rows, index=[str(hdr[c]).replace(".0", "") for c in yc]).T
    return out


c1 = blocks(sheet("dane_pib/anex-PIBDep-TotalDep-2025pr.xlsx", "Cuadro 1"))
c2 = blocks(sheet("dane_pib/anex-PIBDep-TotalDep-2025pr.xlsx", "Cuadro 2"))
c3 = blocks(sheet("dane_pib/anex-PIBDep-TotalDep-2025pr.xlsx", "Cuadro 3"))
for nm_, d in [("c1", c1), ("c2", c2), ("c3", c3)]:
    for k, t in d.items():
        print(nm_, k, t.columns[:2].tolist(), t.columns[-2:].tolist(), t.shape)
EOF_MARK = None
short = {
    "Agricultura": "Agropecuario",
    "Explotación": "Minas y canteras",
    "Industrias": "Industria manufacturera",
    "Suministro": "Electricidad, gas y agua",
    "Construcción": "Construcción",
    "Comercio": "Comercio, transporte y alojamiento",
    "Información": "Información y comunicaciones",
    "Actividades financieras": "Financieras y seguros",
    "Actividades inmobiliarias": "Inmobiliarias",
    "Actividades profesionales": "Profesionales y administrativas",
    "Administración": "Admón. pública, educación y salud",
    "Actividades artísticas": "Artísticas y otros servicios",
    "Valor agregado": "Valor agregado bruto",
    "Impuestos": "Impuestos",
    "PIB": "PIB departamental",
}


def nm(a):
    for k, v in short.items():
        if str(a).strip().startswith(k):
            return v
    return str(a).strip()


def depblock(fname, sheetname, dep=DEP):
    d = sheet(fname, sheetname)
    i0 = [i for i, v in d[0].items() if str(v).startswith(dep + ":")][0]
    hr = [r for r in range(i0, i0 + 10) if str(d.iloc[r, 2]).startswith("ACTIVIDADES")][0]
    hdr = d.iloc[hr]
    blk = d.iloc[hr + 1 : hr + 16]
    yc = [c for c in d.columns if c > 2 and isyear(hdr[c])]
    t = blk[[2] + yc].copy()
    t.columns = ["actividad"] + [str(hdr[c]).replace(".0", "") for c in yc]
    t["actividad"] = t["actividad"].map(nm)
    return t.dropna(subset=["actividad"]).set_index("actividad").apply(pd.to_numeric, errors="coerce")


def halves(t):
    cols = list(t.columns)
    k = [i for i in range(1, len(cols)) if cols[i][:4] < cols[i - 1][:4]][0]
    a = t.iloc[:, :k].copy()
    b = t.iloc[:, k:].copy()
    return a, b


vc, sh = halves(depblock("dane_pib/anex-PIBDep-departamento-2025pr.xlsx", "Cuadro 1"))
vk, gr = halves(depblock("dane_pib/anex-PIBDep-departamento-2025pr.xlsx", "Cuadro 2"))
yrs = ["2019", "2020", "2021", "2022", "2023", "2024p", "2025pr"]
tb = pd.DataFrame(
    {
        "PIB corrientes (miles de millones)": c1[0].loc[DEP],
        "Participación nacional (%)": c1[1].loc[DEP],
        "PIB constantes 2015 (miles de millones)": c2[0].loc[DEP],
        "Crecimiento real (%)": c2[1].loc[DEP],
        "Crecimiento real Colombia (%)": c2[1].loc["COLOMBIA"],
        "PIB per cápita (pesos)": c3[0].loc[DEP],
        "PIB per cápita Colombia (pesos)": c3[0].loc["COLOMBIA"],
    }
)
tb.round(2).to_csv("tablas/t_pib_totales.csv")
print(tb.loc[yrs].round(2).to_string())
F.update(
    pib_corr_2025=float(tb.loc["2025pr", "PIB corrientes (miles de millones)"]),
    pib_corr_2024=float(tb.loc["2024p", "PIB corrientes (miles de millones)"]),
    crec_2025=float(tb.loc["2025pr", "Crecimiento real (%)"]),
    crec_2024=float(tb.loc["2024p", "Crecimiento real (%)"]),
    crec_col_2025=float(tb.loc["2025pr", "Crecimiento real Colombia (%)"]),
    part_nac_2025=float(tb.loc["2025pr", "Participación nacional (%)"]),
    part_nac_2015=float(tb.loc["2015", "Participación nacional (%)"]),
    pc_2025=float(tb.loc["2025pr", "PIB per cápita (pesos)"]),
    pc_col_2025=float(tb.loc["2025pr", "PIB per cápita Colombia (pesos)"]),
)
act = [a for a in sh.index if a not in ("Valor agregado bruto", "Impuestos", "PIB departamental")]
ta = pd.DataFrame(
    {
        "VA 2025pr (miles de millones)": vc.loc[act, "2025pr"],
        "Participación 2024p (%)": sh.loc[act, "2024p"],
        "Participación 2025pr (%)": sh.loc[act, "2025pr"],
        "Crecimiento 2024p (%)": gr.loc[act, "2024p"],
        "Crecimiento 2025pr (%)": gr.loc[act, "2025pr"],
    }
).sort_values("Participación 2025pr (%)", ascending=False)
ta.round(2).to_csv("tablas/t_pib_actividad.csv")
print(ta.round(1).to_string())
F["actividades"] = ta.round(2).reset_index().to_dict("records")

# Figura c01: crecimiento real
q = tb.loc[[c for c in tb.index if int(c[:4]) >= 2016]]
per = [c.replace("p", "p").replace("pr", "pr") for c in q.index]
fig, ax = new()
x = np.arange(len(q))
ax.axhline(0, color=HI, lw=0.8)
cm = q["Crecimiento real (%)"].values
cc_ = q["Crecimiento real Colombia (%)"].values
ax.bar(x - 0.2, cm, 0.4, color=[MH if v >= 0 else ACC for v in cm], zorder=3)
ax.bar(x + 0.2, cc_, 0.4, color=SEC, zorder=3)
for i, v in enumerate(cm):
    ax.text(
        i - 0.2,
        v + (0.4 if v >= 0 else -0.5),
        es(v),
        ha="center",
        va="bottom" if v >= 0 else "top",
        fontsize=7.5,
        color=TOP,
    )
ax.set_xticks(x)
ax.set_xticklabels(per, fontsize=8)
ax.set_ylabel("Crecimiento real anual (%)")
ax.set_ylim(min(cm.min(), cc_.min()) - 3, max(cm.max(), cc_.max()) + 3.5)
ax.legend(
    handles=[Patch(fc=MH, label=DEP), Patch(fc=SEC, label="Colombia"), Patch(fc=ACC, label=DEP + ", caída")],
    frameon=False,
    loc="upper left",
    ncol=3,
)
save(fig, "c01_pib_crecimiento")
# c02: PIB corrientes
q2 = tb.loc[[c for c in tb.index if int(c[:4]) >= 2010]]
fig, ax = new()
x = np.arange(len(q2))
v = q2["PIB corrientes (miles de millones)"].values / 1000
ax.bar(x, v, color=grad(v), zorder=3, width=0.7)
for i in range(len(v)):
    ax.text(i, v[i] + 0.3, es(v[i]), ha="center", fontsize=7, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(q2.index, fontsize=7.5, rotation=45)
ax.set_ylabel("Billones de pesos corrientes")
ax.set_ylim(0, v.max() * 1.15)
save(fig, "c02_pib_corrientes")
# c03: participación nacional
fig, ax = new()
v = q2["Participación nacional (%)"].values
ax.plot(x, v, color=MH, lw=2.6, marker="o", ms=6, markeredgecolor=HI, zorder=3)
ax.fill_between(x, v, 0, color=BG)
for i in [0, len(v) // 2, len(v) - 1]:
    ax.annotate(
        es(v[i], 2),
        (x[i], v[i]),
        xytext=(0, 8),
        textcoords="offset points",
        ha="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.set_xticks(x)
ax.set_xticklabels(q2.index, fontsize=7.5, rotation=45)
ax.set_ylabel("Participación en el PIB nacional (%)")
ax.set_ylim(0, v.max() * 1.25)
save(fig, "c03_participacion_pib")
# c04: per cápita
q3 = tb.loc[[c for c in tb.index if int(c[:4]) >= 2015]]
lines2(
    np.arange(len(q3)),
    q3["PIB per cápita (pesos)"].values / 1e6,
    q3["PIB per cápita Colombia (pesos)"].values / 1e6,
    "Millones de pesos por habitante",
    "c04_pib_percapita",
    xt=list(q3.index),
    ylim=(0, 75),
)
# c05: estructura
s2 = ta["Participación 2025pr (%)"].sort_values()
s1 = ta["Participación 2024p (%)"].reindex(s2.index)
fig, ax = new((6.5, 4.6))
hgrid(ax)
y = np.arange(len(s2))
ax.barh(y + 0.2, s2.values, 0.4, color=MH, label="2025pr", zorder=3)
ax.barh(y - 0.2, s1.values, 0.4, color=SEC, label="2024p", zorder=3)
for i, v in enumerate(s2.values):
    ax.text(v + 0.4, i + 0.2, es(v), va="center", fontsize=7.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(s2.index, fontsize=8)
ax.set_xlabel("Participación en el valor agregado de " + DEP + " (%)")
ax.set_xlim(0, max(s2.max(), s1.max()) * 1.15)
ax.legend(frameon=False, loc="lower right")
save(fig, "c05_estructura_pib")
# c06: crecimiento por ramas
g2 = ta["Crecimiento 2025pr (%)"].sort_values()
fig, ax = new((6.5, 4.6))
hgrid(ax)
y = np.arange(len(g2))
ax.axvline(0, color=HI, lw=0.8)
ax.barh(y, g2.values, color=[MH if v >= 0 else ACC for v in g2.values], zorder=3, height=0.7)
for i, v in enumerate(g2.values):
    ax.text(
        v + (0.3 if v >= 0 else -0.3),
        i,
        es(v),
        va="center",
        ha="left" if v >= 0 else "right",
        fontsize=7.5,
        color=TOP,
    )
ax.set_yticks(y)
ax.set_yticklabels(g2.index, fontsize=8)
ax.set_xlabel("Crecimiento real 2025pr (%)")
ax.set_xlim(g2.min() - 3.5, g2.max() + 3)
save(fig, "c06_crecimiento_ramas")
# Activecono: peso de Casanare en cada rama nacional y series de valor agregado
raw = pd.read_excel(archivo("anex-PIBDep-Activecono-2025pr.xlsx"), sheet_name="Cuadro 1", header=None)
names = [
    "Agropecuario",
    "Minas y canteras",
    "Industria manufacturera",
    "Electricidad, gas y agua",
    "Construcción",
    "Comercio, transporte y alojamiento",
    "Información y comunicaciones",
    "Financieras y seguros",
    "Inmobiliarias",
    "Profesionales y administrativas",
    "Admón. pública, educación y salud",
    "Artísticas y otros servicios",
    "Valor agregado bruto",
    "Impuestos",
    "PIB departamental",
]
starts = [
    i
    for i in range(len(raw))
    if str(raw.iloc[i, 0]).strip() == "Código Departamento" or str(raw.iloc[i, 0]).startswith("Código Dep")
]
yrs_ = [str(int(v)) if isinstance(v, float) else str(v) for v in raw.iloc[starts[0], 2:23]]
V = {}
P = {}
for n, s in zip(names, starts):
    blk = raw.iloc[s + 1 : s + 42]
    m = blk[blk.iloc[:, 1].astype(str).str.strip() == DEP]
    c = blk[blk.iloc[:, 1].astype(str).str.upper().str.contains("COLOMBIA|TOTAL", regex=True)]
    vm = pd.to_numeric(m.iloc[0, 2:23], errors="coerce").values
    vn = pd.to_numeric(c.iloc[0, 2:23], errors="coerce").values
    V[n] = pd.Series(vm, index=yrs_)
    P[n] = pd.Series(vm / vn * 100, index=yrs_)
V = pd.DataFrame(V).T
P = pd.DataFrame(P).T
V.round(2).to_csv("tablas/t_va_actividad_corrientes.csv")
P.round(3).to_csv("tablas/t_peso_nacional_ramas.csv")
pp = P.loc[names[:12], "2025pr"].sort_values()
print(pp.round(2).to_string())
F["peso_ramas_2025"] = pp.round(2).to_dict()
bars_h(
    list(pp.index),
    list(pp.values),
    "Peso de " + DEP + " en el valor agregado nacional de la rama, 2025pr (%)",
    "c07_peso_ramas",
    fmt=2,
    hi=["Minas y canteras"],
    fs=(6.5, 4.6),
)
serv = [
    "Electricidad, gas y agua",
    "Comercio, transporte y alojamiento",
    "Información y comunicaciones",
    "Financieras y seguros",
    "Inmobiliarias",
    "Profesionales y administrativas",
    "Admón. pública, educación y salud",
    "Artísticas y otros servicios",
]
V.loc["Servicios"] = V.loc[serv].sum()
yl = [c for c in V.columns if int(c[:4]) >= 2015]


def sector_fig(row, name):
    fig, ax = new()
    s = V.loc[row, yl].values / 1000
    x = np.arange(len(yl))
    ax.bar(x, s, color=grad(s), zorder=3, width=0.7)
    for i in range(len(s)):
        ax.text(i, s[i] + s.max() * 0.015, es(s[i], 2), ha="center", fontsize=7, color=TOP)
    ax.set_xticks(x)
    ax.set_xticklabels(yl, fontsize=7.5, rotation=45)
    ax.set_ylabel("Billones de pesos corrientes")
    ax.set_ylim(0, s.max() * 1.15)
    save(fig, name)


for row, nmf in [
    ("Agropecuario", "c08_va_agropecuario"),
    ("Minas y canteras", "c09_va_minas"),
    ("Industria manufacturera", "c10_va_industria"),
    ("Servicios", "c11_va_servicios"),
]:
    sector_fig(row, nmf)
F["va_sectores"] = {
    r: {y: round(float(V.loc[r, y]), 1) for y in ["2019", "2023", "2024p", "2025pr"]}
    for r in ["Agropecuario", "Minas y canteras", "Industria manufacturera", "Servicios", "Construcción"]
}

# ---------- Demografía: proyecciones de población del DANE recogidas en TerriData ----------
# Se guardan las series desde 2018 (año del último censo) para citar en el texto del capítulo 1.
INDICADORES_DEMOGRAFIA = [
    "Densidad poblacional",
    "Extensión",
    "Población de 60 años y más",
    "Población indígena",
    "Población menor de 15 años",
    "Población negra, mulata o afrocolombiana",
    "Población rural",
    "Población total",
    "Población total de hombres",
    "Población total de mujeres",
    "Población urbana",
    "Porcentaje población rural",
    "Tasa de dependencia",
    "Índice de envejecimiento",
]
F["demo"] = {}
for ind in INDICADORES_DEMOGRAFIA:
    # Advertencia: TerriData publica dos series para algunos años. La de la dimensión
    # "Descripción general" usa la base del censo de 2018 y la de "Censo 2005 y proyecciones DANE"
    # usa la base anterior. Para reproducir las cifras publicadas se conserva la última fila de cada
    # año en el orden del archivo, lo que en 2018 y 2019 toma la serie con base en el censo de 2005.
    # Quien replique el análisis debería usar solo la dimensión "Descripción general".
    t = td()
    s = t[(t.Indicador == ind) & (t.terr == DEP) & (t.anio >= 2018)].dropna(subset=["valor"])
    s = s.sort_values("anio", kind="stable").drop_duplicates("anio", keep="last")
    F["demo"][ind] = {str(a): float(round(v, 2)) for a, v in zip(s.anio, s.valor)}

json.dump(F, open("facts.json", "w"), ensure_ascii=False, indent=1, default=float)
