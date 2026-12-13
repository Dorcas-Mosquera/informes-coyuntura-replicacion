"""
Informe de coyuntura económica del Meta 2023-2026.
Procesamiento de datos, tablas y figuras.

Este script reúne, en el mismo orden en que se ejecutaron, los pasos del análisis con el que se
produjo el informe publicado. Cada sección tiene un título que describe lo que hace. Algunas
secciones rehacen figuras de secciones anteriores con correcciones de formato: la versión que
queda en disco al final es la que usa el documento (carpetas figuras2/ y figuras3/).

Entradas: bases de la carpeta Data (DANE, DNP, ANH, MEN, Policía Nacional, UARIV, IDC 2026) y los
          datos del perfil del MinCIT transcritos en la carpeta datos_transcritos/.
Salidas:  tablas/, tablas3/, figuras/, figuras2/, figuras3/ y tablas_apa.json.

Se ejecuta desde la carpeta meta:  python procesamiento_meta.py
Tarda entre tres y cinco minutos y necesita unos 4 GB de memoria.
"""

import os, shutil

import matplotlib

matplotlib.use("Agg")  # dibuja sin abrir ventanas
import matplotlib.pyplot as plt

# Los datos del perfil del MinCIT se transcribieron a CSV y se copian a tablas3 antes de empezar
os.makedirs("tablas3", exist_ok=True)
for _f in os.listdir("datos_transcritos"):
    shutil.copy(os.path.join("datos_transcritos", _f), os.path.join("tablas3", _f))


# ====================================================================================================
# Sección 1. Recalcular tablas del informe desde los archivos fuente
# ====================================================================================================
import pandas as pd, numpy as np, os, re, glob, warnings

warnings.filterwarnings("ignore")
from rutas import archivo, archivos


def sheet(f, s, h=None):
    return pd.read_excel(archivo(f), sheet_name=s, header=h)


os.makedirs("tablas", exist_ok=True)
os.makedirs("figuras", exist_ok=True)


# PIB totals
def blocks(df, labels=("Meta", "COLOMBIA")):
    def isyear(v):
        s = str(v).replace("pr", "").replace("p", "").strip()
        try:
            return 1990 <= float(s) <= 2030
        except:
            return False

    hr = max(range(min(len(df), 20)), key=lambda i: sum(isyear(v) for v in df.iloc[i]))
    hdr = df.iloc[hr]
    out = {}
    labcols = [c for c in df.columns if df[c].map(str).str.strip().str.upper().eq("COLOMBIA").any()]
    for k, lc in enumerate(labcols):
        nxt = labcols[k + 1] if k + 1 < len(labcols) else df.columns[-1] + 1
        yc = [c for c in df.columns if lc < c < nxt and isyear(hdr[c])]
        rows = {}
        for lab in labels:
            r = df[df[lc].map(str).str.strip().str.upper() == lab.upper()]
            if len(r):
                rows[lab] = pd.to_numeric(r.iloc[0][yc], errors="coerce").values
        out[f"b{k}"] = pd.DataFrame(rows, index=[str(hdr[c]).replace(".0", "") for c in yc]).T
    return out


pib = {}
for s in ["Cuadro 1", "Cuadro 2", "Cuadro 3"]:
    for k, t in blocks(sheet("dane_pib/anex-PIBDep-TotalDep-2025pr.xlsx", s)).items():
        pib[(s, k)] = t
print(pib[("Cuadro 1", "b0")].iloc[:, -3:])
print(pib[("Cuadro 3", "b0")].iloc[:, -3:])
print(pib[("Cuadro 2", "b1")].iloc[:, -5:])
short = {
    "Agricultura": "Agropecuario",
    "Explotación": "Minas y canteras",
    "Industrias": "Industria",
    "Suministro": "Electricidad, gas y agua",
    "Construcción": "Construcción",
    "Comercio": "Comercio, transporte y alojamiento",
    "Información": "Información y comunicaciones",
    "Actividades financieras": "Financieras",
    "Actividades inmobiliarias": "Inmobiliarias",
    "Actividades profesionales": "Profesionales y administrativas",
    "Administración": "Admón. pública, educación y salud",
    "Actividades artísticas": "Artísticas y hogares",
    "Valor agregado": "Valor agregado bruto",
    "Impuestos": "Impuestos",
    "PIB": "PIB departamental",
}


def nm(a):
    for k, v in short.items():
        if str(a).startswith(k):
            return v
    return a


def depblock(fname, sheetname, dep):
    d = sheet(fname, sheetname)
    c0 = d[0].map(str)
    i0 = [i for i, v in c0.items() if v.startswith(dep + ":")][0]
    hr = i0 + 5
    hdr = d.iloc[hr]
    blk = d.iloc[hr + 1 : hr + 18]
    yc = [c for c in d.columns if c > 2 and str(hdr[c])[:4].isdigit()]
    t = blk[[2] + yc].copy()
    t.columns = ["actividad"] + [str(hdr[c]).replace(".0", "") for c in yc]
    return t.dropna(subset=["actividad"])


def lastblock(t):
    vals = t.iloc[:, 1:]
    n = vals.shape[1] // 2
    r = vals.iloc[:, n:].copy()
    r.columns = [str(c) for c in t.columns[1 + n :]]
    r.insert(0, "actividad", t["actividad"].map(nm).values)
    return r.reset_index(drop=True)


sh = lastblock(depblock("dane_pib/anex-PIBDep-departamento-2025pr.xlsx", "Cuadro 1", "Meta"))
gr = lastblock(depblock("dane_pib/anex-PIBDep-departamento-2025pr.xlsx", "Cuadro 2", "Meta"))
sh.to_csv("tablas/pib_meta_participacion_actividad.csv", index=False)
gr.to_csv("tablas/pib_meta_crecimiento_actividad.csv", index=False)
print(sh[["actividad", "2022", "2025pr"]].round(1).head(6))


# ====================================================================================================
# Sección 2. Recalcular PIB por actividad, IPC, empleo y pobreza
# ====================================================================================================
plt.close("all")


def depblock(fname, sheetname, dep):
    d = sheet(fname, sheetname)
    i0 = [i for i, v in d[0].items() if str(v).startswith(dep + ":")][0]
    hr = i0 + 5
    hdr = d.iloc[hr]
    blk = d.iloc[hr + 1 : hr + 18]
    yc = [c for c in d.columns if c > 2 and str(hdr[c])[:4].isdigit()]
    t = blk[[2] + yc].copy()
    t.columns = ["actividad"] + [str(hdr[c]).replace(".0", "") for c in yc]
    return t.dropna(subset=["actividad"])


sh = lastblock(depblock("dane_pib/anex-PIBDep-departamento-2025pr.xlsx", "Cuadro 1", "Meta"))
gr = lastblock(depblock("dane_pib/anex-PIBDep-departamento-2025pr.xlsx", "Cuadro 2", "Meta"))
sh.to_csv("tablas/pib_meta_participacion_actividad.csv", index=False)
gr.to_csv("tablas/pib_meta_crecimiento_actividad.csv", index=False)
print(sh[["actividad", "2022", "2025pr"]].round(1).head(6).to_string())
# IPC
d6 = sheet("dane_ipc/anex-IPC-nov2026.xlsx", "6")
iv = [i for i in range(len(d6)) if str(d6.iloc[i, 0]).strip() == "Villavicencio"][0]
it = [i for i in range(len(d6)) if str(d6.iloc[i, 0]).strip() == "Total IPC"][0]
ih = [i for i in range(15) if str(d6.iloc[i, 0]).strip() == "Ciudades"][0]
ipc_div = pd.DataFrame(
    {
        "division": d6.iloc[ih, 1:14].tolist(),
        "Villavicencio": pd.to_numeric(d6.iloc[iv, 1:14]).values,
        "Nacional": pd.to_numeric(d6.iloc[it, 1:14]).values,
    }
)
ipc_div.to_csv("tablas/ipc_anual_division_nov2026.csv", index=False)
c = sheet("dane_ipc/anex-IPC-CiudadesAnuales-nov2026.xlsx", 0)
rv = [i for i in range(len(c)) if str(c.iloc[i, 1]).strip() == "Villavicencio"][0]
rt = [i for i in range(len(c)) if str(c.iloc[i, 1]).strip() == "IPC Total"][0]
ipc_m = pd.DataFrame(
    {
        "mes": c.iloc[8, 2:13].tolist(),
        "Villavicencio": pd.to_numeric(c.iloc[rv, 2:13]).values,
        "Nacional": pd.to_numeric(c.iloc[rt, 2:13]).values,
    }
)
ipc_m.to_csv("tablas/ipc_anual_mensual_2026.csv", index=False)
print(ipc_div.tail(1).to_string(), ipc_m.tail(2).to_string())
# GEIH
g = pd.ExcelFile(archivo("anex-GEIHDepartamentos-2025.xls"))


def geih(sheetname, dep="Meta"):
    t = pd.read_excel(g, sheetname, header=None)
    i = [k for k, v in t[0].items() if str(v).strip() == dep][0]
    j = i + 1
    while not any(isinstance(v, (int, float)) and not pd.isna(v) and 2000 < v < 2030 for v in t.iloc[j, 1:]):
        j += 1
    yrs = [int(v) for v in t.iloc[j, 1:] if pd.notna(v)]
    blk = t.iloc[j + 1 : j + 14]
    blk = blk[blk[0].notna()]
    out = blk.set_index(0).iloc[:, : len(yrs)]
    out.columns = yrs
    out.index = [str(x).strip() for x in out.index]
    return out.apply(pd.to_numeric, errors="coerce")


L = []
for s_, k in [
    ("Departamentos anual", "Total"),
    ("Departamentos anual hombres", "Hombres"),
    ("Departamentos anual mujeres", "Mujeres"),
]:
    o = geih(s_)
    for ind_ in [
        "Tasa Global de Participación (TGP)",
        "Tasa de Ocupación (TO)",
        "Tasa de Desocupación (TD)",
        "Población ocupada",
    ]:
        r = o.loc[ind_]
        L.append(pd.DataFrame({"sexo": k, "indicador": ind_, "anio": r.index, "valor": r.values}))
labdf = pd.concat(L)
labdf = labdf[labdf.anio >= 2015]
labdf.to_csv("tablas/mercado_laboral_meta_sexo.csv", index=False)
print(labdf[labdf.anio == 2025].to_string())
# Pobreza
P = "dane_pobreza/anex-PMDepartamental-2025.xlsx"


def grab(s, lab, n=5):
    tt = sheet(P, s)
    r = tt[tt[0].map(str).str.strip() == lab].iloc[0]
    return pd.to_numeric(r[1 : 1 + n]).values


pob = pd.DataFrame({"anio": [2021, 2022, 2023, 2024, 2025]})
for s_, k in [
    ("Pobreza Monetaria Act.Met.", "pobreza"),
    ("Pobreza Extrema Act.Met.", "extrema"),
    ("Gini", "gini"),
]:
    pob[k + "_meta"] = grab(s_, "Meta")
    pob[k + "_nacional"] = grab(s_, "Total Nacional")
pob.to_csv("tablas/pobreza_meta.csv", index=False)
rows = []
for s_, k in [("IP_Sexo Act.Met.", "pobreza"), ("IPE_Sexo Act.Met.", "extrema")]:
    for lab_ in ["Meta", "Total Nacional"]:
        v = grab(s_, lab_, 6)
        for j, (y, sx) in enumerate(
            [
                (2023, "Hombre"),
                (2023, "Mujer"),
                (2024, "Hombre"),
                (2024, "Mujer"),
                (2025, "Hombre"),
                (2025, "Mujer"),
            ]
        ):
            rows.append(dict(indicador=k, territorio=lab_, anio=y, sexo=sx, valor=v[j]))
ps = pd.DataFrame(rows)
ps.to_csv("tablas/pobreza_sexo_meta.csv", index=False)
print(pob.to_string())


# ====================================================================================================
# Sección 3. Recalcular crudo, finanzas, educación, género y víctimas
# ====================================================================================================
plt.close("all")
MES = ("ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC")
# Solo los años 2019 a 2026, que son los que analiza el informe (la carpeta Data tiene desde 2013)
fs = sorted(f for f in archivos("Produc*Crudo_20*.xlsx") if int(re.search(r"Crudo_(20\d\d)", f).group(1)) >= 2019)


def crude(f):
    x_ = pd.ExcelFile(f)
    s_ = [s for s in x_.sheet_names if pd.read_excel(f, sheet_name=s, header=None).shape[0] > 0][0]
    t = pd.read_excel(f, sheet_name=s_, header=None)
    hr = [i for i in range(30) if t.iloc[i].map(str).str.strip().str.upper().isin(["DEPARTAMENTO"]).any()][0]
    t.columns = [str(c_).strip().upper() for c_ in t.iloc[hr]]
    t = t.iloc[hr + 1 :]
    mcols = [c_ for c_ in t.columns if c_[:3] in MES]
    vals = t[mcols].apply(pd.to_numeric, errors="coerce")
    dep = t["DEPARTAMENTO"].map(str).str.upper().str.strip()
    meta = vals[dep == "META"].sum()
    nat = vals[t["DEPARTAMENTO"].notna() & ~dep.str.contains("TOTAL") & (dep != "NAN")].sum()
    return meta[meta > 0], nat[nat > 0]


res = []
for f in fs:
    y = int(re.search(r"(20\d\d)", os.path.basename(f)).group(1))
    m, a = crude(f)
    res.append(dict(anio=y, meses=len(m), meta_bpd=m.mean(), nacional_bpd=a.mean()))
cr = pd.DataFrame(res).sort_values("anio").reset_index(drop=True)
cr["participacion_pct"] = cr.meta_bpd / cr.nacional_bpd * 100
cr.to_csv("tablas/crudo_meta_bpd.csv", index=False)
print(cr.round(1).to_string())
xo = pd.ExcelFile(archivo("HistoricoOEC_Con_SGR_Para_Municipios_Periodo_2000_2025.xlsx"))
o = pd.read_excel(xo, "2000-2025", header=17)
o.columns = [str(c_).strip() for c_ in o.columns]
om = o[o["Departamento"].map(str).str.strip() == "Meta"].copy()
cols = [
    "INGRESOS TOTALES",
    "Ingresos tributarios",
    "GASTOS TOTALES",
    "Regalías",
    "Formación bruta de capital",
    "Déficit o Superávit Total",
]
for c_ in cols:
    om[c_] = pd.to_numeric(om[c_], errors="coerce")
fin = om.groupby("Año")[cols].sum().loc[2019:]
fin["pct_tributarios"] = fin["Ingresos tributarios"] / fin["INGRESOS TOTALES"] * 100
fin.reset_index().to_csv("tablas/finanzas_municipales_meta_oec.csv", index=False)
print((fin[cols] / 1e3).round(0).to_string(), fin.pct_tributarios.round(1).tolist())
men = pd.read_csv(archivo("MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR__B_SICA_Y_MEDIA_POR_DEPARTAMENTO.csv"))
men.columns = [c_.lower() for c_ in men.columns]
mm = men[men["departamento"].map(str).str.upper().str.contains("META")].sort_values("año")
ed = mm[
    [
        "año",
        "cobertura_neta",
        "cobertura_bruta",
        "cobertura_neta_transición",
        "cobertura_neta_primaria",
        "cobertura_neta_secundaria",
        "cobertura_neta_media",
        "deserción",
        "aprobación",
        "reprobación",
    ]
].rename(columns={"año": "anio"})
ed = ed[ed.anio >= 2015]
ed.to_csv("tablas/educacion_meta_men.csv", index=False)
g_rows = []
for fn, k in [
    ("Reporte_Delito_Violencia_Intrafamiliar_Polic_a_Nacional.csv", "Violencia intrafamiliar"),
    ("Reporte__Delitos_sexuales_Polic_a_Nacional.csv", "Delitos sexuales"),
]:
    v = pd.read_csv(archivo(fn), dtype=str)
    v.columns = [c_.upper().replace(" ", "_") for c_ in v.columns]
    v = v[v.DEPARTAMENTO.str.upper().str.strip() == "META"].copy()
    v["anio"] = pd.to_datetime(v.FECHA_HECHO, dayfirst=True, errors="coerce").dt.year
    v["CANTIDAD"] = pd.to_numeric(v.CANTIDAD, errors="coerce")
    p = v.pivot_table(index="anio", columns="GENERO", values="CANTIDAD", aggfunc="sum").fillna(0)
    for y in p.index:
        if y >= 2015:
            g_rows.append(
                dict(
                    delito=k,
                    anio=int(y),
                    mujeres=p.loc[y].get("FEMENINO", 0),
                    hombres=p.loc[y].get("MASCULINO", 0),
                )
            )
gv = pd.DataFrame(g_rows)
gv["pct_mujeres"] = gv.mujeres / (gv.mujeres + gv.hombres) * 100
gv.to_csv("tablas/violencia_genero_meta_policia.csv", index=False)
print(gv[gv.anio >= 2024].round(1).to_string())
vic = pd.read_csv(
    archivo("victimas_meta_agregado_9qih-4vkc.csv"), encoding="utf-8", encoding_errors="replace"
)
for c_ in ["per_ocu", "per_ubic", "eventos"]:
    vic[c_] = pd.to_numeric(vic[c_], errors="coerce")
last = vic[vic.fecha_corte == "31/10/2026"]
dh = last.groupby("hecho")[["per_ocu", "eventos"]].sum().sort_values("per_ocu", ascending=False).reset_index()
dh["hecho"] = dh.hecho.str.replace("�", "ó")
dh.to_csv("tablas/victimas_meta_hecho_ruv.csv", index=False)
pdet = [
    "Vistahermosa",
    "Mapiripan",
    "Puerto Rico",
    "Mesetas",
    "La Macarena",
    "Puerto Lleras",
    "Puerto Concordia",
    "Uribe",
]
mm_ = pd.DataFrame({"personas_ocurrencia": last.groupby("ciudad_municipio").per_ocu.sum()}).sort_values(
    "personas_ocurrencia", ascending=False
)
mm_["pdet"] = mm_.index.isin(pdet)
mm_.to_csv("tablas/victimas_meta_municipio_ruv.csv")
print(
    dh.head(5).to_string(),
    last.groupby("sexo").per_ocu.sum().to_dict(),
    round(mm_[mm_.pdet].personas_ocurrencia.sum() / mm_.personas_ocurrencia.sum() * 100, 1),
)


# ====================================================================================================
# Sección 4. Dibujar las 10 figuras finales con la paleta del informe
# ====================================================================================================
plt.close("all")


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


import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

apply_figure_style(sizes=(10, 9, 8))
BG, SEC, MID, MH, HI, TOP, ACC = "#daf8e3", "#97ebdb", "#00c2c7", "#0086ad", "#005582", "#00304a", "#ff8a7a"
plt.rcParams.update(
    {
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.facecolor": BG,
        "text.color": HI,
        "axes.labelcolor": HI,
        "xtick.color": HI,
        "ytick.color": HI,
        "axes.edgecolor": HI,
        "axes.titlecolor": TOP,
        "savefig.dpi": 300,
    }
)
W = 7.2


def finish(fig, name):
    fig.savefig(f"figuras/{name}.png")
    f_ = {k: v for k, v in render_check(fig, final_width_in=W, min_pt=7).items() if v}
    print(name, f_ or "ok")
    plt.close(fig)


pc = pib[("Cuadro 2", "b1")]
yrs = [c_ for c_ in pc.columns if c_[:4].isdigit() and int(c_[:4]) >= 2019]
# Methods: fig01_pib_crecimiento.png
# 1. Tasas de crecimiento real del PIB (series encadenadas de volumen, base 2015) del Meta y de Colombia, DANE cuentas departamentales 2025pr.
# 2. 2024 provisional y 2025 preliminar según DANE.
fig, ax = plt.subplots(figsize=(W, 3.0))
xs = range(len(yrs))
ax.axhline(0, color=SEC, lw=1)
ax.plot(xs, pc.loc["Meta", yrs], color=TOP, marker="o", lw=2, label="Meta")
ax.plot(xs, pc.loc["COLOMBIA", yrs], color=MH, marker="s", ls="--", lw=1.6, label="Colombia")
for i, y in enumerate(yrs):
    v = pc.loc["Meta", y]
    off = (18, -3) if v < 0 else ((0, -15) if y == "2022" else (0, 7))
    ax.annotate(
        f"{v:.1f}".replace(".", ","),
        (i, v),
        textcoords="offset points",
        xytext=off,
        ha="center",
        fontsize=8,
        color=TOP,
    )
ax.set_xticks(list(xs))
ax.set_xticklabels(yrs)
ax.set_ylabel("Crecimiento real (%)")
ax.set_ylim(-11, 13)
ax.set_title("El Meta creció 2,5 % en 2025, casi al ritmo del país (2,6 %)")
ax.legend(loc="lower right")
finish(fig, "fig01_pib_crecimiento")
# Methods: fig02_pib_estructura.png
# 1. Participación de cada rama en el PIB del Meta a precios corrientes, DANE cuentas departamentales 2025pr.
# 2. Ramas con más de 2 % de participación en 2025pr; 2022 como año de comparación.
s2 = sh.set_index("actividad")
s2 = s2.loc[[a for a in s2.index if a not in ("Valor agregado bruto", "PIB departamental")]]
s2 = s2[s2["2025pr"] > 2].sort_values("2025pr")
fig, ax = plt.subplots(figsize=(W, 3.6))
y = np.arange(len(s2))
ax.barh(y - 0.2, s2["2022"], height=0.38, color=SEC, edgecolor=HI, lw=0.6, label="2022")
ax.barh(y + 0.2, s2["2025pr"], height=0.38, color=HI, label="2025pr")
for i, v in enumerate(s2["2025pr"]):
    ax.text(v + 0.6, i + 0.2, f"{v:.1f}".replace(".", ","), va="center", fontsize=8, color=HI)
ax.set_yticks(y)
ax.set_yticklabels(s2.index)
ax.set_xlabel("Participación en el PIB del Meta (%)")
ax.set_title("La minería pasó de 51,5 % a 35,1 % del PIB; el agro subió a 20,8 %")
ax.legend(loc="lower right")
finish(fig, "fig02_pib_estructura")
# Methods: fig03_crudo.png
# 1. Producción fiscalizada de crudo por campo (ANH), sumada para el Meta y para el país.
# 2. Promedio de barriles por día de los meses con reporte; 2026 cubre enero a septiembre (barra en acento).
fig, ax = plt.subplots(figsize=(W, 3.0))
ax.bar(cr.anio.map(str), cr.meta_bpd / 1000, color=[HI] * (len(cr) - 1) + [ACC], edgecolor=TOP, lw=0.5)
for i, (v, p) in enumerate(zip(cr.meta_bpd / 1000, cr.participacion_pct)):
    ax.text(i, v + 6, f"{p:.0f} %", ha="center", fontsize=8, color=TOP)
ax.text(len(cr) - 1, 30, "ene-sep", ha="center", fontsize=8, color=TOP)
ax.set_ylabel("Miles de barriles por día")
ax.set_ylim(0, 500)
ax.set_title("El Meta produce casi 6 de cada 10 barriles del país (etiqueta: participación)")
finish(fig, "fig03_crudo")
# Methods: fig04_ipc.png
# 1. a: variación anual (12 meses) del IPC por mes de 2026, Villavicencio y total nacional, DANE.
# 2. b: variación anual a noviembre de 2026 por división de gasto, Villavicencio y nacional.
fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 3.4), gridspec_kw={"width_ratios": [1, 1.35]})
mx = range(len(ipc_m))
ab = [str(m_)[:3] for m_ in ipc_m.mes]
a1.plot(mx, ipc_m.Villavicencio, color=TOP, marker="o", lw=2, label="Villavicencio")
a1.plot(mx, ipc_m.Nacional, color=MH, marker="s", ls="--", label="Nacional")
a1.set_xticks(list(mx)[::2])
a1.set_xticklabels(ab[::2])
a1.set_ylabel("Inflación anual (%)")
a1.set_title("Inflación 2026 por mes")
a1.legend(loc="upper left", fontsize=8)
a1.margins(0.06)
dv = ipc_div[ipc_div.division != "Total"].copy()
dv["short"] = [
    "Alimentos",
    "Alcohol y tabaco",
    "Vestido",
    "Vivienda y servicios",
    "Muebles y hogar",
    "Salud",
    "Transporte",
    "Información y com.",
    "Recreación",
    "Educación",
    "Restaurantes y hoteles",
    "Diversos",
]
dv = dv.sort_values("Villavicencio")
y_ = np.arange(len(dv))
a2.barh(y_ + 0.2, dv.Villavicencio, height=0.38, color=HI, label="Villavicencio")
a2.barh(y_ - 0.2, dv.Nacional, height=0.38, color=SEC, edgecolor=HI, lw=0.6, label="Nacional")
a2.set_yticks(y_)
a2.set_yticklabels(dv.short)
a2.set_xlabel("Variación anual nov. 2026 (%)")
a2.set_title("Por división de gasto")
a2.legend(loc="lower right", fontsize=8)
panel_letter(a1, "a")
panel_letter(a2, "b", dx=-0.45)
fig.tight_layout()
finish(fig, "fig04_ipc")
# Methods: fig05_empleo_sexo.png
# 1. Tasa de desocupación y tasa global de participación del Meta por sexo, GEIH anexo departamental anual 2025 (DANE).
L2 = labdf[labdf.anio >= 2019]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 3.0))
for k, (c_, m_, ls, lw) in {
    "Total": (MID, "o", "-", 2.6),
    "Hombres": (MH, "s", "--", 1.6),
    "Mujeres": (TOP, "^", ":", 1.8),
}.items():
    for ax_, ind_ in [(a1, "Tasa de Desocupación (TD)"), (a2, "Tasa Global de Participación (TGP)")]:
        q = L2[(L2.sexo == k) & (L2.indicador == ind_)]
        ax_.plot(q.anio, q.valor, color=c_, marker=m_, ls=ls, lw=lw, label=k, markeredgecolor=TOP)
a1.set_title("Desempleo (%)")
a2.set_title("Participación laboral (%)")
a1.legend(fontsize=8, loc="upper right")
for ax_ in (a1, a2):
    ax_.set_xticks(range(2019, 2026))
    ax_.set_xticklabels([str(z) for z in range(2019, 2026)], fontsize=7.5)
    ax_.margins(0.06)
panel_letter(a1, "a")
panel_letter(a2, "b")
fig.tight_layout()
finish(fig, "fig05_empleo_sexo")
# Methods: fig06_pobreza.png
# 1. a: incidencia de pobreza monetaria y extrema, Meta y total nacional, DANE pobreza monetaria departamental 2025.
# 2. b: incidencia de pobreza monetaria por sexo de la persona, 2025.
fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 3.1), gridspec_kw={"width_ratios": [1.5, 1]})
a1.plot(pob.anio, pob.pobreza_meta, color=TOP, marker="o", lw=2, label="Pobreza, Meta")
a1.plot(pob.anio, pob.pobreza_nacional, color=MH, marker="s", ls="--", label="Pobreza, nacional")
a1.plot(pob.anio, pob.extrema_meta, color=TOP, marker="o", lw=1.2, ls=":", label="Extrema, Meta")
a1.plot(pob.anio, pob.extrema_nacional, color=MH, marker="s", lw=1.2, ls=":", label="Extrema, nacional")
a1.set_ylabel("% de personas")
a1.set_ylim(0, 52)
a1.set_xticks(pob.anio)
a1.legend(fontsize=7.5, ncol=2, loc="upper center")
a1.set_title("Pobreza monetaria 2021-2025")
q = ps[(ps.indicador == "pobreza") & (ps.anio == 2025)]
gv_ = lambda t_, s_: q[(q.territorio == t_) & (q.sexo == s_)].valor.iloc[0]
lbl = ["Meta\nhombres", "Meta\nmujeres", "Nacional\nhombres", "Nacional\nmujeres"]
vals = [
    gv_("Meta", "Hombre"),
    gv_("Meta", "Mujer"),
    gv_("Total Nacional", "Hombre"),
    gv_("Total Nacional", "Mujer"),
]
a2.bar(lbl, vals, color=[SEC, TOP, SEC, TOP], edgecolor=TOP, lw=0.8)
for i, v in enumerate(vals):
    a2.text(i, v + 0.6, f"{v:.1f}".replace(".", ","), ha="center", fontsize=8)
a2.set_title("Por sexo, 2025 (%)")
a2.set_ylim(0, 35)
a2.tick_params(axis="x", labelsize=8)
panel_letter(a1, "a")
panel_letter(a2, "b")
fig.tight_layout()
finish(fig, "fig06_pobreza")
# Methods: fig07_educacion.png
# 1. Cobertura neta por nivel y tasa de deserción intraanual total del Meta, MEN estadísticas por departamento (datos.gov.co), 2019-2024.
e = ed[ed.anio >= 2019]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 3.0), gridspec_kw={"width_ratios": [1.6, 1]})
for col, (c_, m_, ls, lab_) in {
    "cobertura_neta_primaria": (TOP, "o", "-", "Primaria"),
    "cobertura_neta_secundaria": (MH, "s", "--", "Secundaria"),
    "cobertura_neta_transición": (HI, "D", ":", "Transición"),
    "cobertura_neta_media": (MID, "^", "-", "Media"),
}.items():
    a1.plot(e.anio, e[col], color=c_, marker=m_, ls=ls, lw=1.8, markeredgecolor=TOP, label=lab_)
a1.set_ylim(30, 100)
a1.set_ylabel("Cobertura neta (%)")
a1.set_title("Cobertura neta por nivel")
a1.legend(fontsize=7.5, ncol=2, loc="lower left")
a1.set_xticks(e.anio)
a2.bar(e.anio.map(str), e["deserción"], color=HI)
a2.set_title("Deserción total (%)")
a2.tick_params(axis="x", labelsize=7.5)
for i, v in enumerate(e["deserción"]):
    a2.text(i, v + 0.1, f"{v:.1f}".replace(".", ","), ha="center", fontsize=7.5)
panel_letter(a1, "a")
panel_letter(a2, "b")
fig.tight_layout()
finish(fig, "fig07_educacion")
# Methods: fig08_finanzas.png
# 1. Operaciones efectivas de caja de los 29 municipios del Meta sumadas (DNP, incluye SGR), millones de pesos corrientes convertidos a billones.
# 2. Ingresos y gastos totales por año; la etiqueta es el déficit o superávit total reportado, en acento cuando es déficit.
fn_ = fin.reset_index()
x_ = np.arange(len(fn_))
fig, ax = plt.subplots(figsize=(W, 3.0))
ax.bar(x_ - 0.2, fn_["INGRESOS TOTALES"] / 1e6, width=0.38, color=HI, label="Ingresos totales")
ax.bar(
    x_ + 0.2, fn_["GASTOS TOTALES"] / 1e6, width=0.38, color=SEC, edgecolor=HI, lw=0.6, label="Gastos totales"
)
for i, d_ in enumerate(fn_["Déficit o Superávit Total"] / 1e3):
    ax.text(
        i,
        max(fn_["INGRESOS TOTALES"].iloc[i], fn_["GASTOS TOTALES"].iloc[i]) / 1e6 + 0.08,
        f"{d_:+,.0f}".replace(",", "."),
        ha="center",
        fontsize=8,
        color=TOP,
        fontweight="bold" if d_ < 0 else "normal",
        bbox=dict(boxstyle="round,pad=0.2", fc=ACC, ec="none") if d_ < 0 else None,
    )
ax.set_xticks(x_)
ax.set_xticklabels(fn_["Año"])
ax.set_ylabel("Billones de pesos corrientes")
ax.set_ylim(0, 3.8)
ax.set_title("Municipios del Meta: déficit en 2024 y 2025 (etiqueta: saldo, miles de millones)")
ax.legend(loc="upper left", fontsize=8)
finish(fig, "fig08_finanzas")
# Methods: fig09_violencia_genero.png
# 1. Casos de violencia intrafamiliar y delitos sexuales en el Meta por año y sexo de la víctima, Policía Nacional (datos.gov.co).
# 2. 2026 cubre enero a octubre.
fig, axs = plt.subplots(1, 2, figsize=(W, 3.2))
for ax_, dl, top_ in zip(axs, ["Violencia intrafamiliar", "Delitos sexuales"], [4300, 1300]):
    q = gv[(gv.delito == dl) & (gv.anio >= 2019)]
    xx = q.anio.map(str).tolist()
    xx[-1] = "2026*"
    ax_.bar(xx, q.mujeres, color=TOP, label="Mujeres")
    ax_.bar(xx, q.hombres, bottom=q.mujeres, color=SEC, edgecolor=HI, lw=0.6, label="Hombres")
    ax_.set_title(dl)
    ax_.tick_params(axis="x", labelsize=7.5)
    ax_.set_ylim(0, top_)
    for i, (m_, p_) in enumerate(zip(q.mujeres, q.pct_mujeres)):
        ax_.text(i, m_ / 2, f"{p_:.0f}%", ha="center", va="center", fontsize=7, color="white")
axs[0].set_ylabel("Casos")
axs[0].legend(fontsize=8, loc="upper center", ncol=2)
panel_letter(axs[0], "a")
panel_letter(axs[1], "b")
fig.tight_layout()
finish(fig, "fig09_violencia_genero")
# Methods: fig10_victimas.png
# 1. a: personas víctimas por hecho victimizante ocurrido en el Meta, RUV con corte 31/10/2026 (datos.gov.co); una persona puede contar en más de un hecho; se omite "sin información".
# 2. b: diez municipios con más registros por ocurrencia; acento = municipios PDET.
short_h = {
    "Acto terrorista / Atentados / Combates / Enfrentamientos / Hostigamientos": "Actos terroristas y combates",
    "Perdida de Bienes Muebles o Inmuebles": "Pérdida de bienes",
}
hh = dh[dh.hecho != "Sin informacion"].head(8).iloc[::-1]
nmh = [
    ("Delitos sexuales" if h_.startswith("Delitos contra la libertad") else short_h.get(h_, h_))
    for h_ in hh.hecho
]
t10 = mm_.head(10).iloc[::-1]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(W, 3.4))
a1.barh(nmh, hh.per_ocu / 1000, color=HI)
a1.set_xscale("log")
a1.set_xlabel("Miles de personas (escala log)")
a1.set_title("Por hecho victimizante")
a1.set_xticks([1, 10, 100])
a1.set_xticklabels(["1", "10", "100"])
a2.barh(
    t10.index,
    t10.personas_ocurrencia / 1000,
    color=[ACC if p else HI for p in t10.pdet],
    edgecolor=TOP,
    lw=0.5,
)
a2.set_xlabel("Miles de registros")
a2.set_title("Municipios (coral = PDET)")
panel_letter(a1, "a", dx=-0.9)
panel_letter(a2, "b", dx=-0.45)
fig.tight_layout()
finish(fig, "fig10_victimas")


# ====================================================================================================
# Sección 5. Tablas adicionales: PIB total y per cápita, IDC 33 departamentos, ocupados por rama, nacimientos
# ====================================================================================================
plt.close("all")
import pandas as pd, numpy as np, os, re, warnings

warnings.filterwarnings("ignore")
from rutas import archivo, archivos

T = "tablas"


def sheet(f, s, h=None):
    return pd.read_excel(archivo(f), sheet_name=s, header=h)


def isyear(v):
    s = str(v).replace("pr", "").replace("p", "").strip()
    try:
        return 1990 <= float(s) <= 2030
    except:
        return False


def blocks(df, labels=("Meta", "COLOMBIA")):
    hr = max(range(min(len(df), 20)), key=lambda i: sum(isyear(v) for v in df.iloc[i]))
    hdr = df.iloc[hr]
    out = []
    labcols = [c for c in df.columns if df[c].map(str).str.strip().str.upper().eq("COLOMBIA").any()]
    for k, lc in enumerate(labcols):
        nxt = labcols[k + 1] if k + 1 < len(labcols) else df.columns[-1] + 1
        yc = [c for c in df.columns if lc < c < nxt and isyear(hdr[c])]
        rows = {}
        for lab in labels:
            r = df[df[lc].map(str).str.strip().str.upper() == lab.upper()]
            if len(r):
                rows[lab] = pd.to_numeric(r.iloc[0][yc], errors="coerce").values
        out.append(pd.DataFrame(rows, index=[str(hdr[c]).replace(".0", "") for c in yc]))
    return out


F = "dane_pib/anex-PIBDep-TotalDep-2025pr.xlsx"
c1 = blocks(sheet(F, "Cuadro 1"))
c2 = blocks(sheet(F, "Cuadro 2"))
c3 = blocks(sheet(F, "Cuadro 3"))
pibt = pd.DataFrame(
    {
        "periodo": c1[0].index,
        "pib_corr_meta": c1[0].Meta.values,
        "pib_corr_col": c1[0].COLOMBIA.values,
        "part_meta": c1[1].Meta.values,
    }
)
pibt = pibt.merge(
    pd.DataFrame({"periodo": c2[1].index, "crec_meta": c2[1].Meta.values, "crec_col": c2[1].COLOMBIA.values}),
    how="left",
).merge(
    pd.DataFrame({"periodo": c3[0].index, "pc_meta": c3[0].Meta.values, "pc_col": c3[0].COLOMBIA.values}),
    how="left",
)
pibt["anio"] = pibt.periodo.str[:4].astype(int)
pibt.to_csv(f"{T}/pib_meta_totales.csv", index=False)
print(pibt.tail(4).round(2).to_string())
# IDC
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
print(len(idc))
print(idc[idc.p2026.isna()])
# Norte de Santander's 2026 score printed on next line (5,39)
idc.loc[idc.depto == "Norte de Santander", "p2026"] = float(re.search(r"\n5,39\n", tx) and 5.39)
idc.to_csv(f"{T}/idc_2026_departamentos.csv", index=False)
print(idc[idc.depto == "Meta"])
# GEIH ramas
g = pd.ExcelFile(archivo("anex-GEIHDepartamentos-2025.xls"))
t = pd.read_excel(g, "Ocu ramas anual  Dptos CIIU 4", header=None)
i = [k for k, v in t[0].items() if str(v).strip() == "Meta"][0]
j = [k for k in range(i, i + 6) if str(t.iloc[k, 0]).strip() == "Total ocupados"][0]
hdr = t.iloc[j - 2]
yc = [c for c in t.columns if isyear(hdr[c])]
ram = t.iloc[j : j + 16, [0] + yc]
ram.columns = ["rama"] + [int(float(hdr[c])) for c in yc]
ram.to_csv(f"{T}/ocupados_rama_meta.csv", index=False)
print(ram[["rama", 2025]].to_string())
bir = []
for y in [2024, 2025]:
    tb = pd.read_excel(archivo(f"nacimientos_dane_{y}.xlsx"), sheet_name="Cuadro7", header=None)
    r = tb[tb[2].map(str).str.contains("Meta", case=False)].iloc[0]
    n = tb.iloc[9]
    bir.append(
        dict(
            anio=y,
            meta_total=r[4],
            meta_10_14=r[5],
            meta_15_19=r[6],
            nac_total=n[4],
            nac_10_14=n[5],
            nac_15_19=n[6],
        )
    )
b = pd.DataFrame(bir)
b["meta_pct_adolescentes"] = (b.meta_10_14 + b.meta_15_19) / b.meta_total * 100
b["nac_pct_adolescentes"] = (b.nac_10_14 + b.nac_15_19) / b.nac_total * 100
b.to_csv(f"{T}/nacimientos_meta_edad_madre.csv", index=False)
print(b.round(1).to_string())


# ====================================================================================================
# Sección 6. Revisar columnas del shapefile municipal
# ====================================================================================================
plt.close("all")
import geopandas as gpd

gdf = gpd.read_file(archivo("MGN_ADM_MPIO_GRAFICO.shp"))
print(gdf.columns.tolist(), gdf.crs)
print(gdf.drop(columns="geometry").head(2).to_string())


# ====================================================================================================
# Sección 7. Dibujar los 26 gráficos nuevos: fondo blanco, sin títulos internos, tamaño y tipografía uniformes
# ====================================================================================================
plt.close("all")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter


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


def new():
    fig, ax = plt.subplots(figsize=FS)
    ax.grid(axis="y", color=SEC, ls="--", lw=0.6, alpha=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    return fig, ax


def hgrid(ax):
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=SEC, ls="--", lw=0.6, alpha=0.8)


def save(fig, name):
    fig.savefig(f"figuras2/{name}.png", bbox_inches=None)
    f_ = {k: v for k, v in render_check(fig, final_width_in=6.5, min_pt=7).items() if v}
    print(name, f_ or "ok")
    plt.close(fig)


def es(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def grad(vals):
    v = np.asarray(vals, float)
    n = (v - v.min()) / (v.max() - v.min() + 1e-9)
    return [CM(0.25 + 0.75 * x) for x in n]


os.makedirs("figuras2", exist_ok=True)
L = lambda f: pd.read_csv(f"tablas/{f}")
pibt = L("pib_meta_totales.csv")
sh = L("pib_meta_participacion_actividad.csv")
gr = L("pib_meta_crecimiento_actividad.csv")
cr = L("crudo_meta_bpd.csv")
ipc_m = L("ipc_anual_mensual_2026.csv")
ipc_div = L("ipc_anual_division_nov2026.csv")
fin = L("finanzas_municipales_meta_oec.csv")
idc = L("idc_2026_departamentos.csv")
lab = L("mercado_laboral_meta_sexo.csv")
ram = L("ocupados_rama_meta.csv")
pob = L("pobreza_meta.csv")
ps = L("pobreza_sexo_meta.csv")
ed = L("educacion_meta_men.csv")
bir = L("nacimientos_meta_edad_madre.csv")
gv = L("violencia_genero_meta_policia.csv")
dh = L("victimas_meta_hecho_ruv.csv")


def lines(ax, x, ym, yn, lm="Meta", ln="Colombia", fill=True, fmt=1, ylab=""):
    if fill:
        ax.fill_between(x, ym, alpha=1, color=BG, zorder=1)
    ax.plot(x, yn, color=TOP, ls="--", lw=1.5, marker="s", ms=5, label=ln, zorder=3)
    ax.plot(x, ym, color=MH, lw=2.6, marker="o", ms=6.5, markeredgecolor=HI, label=lm, zorder=4)
    ax.scatter([x[-1]], [ym[-1]], s=90, color=ACC, edgecolor=TOP, zorder=5)
    ax.annotate(
        es(ym[-1], fmt),
        (x[-1], ym[-1]),
        xytext=(8, 4),
        textcoords="offset points",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
    ax.set_ylabel(ylab)
    ax.legend(frameon=False, loc="best")


p = pibt[pibt.anio >= 2015].reset_index(drop=True)
xl = p.periodo.tolist()
# Methods: g01_pib_crecimiento.png
# 1. Crecimiento real del PIB (series encadenadas de volumen, base 2015), Meta y Colombia, DANE cuentas departamentales 2025pr.
q = p[p.anio >= 2016]
fig, ax = new()
x = np.arange(len(q))
ax.axhline(0, color=HI, lw=0.8)
ax.bar(x - 0.2, q.crec_meta, 0.4, color=[MH if v >= 0 else ACC for v in q.crec_meta], label="Meta", zorder=3)
ax.bar(x + 0.2, q.crec_col, 0.4, color=SEC, edgecolor=HI, lw=0.5, label="Colombia", zorder=3)
for i, v in enumerate(q.crec_meta):
    ax.text(i - 0.2, v + (0.4 if v >= 0 else -0.9), es(v), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(q.periodo, rotation=0, fontsize=8)
ax.set_ylabel("Crecimiento real anual (%)")
ax.legend(frameon=False, loc="upper left", ncol=2)
save(fig, "g01_pib_crecimiento")
# Methods: g02_pib_percapita.png
# 1. PIB por habitante a precios corrientes, Meta y Colombia, DANE cuentas departamentales 2025pr.
fig, ax = new()
x = np.arange(len(p))
lines(ax, x, (p.pc_meta / 1e6).values, (p.pc_col / 1e6).values, ylab="Millones de pesos por habitante")
ax.set_xticks(x)
ax.set_xticklabels(xl, fontsize=8)
ax.set_ylim(0, 60)
save(fig, "g02_pib_percapita")
# Methods: g03_participacion_pib.png
# 1. Participación del PIB corriente del Meta en el PIB nacional, DANE cuentas departamentales 2025pr, 2005-2025pr.
fig, ax = new()
pa = pibt
x = np.arange(len(pa))
ax.fill_between(x, pa.part_meta, color=BG)
ax.plot(x, pa.part_meta, color=MH, lw=2.6, marker="o", ms=5, markeredgecolor=HI)
k = pa.part_meta.idxmax()
ax.scatter([k], [pa.part_meta[k]], s=90, color=ACC, edgecolor=TOP, zorder=5)
ax.annotate(
    f"Máximo {es(pa.part_meta[k],2)} % ({pa.periodo[k]})",
    (k, pa.part_meta[k]),
    xytext=(10, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
ax.annotate(
    es(pa.part_meta.iloc[-1], 2) + " %",
    (x[-1], pa.part_meta.iloc[-1]),
    xytext=(-6, 10),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
    fontweight="bold",
    ha="right",
)
ax.set_xticks(x[::2])
ax.set_xticklabels(pa.periodo[::2], fontsize=8)
ax.set_ylabel("Participación en el PIB nacional (%)")
ax.set_ylim(0, 6.5)
save(fig, "g03_participacion_pib")
# Methods: g04_estructura_pib.png
# 1. Participación de cada rama en el PIB corriente del Meta, 2022 y 2025pr, DANE; ramas con más de 2 % en 2025pr.
s2 = sh.set_index("actividad")
s2 = s2.loc[[a for a in s2.index if a not in ("Valor agregado bruto", "PIB departamental")]]
s2 = s2[s2["2025pr"] > 2].sort_values("2025pr")
fig, ax = new()
hgrid(ax)
y = np.arange(len(s2))
ax.barh(y - 0.2, s2["2022"], 0.38, color=SEC, label="2022", zorder=3)
ax.barh(y + 0.2, s2["2025pr"], 0.38, color=grad(s2["2025pr"]), label="2025pr", zorder=3)
for i, v in enumerate(s2["2025pr"]):
    ax.text(v + 0.6, i + 0.2, es(v), va="center", fontsize=LBL, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(s2.index)
ax.set_xlabel("Participación en el PIB del Meta (%)")
ax.legend(frameon=False, loc="lower right")
save(fig, "g04_estructura_pib")
# Methods: g05_crecimiento_ramas.png
# 1. Crecimiento real por rama de actividad en el Meta, 2025pr, DANE (series encadenadas de volumen).
# Se usa la última columna de la tabla, que es el crecimiento real de 2025pr
g2 = gr.set_index("actividad").iloc[:, -1]
g2 = g2.drop(
    [i for i in g2.index if i in ("Valor agregado bruto", "Impuestos", "PIB departamental")]
).sort_values()
fig, ax = new()
hgrid(ax)
y = np.arange(len(g2))
ax.barh(y, g2, color=[ACC if v < 0 else c for v, c in zip(g2, grad(g2.clip(lower=0)))], zorder=3)
ax.axvline(0, color=HI, lw=0.8)
for i, v in enumerate(g2):
    ax.text(
        v + (0.2 if v >= 0 else -0.2),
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
ax.set_xlim(-2, 11.5)
save(fig, "g05_crecimiento_ramas")
# Methods: g06_crudo.png
# 1. Producción fiscalizada de crudo por campo (ANH), suma del Meta, promedio de barriles por día de los meses reportados; 2026 enero-septiembre.
fig, ax = new()
x = cr.anio.map(str).tolist()
x[-1] = "2026*"
ax.bar(
    x,
    cr.meta_bpd / 1000,
    color=grad(cr.meta_bpd[:-1].tolist() + [cr.meta_bpd.iloc[-1]])[:-1] + [ACC],
    zorder=3,
    width=0.7,
)
for i, (v, pp) in enumerate(zip(cr.meta_bpd / 1000, cr.participacion_pct)):
    ax.text(i, v + 8, f"{es(v,0)}", ha="center", fontsize=LBL, color=TOP, fontweight="bold")
    ax.text(i, v / 2, f"{pp:.0f} %\ndel país", ha="center", va="center", fontsize=7.5, color="white")
ax.set_ylabel("Miles de barriles por día")
ax.set_ylim(0, 500)
save(fig, "g06_crudo")
# Methods: g07_ipc_mensual.png
# 1. Variación anual (12 meses) del IPC por mes de 2026, Villavicencio y total nacional, DANE.
fig, ax = new()
x = np.arange(len(ipc_m))
lines(
    ax,
    x,
    ipc_m.Villavicencio.values,
    ipc_m.Nacional.values,
    lm="Villavicencio",
    ln="Nacional",
    fill=False,
    fmt=2,
    ylab="Inflación anual (%)",
)
ax.annotate(
    es(ipc_m.Nacional.iloc[-1], 2),
    (x[-1], ipc_m.Nacional.iloc[-1]),
    xytext=(8, -10),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
ax.set_xticks(x)
ax.set_xticklabels([m[:3] for m in ipc_m.mes])
ax.set_ylim(5, 7.3)
save(fig, "g07_ipc_mensual")
# Methods: g08_ipc_divisiones.png
# 1. Variación anual del IPC a noviembre de 2026 por división de gasto, Villavicencio frente a nacional, DANE.
dv = ipc_div[ipc_div.division != "Total"].copy()
dv["short"] = [
    "Alimentos",
    "Alcohol y tabaco",
    "Vestido",
    "Vivienda y servicios",
    "Muebles y hogar",
    "Salud",
    "Transporte",
    "Información y com.",
    "Recreación",
    "Educación",
    "Restaurantes y hoteles",
    "Diversos",
]
dv = dv.sort_values("Villavicencio")
fig, ax = new()
hgrid(ax)
y = np.arange(len(dv))
for i, (a, b_) in enumerate(zip(dv.Nacional, dv.Villavicencio)):
    ax.plot([a, b_], [i, i], color=SEC, lw=3, zorder=2)
ax.scatter(dv.Nacional, y, s=55, color="white", edgecolor=TOP, lw=1.4, label="Nacional", zorder=3)
ax.scatter(
    dv.Villavicencio,
    y,
    s=70,
    color=[ACC if v > n else MH for v, n in zip(dv.Villavicencio, dv.Nacional)],
    edgecolor=TOP,
    label="Villavicencio",
    zorder=4,
)
ax.set_yticks(y)
ax.set_yticklabels(dv.short)
ax.set_xlabel("Variación anual noviembre 2026 (%)")
ax.legend(frameon=False, loc="lower right")
save(fig, "g08_ipc_divisiones")
# Methods: g09_finanzas.png
# 1. Operaciones efectivas de caja de los 29 municipios del Meta sumadas (DNP, incluye SGR), en billones de pesos corrientes; etiqueta = déficit o superávit total.
fig, ax = new()
x = np.arange(len(fin))
ax.bar(x - 0.2, fin["INGRESOS TOTALES"] / 1e6, 0.4, color=MH, label="Ingresos totales", zorder=3)
ax.bar(x + 0.2, fin["GASTOS TOTALES"] / 1e6, 0.4, color=SEC, label="Gastos totales", zorder=3)
for i, d_ in enumerate(fin["Déficit o Superávit Total"] / 1e3):
    ax.text(
        i,
        max(fin["INGRESOS TOTALES"][i], fin["GASTOS TOTALES"][i]) / 1e6 + 0.1,
        ("+" if d_ > 0 else "") + es(d_, 0),
        ha="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.25", fc=ACC, ec="none") if d_ < 0 else None,
    )
ax.set_xticks(x)
ax.set_xticklabels(fin["Año"])
ax.set_ylabel("Billones de pesos corrientes")
ax.set_ylim(0, 3.8)
ax.legend(frameon=False, loc="upper left", ncol=2)
save(fig, "g09_finanzas")
# Methods: g10_regalias_tributarios.png
# 1. Ingresos tributarios y regalías de los municipios del Meta sumados, OEC DNP, miles de millones de pesos corrientes.
fig, ax = new()
x = fin["Año"].values
ax.fill_between(x, fin["Ingresos tributarios"] / 1e3, color=BG)
ax.plot(
    x,
    fin["Ingresos tributarios"] / 1e3,
    color=MH,
    lw=2.6,
    marker="o",
    markeredgecolor=HI,
    label="Ingresos tributarios",
)
ax.plot(x, fin["Regalías"] / 1e3, color=TOP, lw=1.6, ls="--", marker="s", label="Regalías")
ax.scatter([2025], [fin["Regalías"].iloc[-1] / 1e3], s=90, color=ACC, edgecolor=TOP, zorder=5)
ax.annotate(
    es(fin["Regalías"].iloc[-1] / 1e3, 0),
    (2025, fin["Regalías"].iloc[-1] / 1e3),
    xytext=(8, -4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
    fontweight="bold",
)
ax.annotate(
    es(fin["Ingresos tributarios"].iloc[-1] / 1e3, 0),
    (2025, fin["Ingresos tributarios"].iloc[-1] / 1e3),
    xytext=(8, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
    fontweight="bold",
)
ax.set_ylabel("Miles de millones de pesos")
ax.legend(frameon=False, loc="upper left")
ax.set_xlim(2018.6, 2025.6)
save(fig, "g10_regalias_tributarios")
# Methods: g11_idc_ranking.png
# 1. Puntaje del Índice Departamental de Competitividad 2026 por departamento (CPC y Universidad del Rosario); línea = promedio de los 33 territorios calculado de esos puntajes.
ii = idc.sort_values("p2026", ascending=False).reset_index(drop=True)
fig, ax = new()
x = np.arange(len(ii))
ax.bar(
    x,
    ii.p2026,
    color=[ACC if d == "Meta" else c for d, c in zip(ii.depto, grad(ii.p2026))],
    zorder=3,
    width=0.75,
)
m_ = ii.p2026.mean()
ax.axhline(m_, color=TOP, ls=":", lw=1)
ax.text(len(ii) - 0.5, m_ + 0.12, f"Promedio {es(m_,2)}", ha="right", fontsize=LBL, color=TOP)
km = ii.index[ii.depto == "Meta"][0]
ax.annotate(
    f"Meta: {es(ii.p2026[km],2)}\npuesto {ii.r2026[km]}",
    (km, ii.p2026[km]),
    xytext=(0, 22),
    textcoords="offset points",
    ha="center",
    fontsize=LBL,
    color=TOP,
    fontweight="bold",
    arrowprops=dict(arrowstyle="-", color=TOP, lw=0.8),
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
save(fig, "g11_idc_ranking")


def sexlines(ind, ylab, name, ylim):
    fig, ax = new()
    q = lab[(lab.indicador == ind) & (lab.anio >= 2019)]
    for k, (c_, m_, ls, lw) in {
        "Hombres": (TOP, "s", "--", 1.6),
        "Total": (MID, "o", "-", 2.2),
        "Mujeres": (MH, "D", "-", 2.6),
    }.items():
        s = q[q.sexo == k]
        ax.plot(s.anio, s.valor, color=c_, marker=m_, ls=ls, lw=lw, markeredgecolor=HI, label=k)
        ax.annotate(
            es(s.valor.iloc[-1]),
            (2025, s.valor.iloc[-1]),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            fontsize=LBL,
            color=TOP,
            fontweight="bold",
        )
    if "Desoc" in ind:
        ax.axvspan(2019.6, 2020.4, color=BG, zorder=0)
        ax.text(2020, ylim[1] * 0.97, "Pandemia", ha="center", va="top", fontsize=7.5, color=HI)
    ax.set_ylabel(ylab)
    ax.set_xlim(2018.6, 2025.7)
    ax.set_ylim(*ylim)
    ax.legend(frameon=False, loc="upper right" if "Desoc" in ind else "center right", ncol=3)
    save(fig, name)


# Methods: g12_desempleo_sexo.png
# 1. Tasa de desocupación del Meta por sexo, GEIH anexo departamental anual 2025, DANE.
sexlines("Tasa de Desocupación (TD)", "Tasa de desempleo (%)", "g12_desempleo_sexo", (0, 26))
# Methods: g13_participacion_sexo.png
# 1. Tasa global de participación del Meta por sexo, GEIH anexo departamental anual 2025, DANE.
sexlines(
    "Tasa Global de Participación (TGP)",
    "Tasa global de participación (%)",
    "g13_participacion_sexo",
    (40, 90),
)
# Methods: g14_ocupados_rama.png
# 1. Población ocupada del Meta por rama de actividad (CIIU 4), 2025, GEIH anexo departamental, DANE; sin la categoría "no informa".
rr = ram[~ram.rama.isin(["Total ocupados", "No informa"])][["rama", "2025"]].copy()
abbr = {
    "Agricultura": "Agropecuario",
    "Explotación": "Minas y canteras",
    "Industrias": "Industria",
    "Suministro": "Electricidad, gas y agua",
    "Construcción": "Construcción",
    "Comercio": "Comercio",
    "Alojamiento": "Alojamiento y comida",
    "Transporte": "Transporte",
    "Información": "Información y com.",
    "Actividades financieras": "Financieras",
    "Actividades inmobiliarias": "Inmobiliarias",
    "Actividades profesionales": "Profesionales y admin.",
    "Administración": "Admón. pública, educ. y salud",
    "Actividades artísticas": "Artísticas y otros servicios",
}
rr["r"] = [next(v for k, v in abbr.items() if r_.startswith(k)) for r_ in rr.rama]
rr = rr.sort_values("2025")
fig, ax = new()
hgrid(ax)
y = np.arange(len(rr))
ax.barh(y, rr["2025"], color=grad(rr["2025"]), zorder=3, height=0.72)
for i, v in enumerate(rr["2025"]):
    ax.text(v + 1, i, es(v), va="center", fontsize=7.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(rr.r, fontsize=8)
ax.set_xlabel("Personas ocupadas en 2025 (miles)")
ax.set_xlim(0, 115)
save(fig, "g14_ocupados_rama")
# Methods: g15_pobreza.png
# 1. Incidencia de pobreza monetaria, Meta y total nacional, DANE pobreza monetaria departamental 2025 (marco CNPV 2018).
fig, ax = new()
lines(
    ax,
    pob.anio.values,
    pob.pobreza_meta.values,
    pob.pobreza_nacional.values,
    ln="Nacional",
    ylab="Pobreza monetaria (% de personas)",
)
ax.set_xticks(pob.anio)
ax.set_ylim(0, 45)
ax.annotate(
    es(pob.pobreza_nacional.iloc[-1]),
    (2025, pob.pobreza_nacional.iloc[-1]),
    xytext=(8, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
save(fig, "g15_pobreza")
# Methods: g16_pobreza_extrema.png
# 1. Incidencia de pobreza monetaria extrema, Meta y total nacional, DANE 2025.
fig, ax = new()
lines(
    ax,
    pob.anio.values,
    pob.extrema_meta.values,
    pob.extrema_nacional.values,
    ln="Nacional",
    ylab="Pobreza extrema (% de personas)",
)
ax.set_xticks(pob.anio)
ax.set_ylim(0, 16)
ax.annotate(
    es(pob.extrema_nacional.iloc[-1]),
    (2025, pob.extrema_nacional.iloc[-1]),
    xytext=(8, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
save(fig, "g16_pobreza_extrema")
# Methods: g17_gini.png
# 1. Coeficiente de Gini del ingreso per cápita de la unidad de gasto, Meta y total nacional, DANE 2025.
fig, ax = new()
lines(
    ax,
    pob.anio.values,
    pob.gini_meta.values,
    pob.gini_nacional.values,
    ln="Nacional",
    fmt=3,
    ylab="Coeficiente de Gini",
)
ax.set_xticks(pob.anio)
ax.set_ylim(0.40, 0.60)
ax.annotate(
    es(pob.gini_nacional.iloc[-1], 3),
    (2025, pob.gini_nacional.iloc[-1]),
    xytext=(8, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
save(fig, "g17_gini")
# Methods: g18_brechas_genero.png
# 1. Indicadores 2025 del Meta para mujeres y hombres: participación, ocupación y desempleo (GEIH) y pobreza monetaria y extrema (DANE).
l25 = lab[lab.anio == 2025]
gg = lambda ind, s: l25[(l25.indicador == ind) & (l25.sexo == s)].valor.iloc[0]
pp = lambda ind, s: ps[
    (ps.indicador == ind) & (ps.territorio == "Meta") & (ps.anio == 2025) & (ps.sexo == s)
].valor.iloc[0]
br = pd.DataFrame(
    {
        "ind": ["Participación laboral", "Ocupación", "Desempleo", "Pobreza monetaria", "Pobreza extrema"],
        "M": [
            gg("Tasa Global de Participación (TGP)", "Mujeres"),
            gg("Tasa de Ocupación (TO)", "Mujeres"),
            gg("Tasa de Desocupación (TD)", "Mujeres"),
            pp("pobreza", "Mujer"),
            pp("extrema", "Mujer"),
        ],
        "H": [
            gg("Tasa Global de Participación (TGP)", "Hombres"),
            gg("Tasa de Ocupación (TO)", "Hombres"),
            gg("Tasa de Desocupación (TD)", "Hombres"),
            pp("pobreza", "Hombre"),
            pp("extrema", "Hombre"),
        ],
    }
)
br.to_csv("tablas/brechas_genero_meta_2025.csv", index=False)
br = br.iloc[::-1].reset_index(drop=True)
fig, ax = new()
hgrid(ax)
y = np.arange(len(br))
for i, r in br.iterrows():
    ax.plot([r.M, r.H], [i, i], color=SEC, lw=5, solid_capstyle="round", zorder=2)
    ax.text((r.M + r.H) / 2, i + 0.25, f"{es(abs(r.H-r.M))} pts", ha="center", fontsize=7.5, color=HI)
ax.scatter(br.M, y, s=110, color=ACC, edgecolor=TOP, label="Mujeres", zorder=4, marker="D")
ax.scatter(br.H, y, s=110, color=HI, edgecolor=TOP, label="Hombres", zorder=4)
ax.set_yticks(y)
ax.set_yticklabels(br.ind)
ax.set_xlabel("Porcentaje (2025)")
ax.set_xlim(0, 90)
ax.legend(frameon=False, loc="lower right")
save(fig, "g18_brechas_genero")
# Methods: g19_cobertura_neta.png
# 1. Cobertura neta por nivel educativo en el Meta, MEN estadísticas por departamento (datos.gov.co), 2015-2024.
fig, ax = new()
for col, (c_, m_, ls, lab_) in {
    "cobertura_neta_primaria": (TOP, "o", "-", "Primaria"),
    "cobertura_neta_secundaria": (HI, "s", "--", "Secundaria"),
    "cobertura_neta_transición": (MH, "D", ":", "Transición"),
    "cobertura_neta_media": (MID, "^", "-", "Media"),
}.items():
    ax.plot(ed.anio, ed[col], color=c_, marker=m_, ls=ls, lw=2, markeredgecolor=HI, label=lab_)
    ax.annotate(
        es(ed[col].iloc[-1]),
        (ed.anio.iloc[-1], ed[col].iloc[-1]),
        xytext=(7, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.fill_between(ed.anio, ed.cobertura_neta_media, color=BG, zorder=0)
ax.set_ylabel("Cobertura neta (%)")
ax.set_ylim(30, 100)
ax.set_xticks(ed.anio)
ax.set_xlim(2014.6, 2024.8)
ax.legend(frameon=False, loc="lower left", ncol=4)
save(fig, "g19_cobertura_neta")
# Methods: g20_desercion.png
# 1. Tasa de deserción intraanual total en preescolar, básica y media del Meta, MEN, 2015-2024.
fig, ax = new()
ax.bar(
    ed.anio.map(str),
    ed["deserción"],
    color=[ACC if v == ed["deserción"].max() else c for v, c in zip(ed["deserción"], grad(ed["deserción"]))],
    zorder=3,
    width=0.7,
)
for i, v in enumerate(ed["deserción"]):
    ax.text(i, v + 0.1, es(v), ha="center", fontsize=LBL, color=TOP)
ax.set_ylabel("Deserción intraanual (%)")
ax.set_ylim(0, 6.5)
save(fig, "g20_desercion")
# Methods: g21_nacimientos_adolescentes.png
# 1. Nacimientos de madres de 10 a 19 años como porcentaje del total, Meta y nacional, por residencia de la madre, DANE estadísticas vitales 2024 y 2025pr.
fig, ax = new()
x = np.arange(2)
ax.bar(x - 0.2, bir.meta_pct_adolescentes, 0.4, color=MH, label="Meta", zorder=3)
ax.bar(x + 0.2, bir.nac_pct_adolescentes, 0.4, color=SEC, label="Nacional", zorder=3)
for i in range(2):
    ax.text(
        i - 0.2,
        bir.meta_pct_adolescentes[i] + 0.3,
        es(bir.meta_pct_adolescentes[i]),
        ha="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
    ax.text(
        i + 0.2,
        bir.nac_pct_adolescentes[i] + 0.3,
        es(bir.nac_pct_adolescentes[i]),
        ha="center",
        fontsize=LBL,
        color=TOP,
    )
    ax.text(
        i - 0.2,
        bir.meta_pct_adolescentes[i] / 2,
        f"{bir.meta_10_14[i]+bir.meta_15_19[i]:,}".replace(",", ".") + "\nnacimientos",
        ha="center",
        va="center",
        fontsize=7.5,
        color="white",
    )
ax.set_xticks(x)
ax.set_xticklabels(["2024", "2025pr"])
ax.set_ylabel("Nacimientos de madres de 10 a 19 años (%)")
ax.set_ylim(0, 18)
ax.legend(frameon=False, loc="upper right", ncol=2)
save(fig, "g21_nacimientos_adolescentes")


def stack(dl, name, ylim):
    q = gv[(gv.delito == dl) & (gv.anio >= 2019)]
    xx = q.anio.map(str).tolist()
    xx[-1] = "2026*"
    fig, ax = new()
    ax.bar(xx, q.mujeres, color=HI, label="Mujeres", zorder=3, width=0.7)
    ax.bar(xx, q.hombres, bottom=q.mujeres, color=SEC, label="Hombres", zorder=3, width=0.7)
    for i, (m_, h_, p_) in enumerate(zip(q.mujeres, q.hombres, q.pct_mujeres)):
        ax.text(
            i, m_ / 2, f"{p_:.0f} %", ha="center", va="center", fontsize=7.5, color="white", fontweight="bold"
        )
        ax.text(
            i,
            m_ + h_ + ylim * 0.015,
            f"{int(m_+h_):,}".replace(",", "."),
            ha="center",
            fontsize=LBL,
            color=TOP,
        )
    ax.patches[len(xx) - 1].set_edgecolor(ACC)
    ax.patches[len(xx) - 1].set_linewidth(2)
    ax.set_ylabel("Casos denunciados")
    ax.set_ylim(0, ylim)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    save(fig, name)


# Methods: g22_violencia_intrafamiliar.png
# 1. Casos de violencia intrafamiliar en el Meta por año y sexo de la víctima, Policía Nacional (datos.gov.co); 2026 enero-octubre (borde en acento); etiqueta interior = % mujeres.
stack("Violencia intrafamiliar", "g22_violencia_intrafamiliar", 4200)
# Methods: g23_delitos_sexuales.png
# 1. Casos de delitos sexuales en el Meta por año y sexo de la víctima, Policía Nacional (datos.gov.co); 2026 enero-octubre; etiqueta interior = % mujeres.
stack("Delitos sexuales", "g23_delitos_sexuales", 1250)
# Methods: g24_victimas_hecho.png
# 1. Personas víctimas por hecho victimizante ocurrido en el Meta, RUV corte 31/10/2026 (UARIV, datos.gov.co); se omite "sin información"; una persona puede estar en más de un hecho.
short_h = {
    "Acto terrorista / Atentados / Combates / Enfrentamientos / Hostigamientos": "Actos terroristas y combates",
    "Perdida de Bienes Muebles o Inmuebles": "Pérdida de bienes",
}
hh = dh[dh.hecho != "Sin informacion"].head(9).iloc[::-1]
nmh = [
    (
        "Delitos sexuales"
        if h_.startswith("Delitos contra la libertad")
        else "Minas antipersonal" if h_.startswith("Minas") else short_h.get(h_, h_)
    )
    for h_ in hh.hecho
]
fig, ax = new()
hgrid(ax)
y = np.arange(len(hh))
ax.barh(y, hh.per_ocu, color=grad(np.log10(hh.per_ocu)), zorder=3, height=0.7)
ax.set_xscale("log")
for i, v in enumerate(hh.per_ocu):
    ax.text(v * 1.12, i, f"{int(v):,}".replace(",", "."), va="center", fontsize=LBL, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(nmh)
ax.set_xlabel("Personas (escala logarítmica)")
ax.set_xlim(500, 1.2e6)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}".replace(",", ".")))
save(fig, "g24_victimas_hecho")
# municipal
import geopandas as gpd

vic = pd.read_csv(
    archivo("victimas_meta_agregado_9qih-4vkc.csv"), encoding="utf-8", encoding_errors="replace"
)
vic["per_ocu"] = pd.to_numeric(vic.per_ocu, errors="coerce")
mv = (
    vic[vic.fecha_corte == "31/10/2026"]
    .groupby("cod_ciudad_muni")
    .agg(registros=("per_ocu", "sum"), nombre=("ciudad_municipio", "first"))
    .reset_index()
)
mv["cod"] = mv.cod_ciudad_muni.map(str).str.zfill(5)
pdet = {"50350", "50330", "50590", "50711", "50370", "50450", "50577", "50325"}
gdf = gpd.read_file(archivo("MGN_ADM_MPIO_GRAFICO.shp"))
gm = gdf[gdf.dpto_ccdgo == "50"].merge(mv, left_on="mpio_cdpmp", right_on="cod", how="left")
print("PDET found", sorted(set(gm.mpio_cdpmp) & pdet), gm[gm.mpio_cdpmp.isin(pdet)].mpio_cnmbr.tolist())
# Methods: g25_mapa_victimas.png
# 1. Registros de víctimas por hechos ocurridos en cada municipio del Meta (suma por hecho), RUV corte 31/10/2026; polígonos MGN DANE.
# 2. Escala de color en cinco tramos de la paleta; borde coral = municipios PDET.
fig, ax = plt.subplots(figsize=FS)
bins = [0, 2000, 5000, 10000, 20000, 60000]
cols = [SEC, MID, MH, HI, TOP]
gm["cls"] = pd.cut(gm.registros, bins, labels=False, include_lowest=True)
for k_, c_ in enumerate(cols):
    gm[gm.cls == k_].plot(ax=ax, color=c_, edgecolor="white", lw=0.5)
gm[gm.mpio_cdpmp.isin(pdet)].boundary.plot(ax=ax, color=ACC, lw=1.6)
for _, r in gm.sort_values("registros", ascending=False).head(4).iterrows():
    pt = r.geometry.representative_point()
    ax.annotate(
        r.mpio_cnmbr.title(),
        (pt.x, pt.y),
        fontsize=7.5,
        ha="center",
        color="white" if r.cls >= 3 else TOP,
        fontweight="bold",
    )
from matplotlib.patches import Patch

hs = [
    Patch(fc=c_, ec="none", label=f"{es(bins[k_],0)} a {es(bins[k_+1],0)}") for k_, c_ in enumerate(cols)
] + [Patch(fc="white", ec=ACC, lw=1.6, label="Municipio PDET")]
ax.legend(
    handles=hs,
    frameon=False,
    loc="center left",
    bbox_to_anchor=(1.0, 0.5),
    title="Registros de víctimas",
    title_fontsize=9,
)
ax.set_axis_off()
ax.set_aspect("equal")
fig.subplots_adjust(left=0.02, right=0.72, top=0.98, bottom=0.02)
save(fig, "g25_mapa_victimas")
# Methods: g26_victimas_municipios.png
# 1. Diez municipios del Meta con más registros de víctimas por ocurrencia, RUV corte 31/10/2026; coral = municipios PDET.
t10 = mv.sort_values("registros", ascending=False).head(10).iloc[::-1]
fig, ax = new()
hgrid(ax)
y = np.arange(len(t10))
ax.barh(y, t10.registros / 1000, color=[ACC if c in pdet else HI for c in t10.cod], zorder=3, height=0.7)
for i, v in enumerate(t10.registros / 1000):
    ax.text(v + 0.6, i, es(v), va="center", fontsize=LBL, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(t10.nombre)
ax.set_xlabel("Registros de víctimas (miles)")
ax.set_xlim(0, 65)
ax.legend(
    handles=[Patch(fc=ACC, label="PDET"), Patch(fc=HI, label="No PDET")], frameon=False, loc="lower right"
)
save(fig, "g26_victimas_municipios")


# ====================================================================================================
# Sección 8. Corregir g01, g03, g05, g12, g13, g17, g19 y mapa
# ====================================================================================================
plt.close("all")
print(gr.columns.tolist()[:3], gr.columns.tolist()[-2:])
# Methods: g01_pib_crecimiento.png
# 1. Crecimiento real del PIB (series encadenadas de volumen, base 2015), Meta y Colombia, DANE cuentas departamentales 2025pr.
q = p[p.anio >= 2016]
fig, ax = new()
x = np.arange(len(q))
ax.axhline(0, color=HI, lw=0.8)
ax.bar(x - 0.2, q.crec_meta, 0.4, color=[MH if v >= 0 else ACC for v in q.crec_meta], label="Meta", zorder=3)
ax.bar(x + 0.2, q.crec_col, 0.4, color=SEC, label="Colombia", zorder=3)
for i, v in enumerate(q.crec_meta):
    ax.text(
        i - 0.2,
        v + (0.4 if v >= 0 else -1.0),
        es(v),
        ha="center",
        va="bottom" if v >= 0 else "top",
        fontsize=7.5,
        color=TOP,
    )
ax.set_ylim(-12, 13)
ax.set_xticks(x)
ax.set_xticklabels(q.periodo, fontsize=8)
ax.set_ylabel("Crecimiento real anual (%)")
from matplotlib.patches import Patch

ax.legend(
    handles=[Patch(fc=MH, label="Meta"), Patch(fc=SEC, label="Colombia"), Patch(fc=ACC, label="Meta, caída")],
    frameon=False,
    loc="upper left",
    ncol=3,
)
save(fig, "g01_pib_crecimiento")
# Methods: g03_participacion_pib.png
# 1. Participación del PIB corriente del Meta en el PIB nacional, DANE cuentas departamentales 2025pr, 2005-2025pr.
fig, ax = new()
pa = pibt
x = np.arange(len(pa))
ax.fill_between(x, pa.part_meta, color=BG)
ax.plot(x, pa.part_meta, color=MH, lw=2.6, marker="o", ms=5, markeredgecolor=HI)
k = pa.part_meta.idxmax()
ax.scatter([k], [pa.part_meta[k]], s=90, color=ACC, edgecolor=TOP, zorder=5)
ax.annotate(
    f"Máximo {es(pa.part_meta[k],2)} % ({pa.periodo[k]})",
    (k, pa.part_meta[k]),
    xytext=(10, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
ax.scatter([x[-1]], [pa.part_meta.iloc[-1]], s=90, color=ACC, edgecolor=TOP, zorder=5)
ax.annotate(
    es(pa.part_meta.iloc[-1], 2) + " %",
    (x[-1], pa.part_meta.iloc[-1]),
    xytext=(0, -18),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
    fontweight="bold",
    ha="center",
)
ax.set_xticks(x[::2])
ax.set_xticklabels(pa.periodo[::2], fontsize=8)
ax.set_ylabel("Participación en el PIB nacional (%)")
ax.set_ylim(0, 6.5)
ax.set_xlim(-0.6, len(pa) - 0.4)
save(fig, "g03_participacion_pib")
# Methods: g05_crecimiento_ramas.png
# 1. Crecimiento real por rama de actividad en el Meta, 2025pr, DANE (series encadenadas de volumen); coral = caída.
g2 = gr.set_index("actividad")[gr.columns[-1]]
g2 = g2.drop(
    [i for i in g2.index if i in ("Valor agregado bruto", "Impuestos", "PIB departamental")]
).sort_values()
fig, ax = new()
hgrid(ax)
y = np.arange(len(g2))
ax.barh(y, g2, color=[ACC if v < 0 else c for v, c in zip(g2, grad(g2.clip(lower=0)))], zorder=3, height=0.72)
ax.axvline(0, color=HI, lw=0.8)
for i, v in enumerate(g2):
    ax.text(
        v + (0.2 if v >= 0 else -0.2),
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
ax.set_xlim(-2, 11.5)
save(fig, "g05_crecimiento_ramas")


def sexlines(ind, ylab, name, ylim, offs):
    fig, ax = new()
    q = lab[(lab.indicador == ind) & (lab.anio >= 2019)]
    for k, (c_, m_, ls, lw) in {
        "Hombres": (TOP, "s", "--", 1.6),
        "Total": (MID, "o", "-", 2.2),
        "Mujeres": (MH, "D", "-", 2.6),
    }.items():
        s = q[q.sexo == k]
        ax.plot(s.anio, s.valor, color=c_, marker=m_, ls=ls, lw=lw, markeredgecolor=HI, label=k)
        ax.annotate(
            es(s.valor.iloc[-1]),
            (2025, s.valor.iloc[-1]),
            xytext=(9, offs[k]),
            textcoords="offset points",
            va="center",
            fontsize=LBL,
            color=TOP,
            fontweight="bold",
        )
    if "Desoc" in ind:
        ax.axvspan(2019.6, 2020.4, color=BG, zorder=0)
        ax.text(2020, ylim[1] * 0.97, "Pandemia", ha="center", va="top", fontsize=7.5, color=HI)
    ax.set_ylabel(ylab)
    ax.set_xlim(2018.6, 2025.8)
    ax.set_ylim(*ylim)
    ax.legend(frameon=False, loc="upper right", ncol=3)
    save(fig, name)


# Methods: g12_desempleo_sexo.png
# 1. Tasa de desocupación del Meta por sexo, GEIH anexo departamental anual 2025, DANE.
sexlines(
    "Tasa de Desocupación (TD)",
    "Tasa de desempleo (%)",
    "g12_desempleo_sexo",
    (0, 26),
    {"Hombres": -6, "Total": 5, "Mujeres": 4},
)
# Methods: g13_participacion_sexo.png
# 1. Tasa global de participación del Meta por sexo, GEIH anexo departamental anual 2025, DANE.
sexlines(
    "Tasa Global de Participación (TGP)",
    "Tasa global de participación (%)",
    "g13_participacion_sexo",
    (40, 95),
    {"Hombres": 0, "Total": 0, "Mujeres": 0},
)
# Methods: g17_gini.png
# 1. Coeficiente de Gini del ingreso per cápita de la unidad de gasto, Meta y total nacional, DANE 2025.
fig, ax = new()
lines(
    ax,
    pob.anio.values,
    pob.gini_meta.values,
    pob.gini_nacional.values,
    ln="Nacional",
    fmt=3,
    ylab="Coeficiente de Gini",
)
ax.set_xticks(pob.anio)
ax.set_ylim(0.38, 0.62)
ax.set_xlim(2020.6, 2025.6)
ax.annotate(
    es(pob.gini_nacional.iloc[-1], 3),
    (2025, pob.gini_nacional.iloc[-1]),
    xytext=(8, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
save(fig, "g17_gini")
# Methods: g19_cobertura_neta.png
# 1. Cobertura neta por nivel educativo en el Meta, MEN estadísticas por departamento (datos.gov.co), 2015-2024.
fig, ax = new()
for col, (c_, m_, ls, lab_) in {
    "cobertura_neta_primaria": (TOP, "o", "-", "Primaria"),
    "cobertura_neta_secundaria": (HI, "s", "--", "Secundaria"),
    "cobertura_neta_transición": (MH, "D", ":", "Transición"),
    "cobertura_neta_media": (MID, "^", "-", "Media"),
}.items():
    ax.plot(ed.anio, ed[col], color=c_, marker=m_, ls=ls, lw=2, markeredgecolor=HI, label=lab_)
    ax.annotate(
        es(ed[col].iloc[-1]),
        (ed.anio.iloc[-1], ed[col].iloc[-1]),
        xytext=(7, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.fill_between(ed.anio, ed.cobertura_neta_media, color=BG, zorder=0)
ax.set_ylabel("Cobertura neta (%)")
ax.set_ylim(25, 102)
ax.set_xticks(ed.anio)
ax.set_xlim(2014.6, 2025)
ax.legend(frameon=False, loc="lower left", ncol=4)
save(fig, "g19_cobertura_neta")
# Methods: g25_mapa_victimas.png
# 1. Registros de víctimas por hechos ocurridos en cada municipio del Meta (suma por hecho), RUV corte 31/10/2026; polígonos MGN DANE.
# 2. Escala de color en cinco tramos de la paleta; borde coral = municipios PDET.
fig, ax = plt.subplots(figsize=FS)
for k_, c_ in enumerate(cols):
    gm[gm.cls == k_].plot(ax=ax, color=c_, edgecolor="white", lw=0.5)
gm[gm.mpio_cdpmp.isin(pdet)].boundary.plot(ax=ax, color=ACC, lw=1.6)
for cod_, (dx, dy) in {"50711": (0, 0), "50325": (0, 0), "50001": (0, 0)}.items():
    r = gm[gm.mpio_cdpmp == cod_].iloc[0]
    pt = r.geometry.representative_point()
    ax.annotate(
        r.mpio_cnmbr.title(),
        (pt.x, pt.y),
        xytext=(dx, dy),
        textcoords="offset points",
        fontsize=7.5,
        ha="center",
        color="white" if r.cls >= 3 else TOP,
        fontweight="bold",
    )
ax.legend(
    handles=hs,
    frameon=False,
    loc="center left",
    bbox_to_anchor=(1.0, 0.5),
    title="Registros de víctimas",
    title_fontsize=9,
)
ax.set_axis_off()
ax.set_aspect("equal")
fig.subplots_adjust(left=0.02, right=0.72, top=0.98, bottom=0.02)
save(fig, "g25_mapa_victimas")


# ====================================================================================================
# Sección 9. Ajustes finos g01, g17, g19 y hoja de contactos para revisión visual
# ====================================================================================================
plt.close("all")
fig = None
# Methods: g01_pib_crecimiento.png
# 1. Crecimiento real del PIB (series encadenadas de volumen, base 2015), Meta y Colombia, DANE cuentas departamentales 2025pr.
q = p[p.anio >= 2016]
fig, ax = new()
x = np.arange(len(q))
ax.axhline(0, color=HI, lw=0.8)
ax.bar(x - 0.2, q.crec_meta, 0.4, color=[MH if v >= 0 else ACC for v in q.crec_meta], zorder=3)
ax.bar(x + 0.2, q.crec_col, 0.4, color=SEC, zorder=3)
for i, v in enumerate(q.crec_meta):
    ax.text(
        i - 0.2,
        v + (0.4 if v >= 0 else -1.0),
        es(v),
        ha="center",
        va="bottom" if v >= 0 else "top",
        fontsize=7.5,
        color=TOP,
    )
ax.set_ylim(-12, 16)
ax.set_xticks(x)
ax.set_xticklabels(q.periodo, fontsize=8)
ax.set_ylabel("Crecimiento real anual (%)")
ax.legend(
    handles=[Patch(fc=MH, label="Meta"), Patch(fc=SEC, label="Colombia"), Patch(fc=ACC, label="Meta, caída")],
    frameon=False,
    loc="upper left",
    ncol=3,
)
save(fig, "g01_pib_crecimiento")
# Methods: g17_gini.png
# 1. Coeficiente de Gini del ingreso per cápita de la unidad de gasto, Meta y total nacional, DANE 2025.
fig, ax = new()
ax.fill_between(pob.anio, pob.gini_meta, 0.38, color=BG, zorder=1)
lines(
    ax,
    pob.anio.values,
    pob.gini_meta.values,
    pob.gini_nacional.values,
    ln="Nacional",
    fill=False,
    fmt=3,
    ylab="Coeficiente de Gini",
)
ax.set_xticks(pob.anio)
ax.set_ylim(0.38, 0.62)
ax.set_xlim(2020.6, 2025.6)
ax.annotate(
    es(pob.gini_nacional.iloc[-1], 3),
    (2025, pob.gini_nacional.iloc[-1]),
    xytext=(8, 4),
    textcoords="offset points",
    fontsize=LBL,
    color=TOP,
)
save(fig, "g17_gini")
# Methods: g19_cobertura_neta.png
# 1. Cobertura neta por nivel educativo en el Meta, MEN estadísticas por departamento (datos.gov.co), 2015-2024.
fig, ax = new()
ax.fill_between(ed.anio, ed.cobertura_neta_media, 25, color=BG, zorder=0)
for col, (c_, m_, ls, lab_) in {
    "cobertura_neta_primaria": (TOP, "o", "-", "Primaria"),
    "cobertura_neta_secundaria": (HI, "s", "--", "Secundaria"),
    "cobertura_neta_transición": (MH, "D", ":", "Transición"),
    "cobertura_neta_media": (MID, "^", "-", "Media"),
}.items():
    ax.plot(ed.anio, ed[col], color=c_, marker=m_, ls=ls, lw=2, markeredgecolor=HI, label=lab_)
    ax.annotate(
        es(ed[col].iloc[-1]),
        (ed.anio.iloc[-1], ed[col].iloc[-1]),
        xytext=(7, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.set_ylabel("Cobertura neta (%)")
ax.set_ylim(25, 102)
ax.set_xticks(ed.anio)
ax.set_xlim(2014.6, 2025)
ax.legend(frameon=False, loc="lower left", ncol=4)
save(fig, "g19_cobertura_neta")
# contact sheet for checking (scratch)
from PIL import Image

fs_ = sorted(glob.glob("figuras2/g*.png")) if "glob" in dir() else None
import glob as G

fs_ = sorted(G.glob("figuras2/g*.png"))
os.makedirs(".cache", exist_ok=True)
for part in range(3):
    ims = [Image.open(f).convert("RGB").resize((650, 360)) for f in fs_[part * 9 : (part + 1) * 9]]
    sheet_ = Image.new("RGB", (650 * 3, 360 * 3), "white")
    for i, im in enumerate(ims):
        sheet_.paste(im, ((i % 3) * 650, (i // 3) * 360))
    sheet_.save(f".cache/contact{part}.png")
print(len(fs_))


# ====================================================================================================
# Sección 10. Leer selección de TerriData y ver último año disponible por indicador
# ====================================================================================================
plt.close("all")
td = pd.read_csv(archivo("td_seleccion.txt"), sep="|", dtype=str)
td["valor"] = pd.to_numeric(
    td["Dato Numérico"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce"
)
td["anio"] = td["Año"].astype(int)
td["terr"] = np.where(td["Código Entidad"] == "50000", "Meta", "Colombia")
s = td.groupby(["Indicador", "terr"]).agg(ult=("anio", "max"), n=("anio", "nunique")).unstack()
print(s.to_string()[:6000])
print(td[["Dato Numérico", "valor", "Unidad de Medida"]].head(5))


# ====================================================================================================
# Sección 11. Resumen de indicadores TerriData clave para el texto
# ====================================================================================================
plt.close("all")
pv = td.pivot_table(index=["Indicador", "terr"], columns="anio", values="valor", aggfunc="first")
keys = [
    "Puntaje del IDIC",
    "Promedio nacional del IDIC",
    "Cobertura en educación superior",
    "Tasa de tránsito inmediato a la educación superior",
    "Puntaje promedio Pruebas Saber 11 - Lectura crítica",
    "Puntaje promedio Pruebas Saber 11 - Matemáticas",
    "Ingresos totales",
    "Ingresos tributarios",
    "Gastos totales",
    "Gastos de capital (Inversión)",
    "Puntaje nuevo Índice de Desempeño Fiscal",
    "Afiliados al SGSSS",
    "Afiliados al régimen contributivo",
    "Afiliados al régimen subsidado",
    "Tasa de mortalidad (x cada 1.000 habitantes)",
    "Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)",
    "Tasa de mortalidad neonatal",
    "Razón de mortalidad materna a 42 días",
    "Cobertura vacunación pentavalente en menores de 1 año",
    "Cobertuna de vacunación triple viral",
    "Tasa de fecundidad específica en mujeres de 10 a 14 años",
    "Cobertura de energia eléctrica total",
    "Cobertura de energía eléctrica rural",
    "Cobertura de acueducto (REC)",
    "Cobertura de acueducto rural (REC)",
    "Cobertura de alcantarillado (REC)",
    "Cobertura de alcantarillado rural (REC)",
    "Cobertura de aseo (REC)",
    "Penetración de acceso fijo a Internet",
    "Porcentaje de hogares con déficit habitacional",
    "Tasa de formalidad laboral",
    "Índice de pobreza multidimensional - IPM",
    "IPM - Cabecera",
    "IPM - Centros poblados y rural disperso",
    "Incidencia de Pobreza Multidimensional segun sexo de la persona en mujeres",
    "Incidencia de Pobreza Multidimensional segun sexo de la persona en hombres",
    "Lineas de Pobreza Monetaria",
    "Lineas de Pobreza Monetaria Extrema",
    "Tasa de homicidio intencional por cada 100.000 habitantes",
    "Tasa de violencia intrafamiliar por cada 100.000 habitantes",
    "Tasa de delitos sexuales por cada 100.000 habitantes",
    "Tasa de extorsión por cada 100.000 habitantes",
    "Tasa de secuestro por cada 100.000 habitantes",
    "Incidencia del dengue",
    "Porcentaje de nacidos vivos con bajo peso al nacer",
]
pd.set_option("display.width", 250)
for k in keys:
    if k in pv.index.get_level_values(0):
        sub = pv.loc[k]
        cols = [c for c in sub.columns if c >= 2019 and sub[c].notna().any()][-6:]
        print("##", k[:70], "|", td[td.Indicador == k]["Unidad de Medida"].iloc[0])
        print(sub[cols].round(2).to_string())
    else:
        print("missing", k)


# ====================================================================================================
# Sección 12. Gráficos adicionales para cubrir todas las áreas (IPC ciudades, Gobernación, IDIC, salud, servicios y educación superior)
# ====================================================================================================
plt.close("all")
pv.reset_index().to_csv("tablas/terridata_meta_colombia_seleccion.csv", index=False)


def ser(ind, terr, y0=2015):
    s = td[(td.Indicador == ind) & (td.terr == terr) & (td.anio >= y0)].sort_values("anio")
    return s.anio.values, s.valor.values


def tdlines(ind, ylab, name, fmt=1, y0=2015, ylim=None, scale=1, ind_col=None):
    fig, ax = new()
    xm, ym = ser(ind, "Meta", y0)
    xc, yc = ser(ind_col or ind, "Colombia", y0)
    ym = ym / scale
    yc = yc / scale
    ax.fill_between(xm, ym, (ylim[0] if ylim else 0), color=BG, zorder=1)
    if len(xc):
        ax.plot(xc, yc, color=TOP, ls="--", lw=1.5, marker="s", ms=5, label="Colombia", zorder=3)
        ax.annotate(
            es(yc[-1], fmt),
            (xc[-1], yc[-1]),
            xytext=(8, 4),
            textcoords="offset points",
            fontsize=LBL,
            color=TOP,
        )
    ax.plot(xm, ym, color=MH, lw=2.6, marker="o", ms=6.5, markeredgecolor=HI, label="Meta", zorder=4)
    ax.scatter([xm[-1]], [ym[-1]], s=90, color=ACC, edgecolor=TOP, zorder=5)
    ax.annotate(
        es(ym[-1], fmt),
        (xm[-1], ym[-1]),
        xytext=(8, -10),
        textcoords="offset points",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
    ax.set_ylabel(ylab)
    ax.set_xticks(xm[:: max(1, len(xm) // 8)])
    ax.set_xlim(xm.min() - 0.5, xm.max() + 0.9)
    if ylim:
        ax.set_ylim(*ylim)
    ax.legend(frameon=False, loc="best")
    save(fig, name)


# Methods: h01_ipc_ciudades.png
# 1. Variación anual del IPC total a noviembre de 2026 en las 23 ciudades y el total nacional, DANE anexo IPC (hoja 6).
d6 = pd.read_excel(archivo("anex-IPC-nov2026.xlsx"), sheet_name="6", header=None)
ih = [i for i in range(15) if str(d6.iloc[i, 0]).strip() == "Ciudades"][0]
cc = d6.iloc[ih + 1 : ih + 30, [0, 13]].dropna()
cc.columns = ["ciudad", "total"]
cc["total"] = pd.to_numeric(cc.total, errors="coerce")
cc = cc.dropna()
cc = cc[~cc.ciudad.map(str).str.contains("Fuente|Total IPC")].sort_values("total", ascending=False)
nat = pd.to_numeric(d6.iloc[ih + 1, 13])
cc.to_csv("tablas/ipc_anual_ciudades_nov2026.csv", index=False)
fig, ax = new()
x = np.arange(len(cc))
ax.bar(
    x,
    cc.total,
    color=[ACC if c == "Villavicencio" else col for c, col in zip(cc.ciudad, grad(cc.total))],
    zorder=3,
    width=0.75,
)
ax.axhline(nat, color=TOP, ls=":", lw=1)
ax.text(len(cc) - 0.5, nat + 0.08, f"Nacional {es(nat,2)}", ha="right", fontsize=LBL, color=TOP)
kv = list(cc.ciudad).index("Villavicencio")
ax.annotate(
    f"Villavicencio\n{es(cc.total.iloc[kv],2)} %",
    (kv, cc.total.iloc[kv]),
    xytext=(0, 16),
    textcoords="offset points",
    ha="center",
    fontsize=LBL,
    color=TOP,
    fontweight="bold",
)
ax.set_xticks(x)
ax.set_xticklabels(cc.ciudad, rotation=90, fontsize=7.5)
ax.set_ylabel("Inflación anual nov. 2026 (%)")
ax.set_ylim(0, cc.total.max() + 1.3)
save(fig, "h01_ipc_ciudades")
# Methods: h02_gobernacion_finanzas.png
# 1. Ingresos y gastos totales de la Gobernación del Meta (entidad departamental), millones de pesos corrientes convertidos a billones, TerriData (DNP), 2015-2024.
fig, ax = new()
xi, yi = ser("Ingresos totales", "Meta")
xg, yg = ser("Gastos totales", "Meta")
x = np.arange(len(xi))
ax.bar(x - 0.2, yi / 1e6, 0.4, color=MH, label="Ingresos totales", zorder=3)
ax.bar(x + 0.2, yg / 1e6, 0.4, color=SEC, label="Gastos totales", zorder=3)
for i, (a, b_) in enumerate(zip(yi, yg)):
    d_ = (a - b_) / 1e3
    ax.text(
        i,
        max(a, b_) / 1e6 + 0.06,
        ("+" if d_ > 0 else "") + es(d_, 0),
        ha="center",
        fontsize=7.5,
        color=TOP,
        fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.2", fc=ACC, ec="none") if d_ < 0 else None,
    )
ax.set_xticks(x)
ax.set_xticklabels(xi)
ax.set_ylabel("Billones de pesos corrientes")
ax.set_ylim(0, max(yi.max(), yg.max()) / 1e6 * 1.25)
ax.legend(frameon=False, loc="upper left", ncol=2)
save(fig, "h02_gobernacion_finanzas")
# Methods: h03_desempeno_fiscal.png
# 1. Puntaje del nuevo Índice de Desempeño Fiscal de la Gobernación del Meta, DNP vía TerriData.
xf, yf = ser("Puntaje nuevo Índice de Desempeño Fiscal", "Meta")
fig, ax = new()
ax.bar(xf.astype(str), yf, color=grad(yf), zorder=3, width=0.6)
for i, v in enumerate(yf):
    ax.text(i, v + 1, es(v), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
ax.set_ylabel("Puntaje IDF (0 a 100)")
ax.set_ylim(0, 100)
save(fig, "h03_desempeno_fiscal")
# Methods: h04_idic.png
# 1. Puntaje del Índice Departamental de Innovación (IDIC) del Meta y promedio nacional, DNP/OCyT vía TerriData.
tdlines(
    "Puntaje del IDIC",
    "Puntaje IDIC (0 a 100)",
    "h04_idic",
    fmt=1,
    y0=2015,
    ylim=(20, 40),
    ind_col="Promedio nacional del IDIC",
)
# Methods: h05_formalidad.png
# 1. Tasa de formalidad laboral, Meta y Colombia, DANE GEIH vía TerriData, 2021-2025.
tdlines(
    "Tasa de formalidad laboral", "Tasa de formalidad laboral (%)", "h05_formalidad", y0=2021, ylim=(20, 50)
)
# Methods: h06_ipm_zona.png
# 1. Incidencia de pobreza multidimensional (IPM) del Meta en cabeceras y en centros poblados y rural disperso, DANE vía TerriData.
fig, ax = new()
xa, ya = ser("IPM - Cabecera", "Meta", 2018)
xb, yb = ser("IPM - Centros poblados y rural disperso", "Meta", 2018)
xt, yt = ser("Índice de pobreza multidimensional - IPM", "Meta", 2018)
ax.fill_between(xb, yb, ya, color=BG, zorder=1, label="Brecha urbano-rural")
ax.plot(xb, yb, color=TOP, lw=2.4, marker="D", markeredgecolor=HI, label="Rural")
ax.plot(xt, yt, color=MH, lw=2, marker="o", markeredgecolor=HI, label="Total")
ax.plot(xa, ya, color=MID, lw=2.4, marker="s", markeredgecolor=HI, label="Cabecera")
for xx, yy in [(xb, yb), (xt, yt), (xa, ya)]:
    ax.annotate(
        es(yy[-1]),
        (xx[-1], yy[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.set_ylabel("Pobreza multidimensional (% de personas)")
ax.set_ylim(0, 35)
ax.set_xlim(xb.min() - 0.5, xb.max() + 0.8)
ax.legend(frameon=False, loc="upper right", ncol=4, fontsize=8.5)
save(fig, "h06_ipm_zona")
# Methods: h07_educacion_superior.png
# 1. Tasa de cobertura bruta en educación superior, Meta y Colombia, MEN-SNIES vía TerriData.
tdlines(
    "Cobertura en educación superior",
    "Cobertura en educación superior (%)",
    "h07_educacion_superior",
    y0=2015,
    ylim=(0, 65),
)
# Methods: h08_transito_superior.png
# 1. Tasa de tránsito inmediato de bachilleres a la educación superior, Meta y Colombia, MEN vía TerriData.
tdlines(
    "Tasa de tránsito inmediato a la educación superior",
    "Tránsito inmediato a superior (%)",
    "h08_transito_superior",
    y0=2015,
    ylim=(20, 50),
)
# Methods: h09_saber11.png
# 1. Puntaje promedio en Saber 11 en lectura crítica y matemáticas, Meta y Colombia, ICFES vía TerriData.
fig, ax = new()
for ind, (c_, m_, lab_) in {
    "Puntaje promedio Pruebas Saber 11 - Lectura crítica": (MH, "o", "Lectura crítica"),
    "Puntaje promedio Pruebas Saber 11 - Matemáticas": (TOP, "D", "Matemáticas"),
}.items():
    xm, ym = ser(ind, "Meta", 2015)
    xc, yc = ser(ind, "Colombia", 2015)
    ax.plot(xm, ym, color=c_, lw=2.4, marker=m_, markeredgecolor=HI, label=f"{lab_}, Meta")
    ax.plot(xc, yc, color=c_, lw=1.2, ls="--", alpha=0.8, label=f"{lab_}, Colombia")
    ax.annotate(
        es(ym[-1]),
        (xm[-1], ym[-1]),
        xytext=(8, 3),
        textcoords="offset points",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.set_ylabel("Puntaje promedio (0 a 100)")
ax.set_ylim(44, 58)
ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=8.5)
ax.set_xlim(2014.5, 2022.8)
save(fig, "h09_saber11")
# Methods: h10_afiliacion_salud.png
# 1. Afiliados al sistema de salud del Meta por régimen (contributivo, subsidiado, especiales), ADRES vía TerriData, miles de personas.
fig, ax = new()
x1, c1 = ser("Afiliados al régimen contributivo", "Meta", 2018)
_, s1 = ser("Afiliados al régimen subsidado", "Meta", 2018)
_, e1 = ser("Afiliados a regímenes especiales", "Meta", 2018)
# El resto de esta celda no se ejecutó en el análisis original (falló al dibujar la afiliación en salud, que se rehízo más adelante); se omite.


# ====================================================================================================
# Sección 13. Continuar gráficos h10 a h19
# ====================================================================================================
plt.close("all")
plt.close("all")
# Methods: h10_afiliacion_salud.png
# 1. Afiliados al sistema de salud del Meta por régimen (contributivo, subsidiado, especiales), ADRES vía TerriData, miles de personas; años con los tres regímenes reportados.
af = (
    td[
        (td.terr == "Meta")
        & td.Indicador.isin(
            [
                "Afiliados al régimen contributivo",
                "Afiliados al régimen subsidado",
                "Afiliados a regímenes especiales",
            ]
        )
        & (td.anio >= 2018)
    ]
    .pivot_table(index="anio", columns="Indicador", values="valor")
    .dropna()
)
c1, s1, e1 = (
    af["Afiliados al régimen contributivo"].values,
    af["Afiliados al régimen subsidado"].values,
    af["Afiliados a regímenes especiales"].values,
)
xs_ = af.index.map(str)
fig, ax = new()
ax.bar(xs_, s1 / 1e3, color=HI, label="Subsidiado", zorder=3, width=0.7)
ax.bar(xs_, c1 / 1e3, bottom=s1 / 1e3, color=MID, label="Contributivo", zorder=3, width=0.7)
ax.bar(xs_, e1 / 1e3, bottom=(s1 + c1) / 1e3, color=SEC, label="Especiales", zorder=3, width=0.7)
for i, (a, b_, c_) in enumerate(zip(s1, c1, e1)):
    ax.text(
        i,
        (a + b_ + c_) / 1e3 + 15,
        es((a + b_ + c_) / 1e3, 0),
        ha="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
    ax.text(i, a / 2e3, f"{a/(a+b_+c_)*100:.0f} %", ha="center", va="center", fontsize=7.5, color="white")
ax.set_ylabel("Afiliados (miles de personas)")
ax.set_ylim(0, 1350)
ax.legend(frameon=False, ncol=3, loc="upper left")
save(fig, "h10_afiliacion_salud")
af.to_csv("tablas/afiliacion_salud_meta.csv")
tdlines(
    "Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)",
    "Mortalidad infantil (por 1.000 nacidos vivos)",
    "h11_mortalidad_infantil",
    y0=2015,
    ylim=(0, 20),
)
tdlines(
    "Razón de mortalidad materna a 42 días",
    "Mortalidad materna (por 100.000 nacidos vivos)",
    "h12_mortalidad_materna",
    fmt=1,
    y0=2015,
    ylim=(0, 110),
)
tdlines(
    "Tasa de mortalidad (x cada 1.000 habitantes)",
    "Tasa de mortalidad (por 1.000 habitantes)",
    "h13_tasa_mortalidad",
    fmt=2,
    y0=2015,
    ylim=(0, 8),
)
# Methods: h14_servicios_publicos.png
# 1. Coberturas de servicios públicos en el Meta y Colombia, último año disponible (energía 2024; acueducto, alcantarillado y aseo 2023 REC-Superservicios; internet fijo 2025 MinTIC), TerriData.
rows_ = []
# El resto de esta celda no se ejecutó en el análisis original (la lista de indicadores se definió en la celda siguiente); se omite.


# ====================================================================================================
# Sección 14. Terminar gráficos h11 y h14 a h19
# ====================================================================================================
plt.close("all")
items = [
    ("Energía eléctrica", "Cobertura de energia eléctrica total"),
    ("Energía rural", "Cobertura de energía eléctrica rural"),
    ("Acueducto", "Cobertura de acueducto (REC)"),
    ("Acueducto rural", "Cobertura de acueducto rural (REC)"),
    ("Alcantarillado", "Cobertura de alcantarillado (REC)"),
    ("Alcantarillado rural", "Cobertura de alcantarillado rural (REC)"),
    ("Aseo", "Cobertura de aseo (REC)"),
    ("Internet fijo", "Penetración de acceso fijo a Internet"),
]
labs = ["Violencia intrafamiliar", "Delitos sexuales", "Extorsión", "Homicidio intencional"]
inds = [
    "Tasa de violencia intrafamiliar por cada 100.000 habitantes",
    "Tasa de delitos sexuales por cada 100.000 habitantes",
    "Tasa de extorsión por cada 100.000 habitantes",
    "Tasa de homicidio intencional por cada 100.000 habitantes",
]
from matplotlib.lines import Line2D

# Methods: h11_mortalidad_infantil.png
# 1. Tasa de mortalidad infantil (menores de 1 año, por 1.000 nacidos vivos), Meta y Colombia, DANE vía TerriData.
tdlines(
    "Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)",
    "Mortalidad infantil (por 1.000 nacidos vivos)",
    "h11_mortalidad_infantil",
    y0=2015,
    ylim=(0, 22),
)
# Methods: h14_servicios_publicos.png
# 1. Coberturas de servicios públicos en el Meta y Colombia, último año disponible (energía 2024; acueducto, alcantarillado y aseo 2023 REC-Superservicios; internet fijo 2025 MinTIC), TerriData.
rows_ = []
for lab_, ind in items:
    xm, ym = ser(ind, "Meta", 2015)
    xc, yc = ser(ind, "Colombia", 2015)
    yr = int(xm.max())
    vc = yc[list(xc).index(yr)] if yr in list(xc) else np.nan
    rows_.append(dict(servicio=lab_, anio=yr, Meta=ym[-1], Colombia=vc))
sp = pd.DataFrame(rows_)
sp.to_csv("tablas/servicios_publicos_meta.csv", index=False)
sp = sp.iloc[::-1].reset_index(drop=True)
fig, ax = new()
hgrid(ax)
y = np.arange(len(sp))
for i, r in sp.iterrows():
    ax.plot([r.Colombia, r.Meta], [i, i], color=SEC, lw=4, solid_capstyle="round", zorder=2)
ax.scatter(sp.Colombia, y, s=60, color="white", edgecolor=TOP, lw=1.4, zorder=3)
ax.scatter(
    sp.Meta,
    y,
    s=85,
    color=[MH if m >= c else ACC for m, c in zip(sp.Meta, sp.Colombia)],
    edgecolor=TOP,
    zorder=4,
)
for i, r in sp.iterrows():
    ax.text(
        max(r.Meta, r.Colombia) + 2, i, es(r.Meta), va="center", fontsize=7.5, color=TOP, fontweight="bold"
    )
ax.set_yticks(y)
ax.set_yticklabels([f"{s} ({a})" for s, a in zip(sp.servicio, sp.anio)], fontsize=8)
ax.set_xlabel("Cobertura (%)")
ax.set_xlim(0, 108)
ax.legend(
    handles=[
        Line2D([0], [0], marker="o", ls="", mfc="white", mec=TOP, label="Colombia"),
        Line2D([0], [0], marker="o", ls="", mfc=MH, mec=TOP, label="Meta, igual o mejor"),
        Line2D([0], [0], marker="o", ls="", mfc=ACC, mec=TOP, label="Meta, por debajo"),
    ],
    frameon=False,
    loc="lower right",
    fontsize=8,
)
save(fig, "h14_servicios_publicos")
# Methods: h15_deficit_habitacional.png
# 1. Porcentaje de hogares con déficit habitacional, Meta y Colombia, DANE GEIH vía TerriData.
tdlines(
    "Porcentaje de hogares con déficit habitacional",
    "Hogares con déficit habitacional (%)",
    "h15_deficit_habitacional",
    y0=2018,
    ylim=(0, 40),
)
# Methods: h16_homicidios.png
# 1. Tasa de homicidio intencional por 100.000 habitantes, Meta y Colombia, Policía Nacional y DANE vía TerriData.
tdlines(
    "Tasa de homicidio intencional por cada 100.000 habitantes",
    "Homicidios (por 100.000 habitantes)",
    "h16_homicidios",
    y0=2018,
    ylim=(0, 40),
)
# Methods: h17_extorsion.png
# 1. Tasa de extorsión por 100.000 habitantes, Meta y Colombia, Policía Nacional vía TerriData.
tdlines(
    "Tasa de extorsión por cada 100.000 habitantes",
    "Extorsión (por 100.000 habitantes)",
    "h17_extorsion",
    y0=2018,
    ylim=(0, 85),
)
# Methods: h18_delitos_tasa.png
# 1. Tasas de violencia intrafamiliar, delitos sexuales, extorsión y homicidio intencional por 100.000 habitantes en 2025, Meta y Colombia, Policía Nacional vía TerriData.
fig, ax = new()
vm = [ser(i, "Meta")[1][-1] for i in inds]
vc = [ser(i, "Colombia")[1][-1] for i in inds]
x = np.arange(4)
ax.bar(x - 0.2, vm, 0.4, color=[ACC if a > b_ else MH for a, b_ in zip(vm, vc)], zorder=3)
ax.bar(x + 0.2, vc, 0.4, color=SEC, zorder=3)
for i, (a, b_) in enumerate(zip(vm, vc)):
    ax.text(i - 0.2, a + 4, es(a), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
    ax.text(i + 0.2, b_ + 4, es(b_), ha="center", fontsize=LBL, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(labs)
ax.set_ylabel("Tasa por 100.000 habitantes (2025)")
ax.set_ylim(0, 330)
ax.legend(
    handles=[
        Patch(fc=ACC, label="Meta, por encima del país"),
        Patch(fc=MH, label="Meta, por debajo"),
        Patch(fc=SEC, label="Colombia"),
    ],
    frameon=False,
    loc="upper right",
)
save(fig, "h18_delitos_tasa")
# Methods: h19_lineas_pobreza.png
# 1. Líneas de pobreza monetaria y pobreza extrema del Meta, pesos corrientes por persona al mes, DANE vía TerriData.
fig, ax = new()
xl_, yl_ = ser("Lineas de Pobreza Monetaria", "Meta", 2018)
_, ye_ = ser("Lineas de Pobreza Monetaria Extrema", "Meta", 2018)
x = np.arange(len(xl_))
ax.bar(x - 0.2, yl_ / 1e3, 0.4, color=HI, label="Línea de pobreza", zorder=3)
ax.bar(x + 0.2, ye_ / 1e3, 0.4, color=MID, label="Línea de pobreza extrema", zorder=3)
for i, (a, b_) in enumerate(zip(yl_, ye_)):
    ax.text(i - 0.2, a / 1e3 + 8, es(a / 1e3, 0), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
    ax.text(i + 0.2, b_ / 1e3 + 8, es(b_ / 1e3, 0), ha="center", fontsize=LBL, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(xl_)
ax.set_ylabel("Miles de pesos por persona al mes")
ax.set_ylim(0, 520)
ax.legend(frameon=False, loc="upper left", ncol=2)
save(fig, "h19_lineas_pobreza")
xg, yg = ser("Gastos de capital (Inversión)", "Meta")
xi, yi = ser("Ingresos totales", "Meta")
xt, yt = ser("Ingresos tributarios", "Meta")
xf, yf = ser("Puntaje nuevo Índice de Desempeño Fiscal", "Meta")
xgt, ygt = ser("Gastos totales", "Meta")
print(
    "ing",
    [(int(a), round(b / 1e3)) for a, b in zip(xi[-4:], yi[-4:])],
    "gas",
    [(int(a), round(b / 1e3)) for a, b in zip(xgt[-4:], ygt[-4:])],
    "trib",
    [(int(a), round(b / 1e3)) for a, b in zip(xt[-3:], yt[-3:])],
    "inv",
    [(int(a), round(b / 1e3)) for a, b in zip(xg[-3:], yg[-3:])],
    "idf",
    list(zip(xf, yf)),
)
print(sp.round(1).to_string())
print(af.tail(2).to_string())
print(cc.head(3).to_string(), "pos villavo", list(cc.ciudad).index("Villavicencio") + 1, len(cc))


# ====================================================================================================
# Sección 15. Etiquetas finales sin choques en gráficos de líneas TerriData y leyenda de servicios
# ====================================================================================================
plt.close("all")


def tdlines(ind, ylab, name, fmt=1, y0=2015, ylim=None, ind_col=None):
    fig, ax = new()
    xm, ym = ser(ind, "Meta", y0)
    xc, yc = ser(ind_col or ind, "Colombia", y0)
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


# Methods: h04_idic.png
# 1. Puntaje del Índice Departamental de Innovación (IDIC) del Meta y promedio nacional, DNP/OCyT vía TerriData.
tdlines(
    "Puntaje del IDIC",
    "Puntaje IDIC (0 a 100)",
    "h04_idic",
    y0=2015,
    ylim=(20, 42),
    ind_col="Promedio nacional del IDIC",
)
# Methods: h05_formalidad.png
# 1. Tasa de formalidad laboral, Meta y Colombia, DANE GEIH vía TerriData, 2021-2025.
tdlines(
    "Tasa de formalidad laboral", "Tasa de formalidad laboral (%)", "h05_formalidad", y0=2021, ylim=(20, 50)
)
# Methods: h07_educacion_superior.png
# 1. Tasa de cobertura bruta en educación superior, Meta y Colombia, MEN-SNIES vía TerriData.
tdlines(
    "Cobertura en educación superior",
    "Cobertura en educación superior (%)",
    "h07_educacion_superior",
    y0=2015,
    ylim=(0, 65),
)
# Methods: h08_transito_superior.png
# 1. Tasa de tránsito inmediato de bachilleres a la educación superior, Meta y Colombia, MEN vía TerriData.
tdlines(
    "Tasa de tránsito inmediato a la educación superior",
    "Tránsito inmediato a superior (%)",
    "h08_transito_superior",
    y0=2015,
    ylim=(20, 52),
)
# Methods: h11_mortalidad_infantil.png
# 1. Tasa de mortalidad infantil (menores de 1 año, por 1.000 nacidos vivos), Meta y Colombia, DANE vía TerriData.
tdlines(
    "Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)",
    "Mortalidad infantil (por 1.000 nacidos vivos)",
    "h11_mortalidad_infantil",
    y0=2015,
    ylim=(0, 22),
)
# Methods: h12_mortalidad_materna.png
# 1. Razón de mortalidad materna a 42 días por 100.000 nacidos vivos, Meta y Colombia, DANE vía TerriData.
tdlines(
    "Razón de mortalidad materna a 42 días",
    "Mortalidad materna (por 100.000 nacidos vivos)",
    "h12_mortalidad_materna",
    y0=2015,
    ylim=(0, 110),
)
# Methods: h13_tasa_mortalidad.png
# 1. Tasa bruta de mortalidad por 1.000 habitantes, Meta y Colombia, DANE vía TerriData.
tdlines(
    "Tasa de mortalidad (x cada 1.000 habitantes)",
    "Tasa de mortalidad (por 1.000 habitantes)",
    "h13_tasa_mortalidad",
    fmt=2,
    y0=2015,
    ylim=(0, 8),
)
# Methods: h15_deficit_habitacional.png
# 1. Porcentaje de hogares con déficit habitacional, Meta y Colombia, DANE GEIH vía TerriData.
tdlines(
    "Porcentaje de hogares con déficit habitacional",
    "Hogares con déficit habitacional (%)",
    "h15_deficit_habitacional",
    y0=2018,
    ylim=(0, 40),
)
# Methods: h16_homicidios.png
# 1. Tasa de homicidio intencional por 100.000 habitantes, Meta y Colombia, Policía Nacional y DANE vía TerriData.
tdlines(
    "Tasa de homicidio intencional por cada 100.000 habitantes",
    "Homicidios (por 100.000 habitantes)",
    "h16_homicidios",
    y0=2018,
    ylim=(0, 40),
)
# Methods: h17_extorsion.png
# 1. Tasa de extorsión por 100.000 habitantes, Meta y Colombia, Policía Nacional vía TerriData.
tdlines(
    "Tasa de extorsión por cada 100.000 habitantes",
    "Extorsión (por 100.000 habitantes)",
    "h17_extorsion",
    y0=2018,
    ylim=(0, 85),
)
# Methods: h14_servicios_publicos.png
# 1. Coberturas de servicios públicos en el Meta y Colombia, último año disponible (energía 2024; acueducto, alcantarillado y aseo 2023 REC-Superservicios; internet fijo 2025 MinTIC), TerriData.
fig, ax = new()
hgrid(ax)
y = np.arange(len(sp))
for i, r in sp.iterrows():
    ax.plot([r.Colombia, r.Meta], [i, i], color=SEC, lw=4, solid_capstyle="round", zorder=2)
ax.scatter(sp.Colombia, y, s=60, color="white", edgecolor=TOP, lw=1.4, zorder=3)
ax.scatter(
    sp.Meta,
    y,
    s=85,
    color=[MH if m >= c else ACC for m, c in zip(sp.Meta, sp.Colombia)],
    edgecolor=TOP,
    zorder=4,
)
for i, r in sp.iterrows():
    ax.text(
        max(r.Meta, r.Colombia) + 2.5, i, es(r.Meta), va="center", fontsize=7.5, color=TOP, fontweight="bold"
    )
ax.set_yticks(y)
ax.set_yticklabels([f"{s} ({a})" for s, a in zip(sp.servicio, sp.anio)], fontsize=8)
ax.set_xlabel("Cobertura (%)")
ax.set_xlim(0, 108)
ax.set_ylim(-0.6, len(sp) + 0.6)
ax.legend(
    handles=[
        Line2D([0], [0], marker="o", ls="", mfc="white", mec=TOP, label="Colombia"),
        Line2D([0], [0], marker="o", ls="", mfc=MH, mec=TOP, label="Meta, igual o mejor"),
        Line2D([0], [0], marker="o", ls="", mfc=ACC, mec=TOP, label="Meta, por debajo"),
    ],
    frameon=False,
    loc="upper center",
    ncol=3,
    fontsize=8,
    bbox_to_anchor=(0.5, 1.06),
)
save(fig, "h14_servicios_publicos")
import glob as G
from PIL import Image

fs_ = sorted(G.glob("figuras2/h*.png"))
for part in range(3):
    sub = fs_[part * 9 : (part + 1) * 9]
    if not sub:
        continue
    sheet_ = Image.new("RGB", (650 * 3, 360 * 3), "white")
    for i, f in enumerate(sub):
        sheet_.paste(Image.open(f).convert("RGB").resize((650, 360)), ((i % 3) * 650, (i // 3) * 360))
    sheet_.save(f".cache/hcontact{part}.png")
print(len(fs_))


# ====================================================================================================
# Sección 16. Corregir escala de mortalidad infantil y etiquetas de tasas de delitos
# ====================================================================================================
plt.close("all")
print(ser("Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)", "Meta", 2015))
# Methods: h11_mortalidad_infantil.png
# 1. Tasa de mortalidad infantil (menores de 1 año, por 1.000 nacidos vivos), Meta y Colombia, DANE vía TerriData.
xm, ym = ser("Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)", "Meta", 2015)
tdlines(
    "Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)",
    "Mortalidad infantil (por 1.000 nacidos vivos)",
    "h11_mortalidad_infantil",
    y0=2015,
    ylim=(0, np.ceil(ym.max() / 5) * 5 + 3),
)
# Methods: h18_delitos_tasa.png
# 1. Tasas de violencia intrafamiliar, delitos sexuales, extorsión y homicidio intencional por 100.000 habitantes en 2025, Meta y Colombia, Policía Nacional vía TerriData.
fig, ax = new()
vm = [ser(i, "Meta")[1][-1] for i in inds]
vc = [ser(i, "Colombia")[1][-1] for i in inds]
x = np.arange(4)
ax.bar(x - 0.2, vm, 0.4, color=[ACC if a > b_ else MH for a, b_ in zip(vm, vc)], zorder=3)
ax.bar(x + 0.2, vc, 0.4, color=SEC, zorder=3)
for i, (a, b_) in enumerate(zip(vm, vc)):
    ax.text(i - 0.2, a + 4, es(a), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
    ax.text(i + 0.2, b_ + 4, es(b_), ha="center", fontsize=LBL, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(["Violencia\nintrafamiliar", "Delitos\nsexuales", "Extorsión", "Homicidio\nintencional"])
ax.set_ylabel("Tasa por 100.000 habitantes (2025)")
ax.set_ylim(0, 330)
ax.legend(
    handles=[
        Patch(fc=ACC, label="Meta, por encima del país"),
        Patch(fc=MH, label="Meta, por debajo"),
        Patch(fc=SEC, label="Colombia"),
    ],
    frameon=False,
    loc="upper right",
)
save(fig, "h18_delitos_tasa")


# ====================================================================================================
# Sección 17. Verificar cifras citadas: déficit 2018, homicidios, extorsión
# ====================================================================================================
plt.close("all")
for ind in [
    "Porcentaje de hogares con déficit habitacional",
    "Tasa de homicidio intencional por cada 100.000 habitantes",
    "Tasa de extorsión por cada 100.000 habitantes",
    "Tasa de secuestro por cada 100.000 habitantes",
    "Cobertura en educación superior",
]:
    print(ind[:40], [(int(a), round(b, 2)) for a, b in zip(*ser(ind, "Meta", 2015))])


# ====================================================================================================
# Sección 18. Cargar TerriData completo y catalogar indicadores del Meta
# ====================================================================================================
plt.close("all")
import pandas as pd, numpy as np, os

print(os.getcwd())
from rutas import archivo, archivos

td = pd.read_csv(archivo("terridata_meta_colombia.txt"), sep="|", dtype=str)
td["valor"] = pd.to_numeric(td["Dato Numérico"].str.replace(",", "."), errors="coerce")
td["anio"] = pd.to_numeric(td["Año"], errors="coerce")
td["terr"] = td["Entidad"]
os.makedirs(".cache", exist_ok=True)
td.to_pickle(".cache/td.pkl")
cat = (
    td[td["Código Entidad"] == "50000"]
    .groupby(["Dimensión", "Subcategoría", "Indicador"])
    .agg(n=("anio", "size"), y0=("anio", "min"), y1=("anio", "max"), u=("Unidad de Medida", "first"))
    .reset_index()
)
cat.to_csv(".cache/td_catalogo.csv", index=False)
print(len(cat))
print(cat.groupby("Dimensión").size())


# ====================================================================================================
# Sección 19. PIB del Meta por rama: tablas y figuras por sector
# ====================================================================================================
plt.close("all")
exec(open("estilo.py").read())
from rutas import archivo, archivos

raw = pd.read_excel(archivo("anex-PIBDep-Activecono-2025pr.xlsx"), sheet_name="Cuadro 1", header=None)
# localizar fila de encabezado y filas del Meta
hdr = [
    i
    for i in range(30)
    if any(str(v).strip() in ("2019", "2019p") or str(v).startswith("2025") for v in raw.iloc[i])
]
print(hdr[:3])
print(raw.iloc[hdr[0]].tolist()[:30])
meta = raw[raw.apply(lambda r: r.map(str).str.contains("Meta").any(), axis=1)]
print(meta.iloc[:3, :6])


# ====================================================================================================
# Sección 20. Identificar bloques de actividad en el anexo de PIB
# ====================================================================================================
plt.close("all")
for c0 in (0, 24):
    print("--- bloque columna", c0)
    for i in range(len(raw)):
        v = raw.iloc[i, c0]
        if isinstance(v, str) and len(v) > 25 and "Código" not in v:
            print(i, v[:110].replace("\n", " "))
print(raw.shape)


# ====================================================================================================
# Sección 21. Tablas y figuras del PIB por rama (valores, participación, peso nacional)
# ====================================================================================================
plt.close("all")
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
    "Valor agregado",
    "Impuestos",
    "PIB departamental",
]
starts = [3, 50, 97, 144, 191, 238, 285, 332, 379, 426, 473, 520, 567, 614, 661]
yrs = [str(int(v)) if isinstance(v, float) else v for v in raw.iloc[8, 2:23]]
val = {}
part = {}
nat = {}
for n, s in zip(names, starts):
    blk = raw.iloc[s : s + 41]
    m = blk[blk.iloc[:, 1].map(str).str.strip() == "Meta"]
    c = blk[blk.iloc[:, 1].map(str).str.upper().str.contains("COLOMBIA|TOTAL NACIONAL")]
    val[n] = pd.to_numeric(m.iloc[0, 2:23].values, errors="coerce")
    nat[n] = pd.to_numeric(c.iloc[0, 2:23].values, errors="coerce")
    part[n] = pd.to_numeric(m.iloc[0, 26:47].values, errors="coerce")
V = pd.DataFrame(val, index=yrs).T
N = pd.DataFrame(nat, index=yrs).T
P = pd.DataFrame(part, index=yrs).T
print(V[["2019", "2025pr"]].round(1))
print("check PIB 2025", V.loc["PIB departamental", "2025pr"])
sh = V.div(V.loc["PIB departamental"]) * 100
cols = ["2019", "2020", "2021", "2022", "2023", "2024p", "2025pr"]
V.loc[names, cols].round(1).to_csv("tablas3/t_pib_va_ramas_corrientes.csv")
sh.loc[names[:-1], cols].round(1).to_csv("tablas3/t_pib_participacion_ramas.csv")
P.loc[names, cols].round(2).to_csv("tablas3/t_pib_peso_meta_en_nacional_ramas.csv")
print(sh.loc[names[:12], ["2019", "2022", "2025pr"]].round(1))
print(P.loc[names, ["2022", "2025pr"]].round(2))
V.to_pickle(".cache/pib_V.pkl")
P.to_pickle(".cache/pib_P.pkl")


# ====================================================================================================
# Sección 22. Figuras del PIB por sector (agro, minas, industria, servicios) y peso nacional
# ====================================================================================================
plt.close("all")
gr = pd.read_csv("tablas/pib_meta_crecimiento_actividad.csv").set_index("actividad")
gcols = [c for c in gr.columns if c != "2025pr"][:]  # columnas de crecimiento; la última es 2025pr.1
gcols = list(gr.columns[1:])
yl = [c for c in V.columns if (c[:4].isdigit() and int(c[:4]) >= 2015)]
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


def sector_fig(row, name, growrow=None):
    fig, ax = new()
    s = V.loc[row, yl].values / 1000
    x = np.arange(len(yl))
    ax.bar(x, s, color=grad(s), zorder=3, width=0.7)
    ax.bar([x[-1]], [s[-1]], color=ACC, zorder=4, width=0.7)
    for i, v in enumerate(s):
        ax.text(i, v + s.max() * 0.015, es(v), ha="center", fontsize=7.5, color=TOP)
    ax.set_xticks(x)
    ax.set_xticklabels(yl, fontsize=8)
    ax.set_ylabel("Billones de pesos corrientes")
    ax.set_ylim(0, s.max() * 1.18)
    # Methods: sectores del PIB
    # 1. Valor agregado a precios corrientes de la rama en el Meta, DANE cuentas departamentales base 2015 (2024 provisional, 2025 preliminar).
    # 2. Barra coral = último año.
    save(fig, name)


sector_fig("Agropecuario", "s01_pib_agro")
sector_fig("Minas y canteras", "s02_pib_minas")
sector_fig("Industria manufacturera", "s03_pib_industria")
sector_fig("Servicios", "s04_pib_servicios")
p = P.loc[names[:12], "2025pr"].sort_values()
bars_h(
    list(p.index),
    list(p.values),
    "Participación del Meta en el valor agregado nacional de la rama, 2025pr (%)",
    "s05_peso_meta_ramas",
    fmt=2,
    hi=["Minas y canteras"],
)
V.loc[
    ["Agropecuario", "Minas y canteras", "Industria manufacturera", "Servicios", "PIB departamental"], yl
].round(1).to_csv("tablas3/t_pib_sectores_2015_2025.csv")
print(
    V.loc[
        ["Agropecuario", "Minas y canteras", "Industria manufacturera", "Servicios"],
        ["2019", "2022", "2023", "2024p", "2025pr"],
    ].round(0)
)
print(gr.loc[["Agropecuario", "Minas y canteras", "Industria"], gr.columns[-6:]].round(2))


# ====================================================================================================
# Sección 23. Inspeccionar anexos de IPC por ciudad
# ====================================================================================================
plt.close("all")
exec(open("estilo.py").read())
p = P.loc[names[:12], "2025pr"].sort_values()
bars_h(
    list(p.index),
    list(p.values),
    "Peso del Meta en la rama nacional, 2025pr (%)",
    "s05_peso_meta_ramas",
    fmt=2,
    hi=["Minas y canteras"],
)
for f in ["anex-IPC-nov2026.xlsx", "anex-IPC-CiudadesAnuales-nov2026.xlsx"]:
    x = pd.ExcelFile(archivo(f))
    print(f, x.sheet_names)
    for s in x.sheet_names[:12]:
        d = pd.read_excel(x, s, header=None, nrows=8)
        print(
            "  ",
            s,
            "|",
            " / ".join([str(v) for v in d.fillna("").values.ravel() if str(v).strip()][:3])[:160],
        )


# ====================================================================================================
# Sección 24. IPC: año corrido por ciudad y división, serie nacional
# ====================================================================================================
plt.close("all")


def city_sheet(s):
    d = pd.read_excel(archivo("anex-IPC-nov2026.xlsx"), sheet_name=s, header=None)
    ih = [i for i in range(20) if str(d.iloc[i, 0]).strip() == "Ciudades"][0]
    h = [str(v).strip().replace("\n", " ") for v in d.iloc[ih]]
    b = d.iloc[ih + 1 : ih + 30].copy()
    b.columns = h
    b = b[b["Ciudades"].notna()]
    b = b[~b["Ciudades"].map(str).str.contains("Fuente|Nota")]
    return b.set_index("Ciudades").apply(pd.to_numeric, errors="coerce").dropna(how="all")


ac = city_sheet("5")
an = city_sheet("6")
print(ac.columns.tolist())
print(ac.index.tolist())
nat_key = [k for k in ac.index if "Nacional" in str(k) or "Total" in str(k)][0]
tdiv = pd.DataFrame(
    {
        "Villavicencio, año corrido": ac.loc["Villavicencio"],
        "Nacional, año corrido": ac.loc[nat_key],
        "Villavicencio, anual": an.loc["Villavicencio"],
        "Nacional, anual": an.loc[nat_key],
    }
).round(2)
tdiv.to_csv("tablas3/t_ipc_divisiones_villavicencio_nov2026.csv")
print(tdiv)
tot = [c for c in ac.columns if "Total" in c or "IPC" in c][0]
c = ac[tot].drop(nat_key).sort_values(ascending=False)
natv = ac.loc[nat_key, tot]
fig, ax = new()
x = np.arange(len(c))
ax.bar(
    x,
    c,
    color=[ACC if k == "Villavicencio" else col for k, col in zip(c.index, grad(c))],
    zorder=3,
    width=0.75,
)
ax.axhline(natv, color=TOP, ls=":", lw=1)
ax.text(len(c) - 0.5, natv + 0.08, f"Nacional {es(natv,2)}", ha="right", fontsize=LBL, color=TOP)
k = list(c.index).index("Villavicencio")
ax.annotate(
    f"Villavicencio\n{es(c.iloc[k],2)} %",
    (k, c.iloc[k]),
    xytext=(0, 14),
    textcoords="offset points",
    ha="center",
    fontsize=LBL,
    color=TOP,
    fontweight="bold",
)
ax.set_xticks(x)
ax.set_xticklabels(c.index, rotation=90, fontsize=7.5)
ax.set_ylabel("Variación año corrido nov. 2026 (%)")
ax.set_ylim(0, c.max() + 1.3)
# Methods: s06_ipc_anio_corrido_ciudades.png
# 1. Variación año corrido (diciembre 2025 a noviembre 2026) del IPC total en 23 ciudades, DANE anexo IPC hoja 5.
save(fig, "s06_ipc_anio_corrido_ciudades")
c.round(2).to_csv("tablas3/t_ipc_anio_corrido_ciudades.csv")
print("Villavicencio puesto", k + 1, "de", len(c), c.iloc[k], natv)
s1 = pd.read_excel(archivo("anex-IPC-nov2026.xlsx"), sheet_name="1", header=None)
print(s1.iloc[:14, :8])


# ====================================================================================================
# Sección 25. Inspeccionar hoja anual de departamentos de la GEIH
# ====================================================================================================
plt.close("all")
g = pd.read_excel(archivo("anex-GEIHDepartamentos-2025.xls"), sheet_name="Departamentos anual", header=None)
for i in range(0, 60):
    r = [str(v)[:14] for v in g.iloc[i, :12].tolist()]
    print(i, r)


# ====================================================================================================
# Sección 26. Mercado laboral Meta 2007-2025: series, sexo, zona y tablas
# ====================================================================================================
plt.close("all")


def geih(sheet):
    g = pd.read_excel(archivo("anex-GEIHDepartamentos-2025.xls"), sheet_name=sheet, header=None)
    out = {}
    for i in range(len(g) - 3):
        if str(g.iloc[i + 1, 0]).strip() == "Concepto":
            dep = str(g.iloc[i, 0]).strip()
            yrs = [int(float(v)) for v in g.iloc[i + 2, 1:].dropna()]
            b = g.iloc[i + 3 : i + 17, : len(yrs) + 1].dropna(how="all")
            b = b[b.iloc[:, 0].notna()]
            df = pd.DataFrame(
                b.iloc[:, 1:].values.astype(float), index=[str(x).strip() for x in b.iloc[:, 0]], columns=yrs
            )
            out[dep] = df
    return out


GA = geih("Departamentos anual")
print(list(GA)[:3], len(GA))
print([k for k in GA if "Nac" in k or "Total" in k])
m = GA["Meta"]
print(m.index.tolist())
print(m.loc[:, 2019:].round(1))
GH = geih("Departamentos anual hombres")
GM = geih("Departamentos anual mujeres")
GC = geih("Departamento anual Cabeceras")
GR = geih("Departamento anual CentrosP")
print(list(GC)[:3])


# ====================================================================================================
# Sección 27. Laboral: agregado 24 territorios, figuras y tablas
# ====================================================================================================
plt.close("all")
print(list(GA))


def agg(G):
    keys = [
        "Población en edad de trabajar (PET)",
        "Fuerza de trabajo",
        "Población ocupada",
        "Población desocupada",
    ]
    s = sum(G[k].loc[keys] for k in G)
    return pd.DataFrame(
        {
            "TGP": s.loc["Fuerza de trabajo"] / s.loc["Población en edad de trabajar (PET)"] * 100,
            "TO": s.loc["Población ocupada"] / s.loc["Población en edad de trabajar (PET)"] * 100,
            "TD": s.loc["Población desocupada"] / s.loc["Fuerza de trabajo"] * 100,
        }
    ).T


NA = agg(GA)
yrs = list(range(2015, 2026))
m = GA["Meta"]
mm = {
    "TD": "Tasa de Desocupación (TD)",
    "TO": "Tasa de Ocupación (TO)",
    "TGP": "Tasa Global de Participación (TGP)",
}
for k, lab, nm, yl in [
    ("TD", "Tasa de desempleo (%)", "s07_td_meta_nacional", (0, 24)),
    ("TO", "Tasa de ocupación (%)", "s08_to_meta_nacional", (40, 65)),
    ("TGP", "Tasa global de participación (%)", "s09_tgp_meta_nacional", (50, 72)),
]:
    # Methods: tasas laborales del Meta frente al agregado de 23 departamentos y Bogotá
    # 1. TD, TO y TGP anuales del Meta, DANE GEIH (anexo departamental 2025).
    # 2. Comparador: agregado calculado sumando PET, fuerza de trabajo, ocupados y desocupados de los 24 territorios del anexo.
    lines2(yrs, m.loc[mm[k], yrs].values, NA.loc[k, yrs].values, lab, nm, ylim=yl, lc="23 dptos. y Bogotá")
tl = (
    pd.DataFrame(
        {
            "Meta TGP": m.loc[mm["TGP"]],
            "Meta TO": m.loc[mm["TO"]],
            "Meta TD": m.loc[mm["TD"]],
            "Agregado TGP": NA.loc["TGP"],
            "Agregado TO": NA.loc["TO"],
            "Agregado TD": NA.loc["TD"],
            "Ocupados Meta (miles)": m.loc["Población ocupada"],
            "Desocupados Meta (miles)": m.loc["Población desocupada"],
            "Fuera de la FT (miles)": m.loc["Población fuera de la fuerza de trabajo"],
        }
    )
    .loc[2015:2025]
    .round(1)
)
tl.to_csv("tablas3/t_laboral_meta_2015_2025.csv")
print(tl)
# zona
z = pd.DataFrame(
    {
        "Cabeceras": GC["Meta"].loc[[mm["TGP"], mm["TO"], mm["TD"]], 2025].values,
        "Centros poblados y rural disperso": GR["Meta"].loc[[mm["TGP"], mm["TO"], mm["TD"]], 2025].values,
    },
    index=["TGP", "TO", "TD"],
).round(1)
z.to_csv("tablas3/t_laboral_zona_2025.csv")
print(z)
sx = pd.DataFrame(
    {
        "Hombres": GH["Meta"].loc[[mm["TGP"], mm["TO"], mm["TD"]]].loc[:, 2019:2025].stack(),
        "Mujeres": GM["Meta"].loc[[mm["TGP"], mm["TO"], mm["TD"]]].loc[:, 2019:2025].stack(),
    }
).round(1)
print(sx.unstack(0) if False else sx.loc[mm["TO"]])
# zona figura agrupada
fig, ax = new()
x = np.arange(3)
ax.bar(x - 0.2, z["Cabeceras"], 0.4, color=MH, label="Cabeceras", zorder=3)
ax.bar(
    x + 0.2,
    z["Centros poblados y rural disperso"],
    0.4,
    color=SEC,
    edgecolor=HI,
    lw=0.5,
    label="Centros poblados y rural disperso",
    zorder=3,
)
for i in range(3):
    ax.text(i - 0.2, z.iloc[i, 0] + 1, es(z.iloc[i, 0]), ha="center", fontsize=LBL, color=TOP)
    ax.text(i + 0.2, z.iloc[i, 1] + 1, es(z.iloc[i, 1]), ha="center", fontsize=LBL, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(["Participación (TGP)", "Ocupación (TO)", "Desempleo (TD)"])
ax.set_ylabel("Porcentaje (%)")
ax.set_ylim(0, 80)
ax.legend(frameon=False, loc="upper right")
# Methods: s10_laboral_zona.png
# 1. TGP, TO y TD del Meta en 2025 por zona, DANE GEIH anexo departamental (hojas de cabeceras y centros poblados).
save(fig, "s10_laboral_zona")


# ====================================================================================================
# Sección 28. Rehacer figuras laborales y tabla de ocupados por rama 2019-2025
# ====================================================================================================
plt.close("all")
exec(open("estilo.py").read())
for k, lab, nm, yl in [
    ("TD", "Tasa de desempleo (%)", "s07_td_meta_nacional", (0, 24)),
    ("TO", "Tasa de ocupación (%)", "s08_to_meta_nacional", (40, 65)),
    ("TGP", "Tasa global de participación (%)", "s09_tgp_meta_nacional", (50, 72)),
]:
    # Methods: tasas laborales del Meta frente al agregado de 23 departamentos
    # 1. TD, TO y TGP anuales del Meta, DANE GEIH (anexo departamental 2025).
    # 2. Comparador: agregado calculado sumando PET, fuerza de trabajo, ocupados y desocupados de los 23 departamentos del anexo (sin Bogotá).
    lines2(yrs, m.loc[mm[k], yrs].values, NA.loc[k, yrs].values, lab, nm, ylim=yl, lc="23 departamentos")
tl.rename(columns=lambda c: c.replace("Agregado", "23 dptos.")).to_csv("tablas3/t_laboral_meta_2015_2025.csv")
r = pd.read_excel(
    archivo("anex-GEIHDepartamentos-2025.xls"), sheet_name="Ocu ramas anual  Dptos CIIU 4", header=None
)
idx = [i for i in range(len(r)) if str(r.iloc[i, 0]).strip() == "Meta"][0]
print(r.iloc[idx : idx + 20, :10])


# ====================================================================================================
# Sección 29. Tabla de ocupados del Meta por rama 2019-2025
# ====================================================================================================
plt.close("all")
yr = [int(float(v)) for v in r.iloc[idx + 2, 1:].dropna()]
b = r.iloc[idx + 4 : idx + 24, : len(yr) + 1]
b = b[b.iloc[:, 0].notna()]
ram = pd.DataFrame(
    b.iloc[:, 1:].values.astype(float), index=[str(x).strip() for x in b.iloc[:, 0]], columns=yr
)
ram = ram.loc[:, 2019:2025]
ram = ram.drop(index=[i for i in ram.index if "No informa" in i])
ram["Var. 2025/2024 (%)"] = (ram[2025] / ram[2024] - 1) * 100
ram["Part. 2025 (%)"] = ram[2025] / ram.loc["Total ocupados", 2025] * 100
ram.round(1).to_csv("tablas3/t_ocupados_rama_2019_2025.csv")
print(ram.round(1))


# ====================================================================================================
# Sección 30. Limpiar tabla de ocupados por rama
# ====================================================================================================
plt.close("all")
ram = ram.drop(index=["Nariño", "Concepto"], errors="ignore")
ram.round(1).to_csv("tablas3/t_ocupados_rama_2019_2025.csv")
print(ram[[2019, 2024, 2025, "Var. 2025/2024 (%)", "Part. 2025 (%)"]].round(1).to_string())


# ====================================================================================================
# Sección 31. Pobreza monetaria: 23 departamentos, personas, líneas, ingreso, brecha
# ====================================================================================================
plt.close("all")
PM = archivo("anex-PMDepartamental-2025.xlsx")


def pm(sheet):
    d = pd.read_excel(PM, sheet_name=sheet, header=None)
    ih = [i for i in range(25) if str(d.iloc[i, 0]).strip().lower().startswith("departamento")][0]
    print(
        sheet,
        "| header:",
        [str(v)[:12] for v in d.iloc[ih].tolist()[:14]],
        "| next:",
        [str(v)[:10] for v in d.iloc[ih + 1].tolist()[:14]],
    )
    return d, ih


# El resto de esta celda no se ejecutó en el análisis original (la lectura de estas hojas se rehízo en las celdas siguientes); se omite.


# ====================================================================================================
# Sección 32. Ver estructura de la hoja de pobreza monetaria
# ====================================================================================================
plt.close("all")
d = pd.read_excel(PM, sheet_name="Pobreza Monetaria Act.Met.", header=None)
for i in range(0, 40):
    print(i, [str(v)[:12] for v in d.iloc[i, :13].tolist()])


# ====================================================================================================
# Sección 33. Extraer bloques de pobreza por departamento y graficar
# ====================================================================================================
plt.close("all")


def blocks(sheet):
    d = pd.read_excel(PM, sheet_name=sheet, header=None)
    out = []
    for i in range(len(d)):
        row = d.iloc[i]
        if pd.isna(row[0]) and str(row[1]).startswith("202"):
            yrs = [int(float(v)) for v in row[1:].dropna()]
            j = i + 1
            rows = []
            while j < len(d) and pd.notna(d.iloc[j, 0]) and str(d.iloc[j, 0]).strip() not in ("",):
                rows.append(d.iloc[j, : len(yrs) + 1].tolist())
                j += 1
            title = " ".join(str(d.iloc[k, 0]) for k in range(max(0, i - 8), i) if pd.notna(d.iloc[k, 0]))[
                :120
            ]
            df = pd.DataFrame(
                [r[1:] for r in rows], index=[str(r[0]).strip() for r in rows], columns=yrs
            ).apply(pd.to_numeric, errors="coerce")
            out.append((title, df))
    return out


B = {}
for s in [
    "Pobreza Monetaria Act.Met.",
    "Pobreza Extrema Act.Met.",
    "Gini",
    "Ingpc Act.Met.",
    "LP_LI Act.Met.",
    "Brecha Act.Met.",
    "Severidad Act.Met.",
    "Población",
]:
    B[s] = blocks(s)
    print(s, [(t[:70], df.shape) for t, df in B[s]])


# ====================================================================================================
# Sección 34. Tablas y figuras de pobreza monetaria departamental
# ====================================================================================================
plt.close("all")
inc = B["Pobreza Monetaria Act.Met."][0][1]
per = B["Pobreza Monetaria Act.Met."][1][1]
ince = B["Pobreza Extrema Act.Met."][0][1]
pere = B["Pobreza Extrema Act.Met."][1][1]
gini = B["Gini"][0][1]
ing = B["Ingpc Act.Met."][0][1]
lp = B["LP_LI Act.Met."][0][1]
li = B["LP_LI Act.Met."][1][1]
br = B["Brecha Act.Met."][0][1]
bre = B["Brecha Act.Met."][1][1]
sv = B["Severidad Act.Met."][0][1]
sve = B["Severidad Act.Met."][1][1]
nk = [k for k in inc.index if "Nacion" in k][0]
t = pd.DataFrame(
    {
        "Pobreza 2024": inc[2024],
        "Pobreza 2025": inc[2025],
        "Extrema 2024": ince[2024],
        "Extrema 2025": ince[2025],
        "Gini 2025": gini[2025],
    }
).sort_values("Pobreza 2025")
t.round(3).to_csv("tablas3/t_pobreza_departamentos.csv")
print(t.round(2))
print("Meta rank pobreza (menor=1):", list(t.index).index("Meta") + 1, "de", len(t) - 1)
tm = pd.DataFrame(
    {
        "Incidencia pobreza (%)": inc.loc["Meta"],
        "Personas pobres (miles)": per.loc["Meta"],
        "Incidencia extrema (%)": ince.loc["Meta"],
        "Personas en extrema (miles)": pere.loc["Meta"],
        "Brecha pobreza": br.loc["Meta"],
        "Severidad pobreza": sv.loc["Meta"],
        "Brecha extrema": bre.loc["Meta"],
        "Severidad extrema": sve.loc["Meta"],
        "Gini": gini.loc["Meta"],
        "Ingreso per cápita (pesos)": ing.loc["Meta"],
        "Ingreso per cápita nacional (pesos)": ing.loc[nk],
        "Línea de pobreza (pesos)": lp.loc["Meta"],
        "Línea de pobreza extrema (pesos)": li.loc["Meta"],
    }
).T
tm.round(3).to_csv("tablas3/t_pobreza_meta_2021_2025.csv")
print(tm.round(2))
q = t.drop(nk)["Pobreza 2025"].sort_values()
fig, ax = new((6.5, 4.6))
hgrid(ax)
y = np.arange(len(q))
ax.barh(y, q, color=[ACC if k == "Meta" else c for k, c in zip(q.index, grad(q))], height=0.72, zorder=3)
ax.axvline(inc.loc[nk, 2025], color=TOP, ls=":", lw=1)
ax.text(inc.loc[nk, 2025] + 0.5, len(q) - 0.6, f"Nacional {es(inc.loc[nk,2025])}", fontsize=LBL, color=TOP)
for i, v in enumerate(q):
    ax.text(v + 0.4, i, es(v), va="center", fontsize=8, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(q.index, fontsize=8)
ax.set_xlabel("Incidencia de la pobreza monetaria, 2025 (%)")
ax.set_xlim(0, 75)
# Methods: s11_pobreza_departamentos.png
# 1. Incidencia de la pobreza monetaria 2025 en 23 departamentos y Bogotá, DANE (GEIH, metodología actualizada); línea punteada = total nacional.
save(fig, "s11_pobreza_departamentos")
fig, ax = new()
x = np.arange(5)
ys = list(range(2021, 2026))
ax.bar(x - 0.2, per.loc["Meta", ys], 0.4, color=MH, label="Pobreza monetaria", zorder=3)
ax.bar(x + 0.2, pere.loc["Meta", ys], 0.4, color=SEC, edgecolor=HI, lw=0.5, label="Pobreza extrema", zorder=3)
for i, yv in enumerate(ys):
    ax.text(
        i - 0.2, per.loc["Meta", yv] + 5, es(per.loc["Meta", yv], 0), ha="center", fontsize=LBL, color=TOP
    )
    ax.text(
        i + 0.2, pere.loc["Meta", yv] + 5, es(pere.loc["Meta", yv], 0), ha="center", fontsize=LBL, color=TOP
    )
ax.set_xticks(x)
ax.set_xticklabels(ys)
ax.set_ylabel("Personas (miles)")
ax.set_ylim(0, 420)
ax.legend(frameon=False, loc="upper right")
# Methods: s12_personas_pobreza.png
# 1. Personas en pobreza monetaria y en pobreza monetaria extrema en el Meta, miles, DANE 2021-2025.
save(fig, "s12_personas_pobreza")
lines2(
    ys,
    ing.loc["Meta", ys].values / 1000,
    ing.loc[nk, ys].values / 1000,
    "Ingreso per cápita mensual (miles de pesos)",
    "s13_ingreso_percapita",
    ylim=(0, 1400),
)


# ====================================================================================================
# Sección 35. Educación por nivel (MEN) y pobreza multidimensional (TerriData)
# ====================================================================================================
plt.close("all")
print(tm.to_string())
men = pd.read_csv(archivo("MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR__B_SICA_Y_MEDIA_POR_DEPARTAMENTO.csv"))
men.columns = [c.strip() for c in men.columns]
print(men.DEPARTAMENTO.unique()[:40])
mt = men[men.DEPARTAMENTO.str.upper().str.contains("META")].copy()
for c in mt.columns[3:]:
    mt[c] = pd.to_numeric(mt[c].map(str).str.replace("%", "").str.replace(",", "."), errors="coerce")
mt = mt.set_index("AÑO").sort_index()
print(mt.loc[2019:].T.to_string())


# ====================================================================================================
# Sección 36. Tablas y figuras de educación básica y media por nivel
# ====================================================================================================
plt.close("all")
yy = list(range(2019, 2025))
cov = pd.DataFrame(
    {
        ("Neta", n): mt[f"COBERTURA_NETA{s}"]
        for n, s in [
            ("Total", ""),
            ("Transición", "_TRANSICIÓN"),
            ("Primaria", "_PRIMARIA"),
            ("Secundaria", "_SECUNDARIA"),
            ("Media", "_MEDIA"),
        ]
    }
)
for n, s in [
    ("Total", ""),
    ("Transición", "_TRANSICIÓN"),
    ("Primaria", "_PRIMARIA"),
    ("Secundaria", "_SECUNDARIA"),
    ("Media", "_MEDIA"),
]:
    cov[("Bruta", n)] = mt[f"COBERTURA_BRUTA{s}"]
cov.loc[yy].T.round(1).to_csv("tablas3/t_cobertura_nivel_2019_2024.csv")
tr = pd.DataFrame(
    {
        "Tasa de matriculación 5-16": mt["TASA_MATRICULACIÓN_5_16"],
        "Deserción total": mt["DESERCIÓN"],
        "Deserción transición": mt["DESERCIÓN_TRANSICIÓN"],
        "Deserción primaria": mt["DESERCIÓN_PRIMARIA"],
        "Deserción secundaria": mt["DESERCIÓN_SECUNDARIA"],
        "Deserción media": mt["DESERCIÓN_MEDIA"],
        "Aprobación total": mt["APROBACIÓN"],
        "Aprobación primaria": mt["APROBACIÓN_PRIMARIA"],
        "Aprobación media": mt["APROBACIÓN_MEDIA"],
        "Reprobación total": mt["REPROBACIÓN"],
        "Reprobación secundaria": mt["REPROBACIÓN_SECUNDARIA"],
        "Reprobación media": mt["REPROBACIÓN_MEDIA"],
        "Repitencia total": mt["REPITENCIA"],
        "Repitencia primaria": mt["REPITENCIA_PRIMARIA"],
        "Repitencia secundaria": mt["REPITENCIA_SECUNDARIA"],
        "Repitencia media": mt["REPITENCIA_MEDIA"],
        "Población 5-16 años": mt["POBLACIÓN_5_16"],
    }
)
tr.loc[yy].T.round(2).to_csv("tablas3/t_trayectoria_escolar_2019_2024.csv")
# figura cobertura bruta por nivel
fig, ax = new()
sty = {
    "Transición": (SEC, "D", "-"),
    "Primaria": (MID, "o", "-"),
    "Secundaria": (MH, "s", "--"),
    "Media": (TOP, "^", "-"),
}
for n, (c_, mk, ls) in sty.items():
    s = cov[("Bruta", n)].loc[2015:2024] if 2015 in cov.index else cov[("Bruta", n)]
    ax.plot(s.index, s.values, color=c_, marker=mk, ls=ls, lw=2.2, markeredgecolor=HI, label=n)
    ax.annotate(
        es(s.values[-1]),
        (s.index[-1], s.values[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.axhline(100, color=HI, ls=":", lw=0.8)
ax.set_ylabel("Cobertura bruta (%)")
ax.set_xlim(s.index.min() - 0.5, s.index.max() + 1)
ax.set_xticks(s.index[:: max(1, len(s) // 10)])
ax.set_ylim(60, 125)
ax.legend(frameon=False, loc="lower left", ncol=4)
# Methods: s14_cobertura_bruta_nivel.png
# 1. Cobertura bruta en transición, primaria, secundaria y media del Meta, MEN (datos abiertos, estadísticas por departamento).
save(fig, "s14_cobertura_bruta_nivel")
fig, ax = new()
x = np.arange(4)
lv = ["Transición", "Primaria", "Secundaria", "Media"]
v = [
    (
        mt.loc[2024, "DESERCIÓN_" + l.upper().replace("Ó", "Ó")]
        if False
        else mt.loc[
            2024,
            {
                "Transición": "DESERCIÓN_TRANSICIÓN",
                "Primaria": "DESERCIÓN_PRIMARIA",
                "Secundaria": "DESERCIÓN_SECUNDARIA",
                "Media": "DESERCIÓN_MEDIA",
            }[l],
        ]
    )
    for l in lv
]
v2 = [
    mt.loc[
        2019,
        {
            "Transición": "DESERCIÓN_TRANSICIÓN",
            "Primaria": "DESERCIÓN_PRIMARIA",
            "Secundaria": "DESERCIÓN_SECUNDARIA",
            "Media": "DESERCIÓN_MEDIA",
        }[l],
    ]
    for l in lv
]
ax.bar(x - 0.2, v2, 0.4, color=SEC, edgecolor=HI, lw=0.5, label="2019", zorder=3)
ax.bar(x + 0.2, v, 0.4, color=MH, label="2024", zorder=3)
for i in range(4):
    ax.text(i - 0.2, v2[i] + 0.1, es(v2[i], 2), ha="center", fontsize=LBL, color=TOP)
    ax.text(i + 0.2, v[i] + 0.1, es(v[i], 2), ha="center", fontsize=LBL, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(lv)
ax.set_ylabel("Deserción intraanual (%)")
ax.set_ylim(0, 7.5)
ax.legend(frameon=False, loc="upper left")
# Methods: s15_desercion_nivel.png
# 1. Tasa de deserción intraanual por nivel educativo en el Meta, 2019 y 2024, MEN.
save(fig, "s15_desercion_nivel")
fig, ax = new()
for n, c_, mk in [("total", TOP, "o"), ("primaria", MID, "s"), ("secundaria", MH, "D"), ("media", SEC, "^")]:
    s = tr["Repitencia " + n].loc[2015:2024]
    ax.plot(s.index, s.values, color=c_, marker=mk, lw=2.2, markeredgecolor=HI, label=n.capitalize())
    ax.annotate(
        es(s.values[-1], 2),
        (s.index[-1], s.values[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
    )
ax.set_ylabel("Tasa de repitencia (%)")
ax.set_xticks(s.index)
ax.set_xlim(s.index.min() - 0.5, s.index.max() + 1.2)
ax.legend(frameon=False, loc="upper left")
# Methods: s16_repitencia.png
# 1. Tasa de repitencia total y por nivel en el Meta, MEN.
save(fig, "s16_repitencia")
print(cov.loc[yy].T.round(1))
print(mt.index.min())


# ====================================================================================================
# Sección 37. Arreglar repitencia y extraer IPM y privaciones de TerriData
# ====================================================================================================
plt.close("all")
fig, ax = new()
for n, c_, mk, off in [
    ("total", TOP, "o", -9),
    ("primaria", MID, "s", 7),
    ("secundaria", MH, "D", 0),
    ("media", SEC, "^", 0),
]:
    s = tr["Repitencia " + n].loc[2015:2024]
    ax.plot(s.index, s.values, color=c_, marker=mk, lw=2.2, markeredgecolor=HI, label=n.capitalize())
    ax.annotate(
        es(s.values[-1], 2),
        (s.index[-1], s.values[-1]),
        xytext=(8, off),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
    )
ax.set_ylabel("Tasa de repitencia (%)")
ax.set_xticks(s.index)
ax.set_xlim(s.index.min() - 0.5, s.index.max() + 1.2)
ax.legend(frameon=False, loc="upper left")
# Methods: s16_repitencia.png
# 1. Tasa de repitencia total y por nivel en el Meta, MEN (datos abiertos).
save(fig, "s16_repitencia")
t = td()


def tdtab(sub=None, dim=None, inds=None, y0=2018, terr=("Meta", "Colombia")):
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


ipm = tdtab(sub="Privaciones por hogar del IPM")
print(ipm.round(1).to_string()[:6000])


# ====================================================================================================
# Sección 38. Tablas y figuras de IPM por privación y NBI
# ====================================================================================================
plt.close("all")
base = [
    i for i in ipm.index.get_level_values(0).unique() if " en Cabecera" not in i and " en Centros" not in i
]
rows = []
for b in base:
    rows.append(
        [
            b,
            ipm.loc[(b, "Meta"), 2018],
            ipm.loc[(b, "Meta"), 2024],
            ipm.loc[(b, "Meta"), 2025],
            ipm.loc[(b + " en Cabecera", "Meta"), 2025],
            ipm.loc[(b + " en Centros poblados y rural disperso", "Meta"), 2025],
        ]
    )
P15 = (
    pd.DataFrame(
        rows, columns=["Privación", "Total 2018", "Total 2024", "Total 2025", "Cabecera 2025", "Rural 2025"]
    )
    .set_index("Privación")
    .sort_values("Total 2025")
)
P15.round(1).to_csv("tablas3/t_ipm_privaciones.csv")
print(P15.round(1))
fig, ax = new((6.5, 4.8))
hgrid(ax)
y = np.arange(len(P15))
ax.barh(y + 0.2, P15["Cabecera 2025"], 0.4, color=MH, label="Cabeceras", zorder=3)
ax.barh(y - 0.2, P15["Rural 2025"], 0.4, color=ACC, label="Centros poblados y rural disperso", zorder=3)
for i, (a, b_) in enumerate(zip(P15["Cabecera 2025"], P15["Rural 2025"])):
    ax.text(a + 0.6, i + 0.2, es(a), va="center", fontsize=7.5, color=TOP)
    ax.text(b_ + 0.6, i - 0.2, es(b_), va="center", fontsize=7.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(P15.index, fontsize=8)
ax.set_xlabel("Hogares con la privación, 2025 (%)")
ax.set_xlim(0, 100)
ax.legend(frameon=False, loc="lower right")
# Methods: s17_ipm_privaciones.png
# 1. Porcentaje de hogares del Meta con cada una de las 15 privaciones del IPM, 2025, por zona, DANE vía TerriData (DNP).
save(fig, "s17_ipm_privaciones")
agg_ipm = tdtab(sub="Indicadores agregados de IPM", y0=2018)
print(agg_ipm.round(1).to_string())
nbi = tdtab(sub="Necesidades Básicas Insatisfechas", y0=2018)
print(nbi.round(2).to_string())


# ====================================================================================================
# Sección 39. Rehacer figura de privaciones y guardar tablas de IPM agregado y NBI
# ====================================================================================================
plt.close("all")
lab = {
    "Acceso inadecuado a eliminacion de excretas": "Eliminación inadecuada de excretas",
    "Barreras de acceso a servicios de salud": "Barreras de acceso a salud",
    "Material inadecuado de paredes exteriores": "Paredes exteriores inadecuadas",
    "Material inadecuado de pisos": "Pisos inadecuados",
    "Cuidado integral a primera infancia": "Cuidado de primera infancia",
    "Sin acceso a fuente de agua mejorada": "Sin fuente de agua mejorada",
    "Desempleo de larga duracion": "Desempleo de larga duración",
    "Hacinamiento critico": "Hacinamiento crítico",
}
fig, ax = new((5.0, 6.0))
hgrid(ax)
y = np.arange(len(P15)) * 1.3
ax.barh(y + 0.27, P15["Cabecera 2025"], 0.52, color=MH, label="Cabeceras", zorder=3)
ax.barh(y - 0.27, P15["Rural 2025"], 0.52, color=ACC, label="Rural disperso", zorder=3)
for i, (a, b_) in enumerate(zip(P15["Cabecera 2025"], P15["Rural 2025"])):
    ax.text(a + 0.8, y[i] + 0.27, es(a), va="center", fontsize=8.5, color=TOP)
    ax.text(b_ + 0.8, y[i] - 0.27, es(b_), va="center", fontsize=8.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels([lab.get(i, i) for i in P15.index], fontsize=8.5)
ax.set_xlabel("Hogares con la privación, 2025 (%)")
ax.set_xlim(0, 95)
ax.set_ylim(-0.8, y[-1] + 0.8)
ax.legend(frameon=False, loc="lower right")
# Methods: s17_ipm_privaciones.png
# 1. Porcentaje de hogares del Meta con cada una de las 15 privaciones del IPM en 2025, en cabeceras y en centros poblados y rural disperso, DANE vía TerriData (DNP).
save(fig, "s17_ipm_privaciones")
agg_ipm.droplevel(1).loc[[i for i in agg_ipm.index.get_level_values(0) if "Censo" not in i]].round(1).to_csv(
    "tablas3/t_ipm_agregados_2018_2025.csv"
)
nbi.round(2).to_csv("tablas3/t_nbi_2018.csv")


# ====================================================================================================
# Sección 40. Extraer tablas TerriData de salud, servicios, seguridad, paz, demografía y cultivos
# ====================================================================================================
plt.close("all")
pd.set_option("display.width", 250)
pd.set_option("display.max_colwidth", 70)
sal = tdtab(dim="Salud", y0=2018)
sal.round(2).to_csv("tablas3/t_td_salud.csv")
print(sal.round(1).to_string())


# ====================================================================================================
# Sección 41. Figuras y tabla resumen de salud
# ====================================================================================================
plt.close("all")
S = lambda i: i
r1 = tdlines(
    "Mortalidad por desnutrición en menores de 5 años",
    "Mortalidad por desnutrición (por 100.000 menores de 5)",
    "s18_desnutricion",
    y0=2015,
    ylim=(0, 22),
)
r2 = tdlines(
    "Incidencia de la tuberculosis",
    "Incidencia de tuberculosis (por 100.000 hab.)",
    "s19_tuberculosis",
    y0=2017,
    ylim=(0, 70),
)
r3 = tdlines(
    "Tasa de mortalidad prematura por enfermedades del sistema circulatorio",
    "Mortalidad prematura circulatoria (por 100.000)",
    "s20_mort_circulatorio",
    y0=2017,
    ylim=(0, 160),
)
r4 = tdlines(
    "Tasa de mortalidad prematura por diabetes mellitus",
    "Mortalidad prematura por diabetes (por 100.000)",
    "s21_mort_diabetes",
    y0=2017,
    ylim=(0, 40),
)
r5 = tdlines(
    "Porcentaje de nacidos vivos con 4 o más consultas de control prenatal",
    "Nacidos vivos con 4 o más controles (%)",
    "s22_controles_prenatales",
    y0=2015,
    ylim=(60, 95),
)
keys = [
    "Tasa de mortalidad (x cada 1.000 habitantes)",
    "Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)",
    "Tasa de mortalidad infantil en menores de 5 años",
    "Tasa de mortalidad neonatal",
    "Razón de mortalidad materna a 42 días",
    "Mortalidad por desnutrición en menores de 5 años",
    "Mortalidad en menores de 5 años por infección respiratoria aguda (IRA)",
    "Tasa de mortalidad prematura por enfermedades del sistema circulatorio",
    "Tasa de mortalidad prematura por diabetes mellitus",
    "Tasa ajustada de mortalidad por tumor maligno de la mama de la mujer",
    "Tasa ajustada de mortalidad por tumor maligno del cuello del útero",
    "Tasa ajustada de mortalidad por tumor maligno de la próstata",
    "Incidencia de la tuberculosis",
    "Incidencia del VIH",
    "Porcentaje de nacidos vivos con bajo peso al nacer",
    "Porcentaje de nacidos vivos con 4 o más consultas de control prenatal",
    "Porcentaje de partos atendidos por personal calificado",
    "Tasa de fecundidad específica en mujeres de 10 a 14 años",
    "Cobertura del régimen subsidiado",
]
rows = []
for k in keys:
    s = sal.loc[k]
    ym = s.loc["Meta"].dropna()
    yc = s.loc["Colombia"].dropna()
    y = int(ym.index.max())
    rows.append([k, y, ym.loc[2018] if 2018 in ym.index else np.nan, ym.loc[y], yc.get(y, np.nan)])
ts = pd.DataFrame(rows, columns=["Indicador", "Año", "Meta 2018", "Meta último año", "Colombia último año"])
ts.round(1).to_csv("tablas3/t_salud_resumen.csv")
print(ts.round(1).to_string())


# ====================================================================================================
# Sección 42. Tablas TerriData: vivienda, seguridad, paz, finanzas, demografía
# ====================================================================================================
plt.close("all")
viv = tdtab(dim="Vivienda y acceso a servicios públicos", y0=2016)
viv.round(2).to_csv("tablas3/t_td_vivienda.csv")
seg = tdtab(dim="Convivencia y seguridad ciudadana", y0=2018)
seg.round(2).to_csv("tablas3/t_td_seguridad.csv")
paz = tdtab(dim="Paz y víctimas", y0=2015)
paz.round(2).to_csv("tablas3/t_td_paz.csv")
fin = tdtab(dim="Finanzas públicas", y0=2015, terr=("Meta",))
fin.round(1).to_csv("tablas3/t_td_finanzas_gobernacion.csv")


def show(df, pat, cols):
    q = df[[bool(__import__("re").search(pat, i)) for i in df.index.get_level_values(0)]]
    print(q.loc[:, [c for c in cols if c in q.columns]].round(1).to_string())


show(
    viv,
    "REC|energ|Déficit|Internet",
    "2018 2019 2020 2021 2022 2023 2024 2025".split() and [2018, 2020, 2022, 2023, 2024, 2025],
)


# ====================================================================================================
# Sección 43. Figuras de servicios públicos y vivienda por zona
# ====================================================================================================
plt.close("all")


def g(ind, terr, y):
    try:
        return viv.loc[(ind, terr), y]
    except KeyError:
        return np.nan


servs = [
    ("Acueducto", "Cobertura de acueducto"),
    ("Alcantarillado", "Cobertura de alcantarillado"),
    ("Aseo", "Cobertura de aseo"),
]
fig, ax = new()
x = np.arange(3)
w = 0.27
u = [g(f"{k} urbana (REC)", "Meta", 2023) for _, k in servs]
r_ = [g(f"{k} rural (REC)", "Meta", 2023) for _, k in servs]
tt = [g(f"{k} (REC)", "Meta", 2023) for _, k in servs]
for off, vals, c_, lb in [(-w, tt, TOP, "Total"), (0, u, MH, "Urbana"), (w, r_, ACC, "Rural")]:
    ax.bar(x + off, vals, w, color=c_, label=lb, zorder=3)
    for i, v in enumerate(vals):
        ax.text(i + off, v + 1.2, es(v), ha="center", fontsize=8, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels([s for s, _ in servs])
ax.set_ylabel("Cobertura 2023 (%)")
ax.set_ylim(0, 105)
ax.legend(frameon=False, loc="upper right", ncol=3)
# Methods: s23_servicios_zona.png
# 1. Cobertura de acueducto, alcantarillado y aseo del Meta en 2023, total, urbana y rural, Reporte de Estratificación y Coberturas (REC) vía TerriData.
save(fig, "s23_servicios_zona")
tdlines(
    "Cobertura de energía eléctrica rural",
    "Cobertura de energía rural (%)",
    "s24_energia_rural",
    y0=2015,
    ylim=(40, 100),
)
tdlines(
    "Penetración de acceso fijo a Internet",
    "Accesos fijos a internet por 100 hab.",
    "s25_internet",
    y0=2015,
    ylim=(0, 22),
)
dz = pd.DataFrame(
    {"Cuantitativo": [2.7, 32.4], "Cualitativo": [16.4, 27.7]},
    index=["Cabeceras", "Centros poblados y rural disperso"],
)
fig, ax = new()
x = np.arange(2)
ax.bar(x, dz["Cuantitativo"], 0.5, color=TOP, label="Déficit cuantitativo", zorder=3)
ax.bar(
    x,
    dz["Cualitativo"],
    0.5,
    bottom=dz["Cuantitativo"],
    color=SEC,
    edgecolor=HI,
    lw=0.5,
    label="Déficit cualitativo",
    zorder=3,
)
for i in range(2):
    a, b_ = dz.iloc[i]
    ax.text(i, a / 2, es(a), ha="center", va="center", fontsize=LBL, color="white", fontweight="bold")
    ax.text(i, a + b_ / 2, es(b_), ha="center", va="center", fontsize=LBL, color=TOP)
    ax.text(i, a + b_ + 1.5, "Total " + es(a + b_), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels(dz.index)
ax.set_ylabel("Hogares con déficit, 2024 (%)")
ax.set_ylim(0, 72)
ax.legend(frameon=False, loc="upper left")
# Methods: s26_deficit_zona.png
# 1. Déficit habitacional cuantitativo y cualitativo de los hogares del Meta en 2024 por zona, DANE (GEIH) vía TerriData.
save(fig, "s26_deficit_zona")


# ====================================================================================================
# Sección 44. Correcciones de etiquetas en figuras de vivienda, energía y salud
# ====================================================================================================
plt.close("all")
tot = {"Cabeceras": 19.2, "Centros poblados y rural disperso": 60.1}
fig, ax = new()
x = np.arange(2)
ax.bar(x, dz["Cuantitativo"], 0.5, color=TOP, label="Déficit cuantitativo", zorder=3)
ax.bar(
    x,
    dz["Cualitativo"],
    0.5,
    bottom=dz["Cuantitativo"],
    color=SEC,
    edgecolor=HI,
    lw=0.5,
    label="Déficit cualitativo",
    zorder=3,
)
for i, k in enumerate(dz.index):
    a, b_ = dz.iloc[i]
    if a > 5:
        ax.text(i, a / 2, es(a), ha="center", va="center", fontsize=LBL, color="white", fontweight="bold")
    else:
        ax.text(
            i + 0.28, a / 2 + 0.3, es(a), ha="left", va="center", fontsize=LBL, color=TOP, fontweight="bold"
        )
    ax.text(i, a + b_ / 2, es(b_), ha="center", va="center", fontsize=LBL, color=TOP)
    ax.text(i, a + b_ + 1.5, "Total " + es(tot[k]), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels(dz.index)
ax.set_ylabel("Hogares con déficit, 2024 (%)")
ax.set_ylim(0, 72)
ax.legend(frameon=False, loc="upper left")
# Methods: s26_deficit_zona.png
# 1. Déficit habitacional cuantitativo y cualitativo de los hogares del Meta en 2024 por zona, DANE (GEIH) vía TerriData; el total es el publicado.
save(fig, "s26_deficit_zona")
tdlines(
    "Cobertura de energía eléctrica rural",
    "Cobertura de energía rural (%)",
    "s24_energia_rural",
    y0=2018,
    ylim=(40, 100),
)
tdlines(
    "Mortalidad por desnutrición en menores de 5 años",
    "Desnutrición (x 100.000 menores de 5)",
    "s18_desnutricion",
    y0=2015,
    ylim=(0, 22),
)
tdlines(
    "Incidencia de la tuberculosis",
    "Tuberculosis (casos x 100.000 hab.)",
    "s19_tuberculosis",
    y0=2017,
    ylim=(0, 70),
)
tdlines(
    "Tasa de mortalidad prematura por enfermedades del sistema circulatorio",
    "Mortalidad circulatoria (x 100.000)",
    "s20_mort_circulatorio",
    y0=2017,
    ylim=(0, 160),
)
tdlines(
    "Tasa de mortalidad prematura por diabetes mellitus",
    "Mortalidad por diabetes (x 100.000)",
    "s21_mort_diabetes",
    y0=2017,
    ylim=(0, 40),
)
tdlines(
    "Porcentaje de nacidos vivos con 4 o más consultas de control prenatal",
    "Nacidos con 4 o más controles (%)",
    "s22_controles_prenatales",
    y0=2015,
    ylim=(60, 95),
)
show(
    seg,
    "Tasa de (homicidio intencional|hurto a personas|secuestro|extorsión|violencia interpersonal|violencia intrafamiliar por|delitos sexuales)|Violencia Psico",
    [2018, 2020, 2022, 2023, 2024, 2025],
)


# ====================================================================================================
# Sección 45. Figuras de seguridad y extracción de paz y finanzas
# ====================================================================================================
plt.close("all")
fig, ax = new()
for ind, c_, mk, lb, ls in [
    ("Tasa de homicidio intencional en áreas rurales por cada 100.000 habitantes", ACC, "o", "Rural", "-"),
    ("Tasa de homicidio intencional en áreas urbanas por cada 100.000 habitantes", MH, "s", "Urbana", "-"),
]:
    xm, ym = ser(ind, "Meta", 2015)
    ax.plot(xm, ym, color=c_, marker=mk, lw=2.4, markeredgecolor=HI, label=lb, ls=ls)
    ax.annotate(
        es(ym[-1]),
        (xm[-1], ym[-1]),
        xytext=(8, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=TOP,
        fontweight="bold",
    )
ax.set_ylabel("Homicidios por 100.000 hab.")
ax.set_xticks(xm)
ax.set_xlim(xm.min() - 0.5, xm.max() + 1)
ax.set_ylim(0, max(ax.get_ylim()[1], 60))
ax.legend(frameon=False, loc="upper right")
# Methods: s27_homicidio_zona.png
# 1. Tasa de homicidio intencional en áreas urbanas y rurales del Meta, Policía Nacional y DANE vía TerriData.
save(fig, "s27_homicidio_zona")
tdlines(
    "Tasa de hurto a personas por cada 100.000 habitantes",
    "Hurto a personas (x 100.000 hab.)",
    "s28_hurto",
    y0=2015,
    ylim=(0, 900),
)
tdlines(
    "Tasa de secuestro por cada 100.000 habitantes",
    "Secuestro (x 100.000 hab.)",
    "s29_secuestro",
    fmt=1,
    y0=2015,
    ylim=(0, 3),
)
tdlines(
    "Tasa de violencia interpersonal por cada 100.000 habitantes",
    "Violencia interpersonal (x 100.000)",
    "s30_violencia_interpersonal",
    y0=2015,
    ylim=(0, 450),
)
tdlines(
    "Tasa de homicidio intencional en mujeres por cada 100.000 habitantes",
    "Homicidio de mujeres (x 100.000)",
    "s31_homicidio_mujeres",
    y0=2015,
    ylim=(0, 8),
)
seg_keys = [
    "Tasa de homicidio intencional por cada 100.000 habitantes",
    "Tasa de homicidio intencional en hombres por cada 100.000 habitantes",
    "Tasa de homicidio intencional en mujeres por cada 100.000 habitantes",
    "Tasa de homicidio intencional en áreas urbanas por cada 100.000 habitantes",
    "Tasa de homicidio intencional en áreas rurales por cada 100.000 habitantes",
    "Tasa de hurto a personas por cada 100.000 habitantes",
    "Tasa de extorsión por cada 100.000 habitantes",
    "Tasa de secuestro por cada 100.000 habitantes",
    "Tasa de violencia interpersonal por cada 100.000 habitantes",
    "Tasa de violencia intrafamiliar por cada 100.000 habitantes",
    "Tasa de delitos sexuales por cada 100.000 habitantes",
    "Tasa de homicidios en accidentes de tránsito por cada 100.000 habitantes",
]
tt = seg.loc[[k for k in seg_keys if k in seg.index.get_level_values(0)], [2022, 2023, 2024, 2025]].round(1)
tt.to_csv("tablas3/t_seguridad_2022_2025.csv")
print(tt.to_string())
print(paz.round(1).to_string())
print(fin.loc[:, 2018:].round(0).to_string()[:7000])


# ====================================================================================================
# Sección 46. Finanzas de la Gobernación: OEC, IDF, inversión sectorial y SGP
# ====================================================================================================
plt.close("all")
oec = tdtab(sub="Operaciones efectivas de caja", y0=2019, terr=("Meta",)).droplevel(1)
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
    "Recursos del balance y variación de depósitos",
]
O = oec.loc[[o for o in order if o in oec.index]] / 1000
O.round(0).to_csv("tablas3/t_oec_gobernacion_2019_2024.csv")
print(O.round(0).to_string())
pc = oec.loc[[i for i in oec.index if "per cápita" in i]]
print(pc.round(0).to_string())
idf = tdtab(sub="Nuevo Índice de Desempeño Fiscal", y0=2020, terr=("Meta",)).droplevel(1)
idf.round(1).to_csv("tablas3/t_idf_componentes.csv")
print(idf.round(1).to_string())
inv = tdtab(sub="Inversión por sectores", y0=2017, terr=("Meta",)).droplevel(1)
invp = inv.loc[[i for i in inv.index if i.startswith("Porcentaje")]]
inva = inv.loc[[i for i in inv.index if i.startswith("Inversión -")]]
print((inva / 1000).round(0).to_string())
sgp = tdtab(sub="SGP - Distribución asignaciones SGP por sectores", y0=2018, terr=("Meta",)).droplevel(1)
print((sgp / 1000).round(0).to_string())


# ====================================================================================================
# Sección 47. OEC de la Gobernación por indicador
# ====================================================================================================
plt.close("all")
print(t[t.Indicador == "Ingresos totales"][["Subcategoría", "terr", "anio", "valor"]].tail(6))
rows = {}
for o in order:
    x_, y_ = ser(o, "Meta", 2015)
    rows[o] = pd.Series(y_, index=x_)
O = pd.DataFrame(rows).T / 1000
O = O.loc[:, 2015:]
O.round(0).to_csv("tablas3/t_oec_gobernacion_2015_2024.csv")
print(O.loc[:, 2019:].round(0).to_string())
inds_inv = [i for i in t.Indicador.unique() if str(i).startswith("Inversión - ")]
ia = {i.replace("Inversión - ", ""): pd.Series(*ser(i, "Meta", 2016)[::-1]) for i in inds_inv}
IA = pd.DataFrame(ia).T / 1000
print(IA.round(0).to_string())
sg = {
    i: pd.Series(*ser(i, "Meta", 2018, sub="SGP - Distribución asignaciones SGP por sectores")[::-1])
    for i in ["Educación", "Salud", "Agua potable", "Fonpet - Asignaciones Especiales", "Total asignado SGP"]
}
SG = pd.DataFrame(sg).T / 1000
print(SG.round(0).to_string())


# ====================================================================================================
# Sección 48. Corregir el formato numérico de TerriData
# ====================================================================================================
plt.close("all")
raw_td = pd.read_csv(archivo("terridata_meta_colombia.txt"), sep="|", dtype=str)
s = raw_td["Dato Numérico"].dropna()
print(s[s.str.contains(r"\.")].head(8).tolist())
print(s[s.str.contains(",")].head(8).tolist())
print(s.str.count(r"\.").max(), (s.str.contains(r"\.") & s.str.contains(",")).sum())


# ====================================================================================================
# Sección 49. Reparsear TerriData con separadores correctos y regenerar caché
# ====================================================================================================
plt.close("all")
print(
    "con punto sin coma:",
    (s.str.contains(r"\.") & ~s.str.contains(",")).sum(),
    s[(s.str.contains(r"\.") & ~s.str.contains(","))].head().tolist(),
)
raw_td["valor"] = pd.to_numeric(
    raw_td["Dato Numérico"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
    errors="coerce",
)
raw_td["anio"] = pd.to_numeric(raw_td["Año"], errors="coerce")
raw_td["terr"] = raw_td["Entidad"]
old = pd.read_pickle(".cache/td.pkl")
both = old["valor"].notna() & raw_td["valor"].notna()
print(
    "cambios en valores previamente leídos:",
    (abs(old.loc[both, "valor"] - raw_td.loc[both, "valor"]) > 1e-9).sum(),
    "nuevos no nulos:",
    raw_td.valor.notna().sum() - old.valor.notna().sum(),
)
raw_td.to_pickle(".cache/td.pkl")


# ====================================================================================================
# Sección 50. Finanzas de la Gobernación con datos completos
# ====================================================================================================
plt.close("all")
TD = None
t = td()
rows = {o: pd.Series(*ser(o, "Meta", 2015)[::-1]) for o in order}
O = pd.DataFrame(rows).T / 1e3
O = O.loc[:, 2015:]
O.round(0).to_csv("tablas3/t_oec_gobernacion_2015_2024.csv")
print(O.loc[:, 2019:].round(0).to_string())
ia = {i.replace("Inversión - ", ""): pd.Series(*ser(i, "Meta", 2016)[::-1]) for i in inds_inv}
IA = pd.DataFrame(ia).T / 1e3
IA.round(0).to_csv("tablas3/t_inversion_sectores_gobernacion.csv")
print(IA.round(0).to_string())
sg = {
    i: pd.Series(*ser(i, "Meta", 2018, sub="SGP - Distribución asignaciones SGP por sectores")[::-1])
    for i in ["Educación", "Salud", "Agua potable", "Fonpet - Asignaciones Especiales", "Total asignado SGP"]
}
SG = pd.DataFrame(sg).T / 1e3
SG.round(0).to_csv("tablas3/t_sgp_gobernacion.csv")
print(SG.round(0).to_string())
print(
    t[(t.Indicador == "Ingresos totales") & (t.terr == "Meta")][
        ["anio", "Dato Numérico", "Unidad de Medida"]
    ].tail(3)
)


# ====================================================================================================
# Sección 51. Unidades y figuras de finanzas de la Gobernación
# ====================================================================================================
plt.close("all")
print(
    t[t.Indicador == "Inversión - Educación"]["Unidad de Medida"].unique(),
    t[(t.Indicador == "Total asignado SGP")]["Unidad de Medida"].unique(),
)
yy = list(range(2019, 2025))
x = np.arange(len(yy))
fig, ax = new()
comp = [
    ("Ingresos tributarios", TOP),
    ("Ingresos no tributarios", MID),
    ("Transferencias de los ingresos corrientes", SEC),
    ("Ingresos de capital", MH),
]
bot = np.zeros(len(yy))
for k, c_ in comp:
    v = O.loc[k, yy].values / 1000
    ax.bar(
        x,
        v,
        0.65,
        bottom=bot,
        color=c_,
        label=k.replace(" de los ingresos corrientes", "").replace("Ingresos ", "").capitalize(),
        zorder=3,
    )
    bot += v
for i, v in enumerate(bot):
    ax.text(i, v + 0.03, es(v, 2), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels(yy)
ax.set_ylabel("Billones de pesos corrientes")
ax.set_ylim(0, 2.0)
ax.legend(frameon=False, loc="upper left", ncol=2)
# Methods: s32_ingresos_gobernacion.png
# 1. Ingresos de la Gobernación del Meta por tipo según operaciones efectivas de caja, millones de pesos convertidos a billones, DNP vía TerriData.
save(fig, "s32_ingresos_gobernacion")
fig, ax = new()
ax.bar(
    x - 0.2,
    O.loc["Funcionamiento", yy] / 1000,
    0.4,
    color=SEC,
    edgecolor=HI,
    lw=0.5,
    label="Funcionamiento",
    zorder=3,
)
ax.bar(x + 0.2, O.loc["Gastos de capital (Inversión)", yy] / 1000, 0.4, color=MH, label="Inversión", zorder=3)
for i, yv in enumerate(yy):
    a = O.loc["Funcionamiento", yv] / 1000
    b_ = O.loc["Gastos de capital (Inversión)", yv] / 1000
    ax.text(i - 0.2, a + 0.03, es(a, 2), ha="center", fontsize=7.5, color=TOP)
    ax.text(i + 0.2, b_ + 0.03, es(b_, 2), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(yy)
ax.set_ylabel("Billones de pesos corrientes")
ax.set_ylim(0, 2.4)
ax.legend(frameon=False, loc="upper left")
# Methods: s33_gastos_gobernacion.png
# 1. Gastos de funcionamiento y de inversión (gastos de capital) de la Gobernación del Meta, operaciones efectivas de caja, DNP vía TerriData.
save(fig, "s33_gastos_gobernacion")
ia20 = (IA[2020] / 1e9).sort_values()
ia20 = ia20[ia20 > 0.3]
short = {
    "Agua potable y saneamiento básico (sin incluir proyectos de vis)": "Agua potable y saneamiento",
    "Servicios públicos diferentes a acueducto alcantarillado y aseo (sin incluir proyectos de vivienda de interés social)": "Otros servicios públicos",
    "Atención a grupos vulnerables - promoción social": "Grupos vulnerables",
}
bars_h(
    [short.get(i, i) for i in ia20.index],
    list(ia20.values),
    "Inversión 2020 (miles de millones de pesos)",
    "s34_inversion_sectores_2020",
    fmt=1,
    hi=["Educación"],
)
SGb = (
    SG.loc[["Educación", "Salud", "Agua potable", "Fonpet - Asignaciones Especiales"], 2018:2024].fillna(0)
    / 1e9
)
fig, ax = new()
bot = np.zeros(SGb.shape[1])
xs = np.arange(SGb.shape[1])
for (k, row), c_ in zip(SGb.iterrows(), [TOP, MH, MID, SEC]):
    ax.bar(
        xs,
        row.values,
        0.65,
        bottom=bot,
        color=c_,
        label=k.replace(" - Asignaciones Especiales", ""),
        zorder=3,
    )
    bot += row.values
tot = SG.loc["Total asignado SGP", 2018:2024].values / 1e9
for i, v in enumerate(tot):
    ax.text(i, v + 6, es(v, 0), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
ax.set_xticks(xs)
ax.set_xticklabels(SGb.columns)
ax.set_ylabel("Miles de millones de pesos")
ax.set_ylim(0, 560)
ax.legend(frameon=False, loc="upper left", ncol=2)
# Methods: s35_sgp_gobernacion.png
# 1. Asignaciones del Sistema General de Participaciones al departamento del Meta por sector, pesos corrientes convertidos a miles de millones, DNP vía TerriData; etiqueta = total asignado.
save(fig, "s35_sgp_gobernacion")
(SG / 1e9).round(1).to_csv("tablas3/t_sgp_gobernacion.csv")
(IA / 1e9).round(1).to_csv("tablas3/t_inversion_sectores_gobernacion.csv")


# ====================================================================================================
# Sección 52. Corregir escala de inversión sectorial y SGP
# ====================================================================================================
plt.close("all")
print(t[t.Indicador == "Inversión - Educación"][["Unidad de Medida"]].drop_duplicates())
ia20 = (IA[2020] / 1e6).sort_values()
ia20 = ia20[ia20 > 3]
bars_h(
    [short.get(i, i) for i in ia20.index],
    list(ia20.values),
    "Inversión 2020 (miles de millones de pesos)",
    "s34_inversion_sectores_2020",
    fmt=1,
    hi=["Educación"],
)
SGb = (
    SG.loc[["Educación", "Salud", "Agua potable", "Fonpet - Asignaciones Especiales"], 2018:2024].fillna(0)
    / 1e6
)
fig, ax = new()
bot = np.zeros(SGb.shape[1])
xs = np.arange(SGb.shape[1])
for (k, row), c_ in zip(SGb.iterrows(), [TOP, MH, MID, SEC]):
    ax.bar(
        xs,
        row.values,
        0.65,
        bottom=bot,
        color=c_,
        label=k.replace(" - Asignaciones Especiales", ""),
        zorder=3,
    )
    bot += row.values
tot = SG.loc["Total asignado SGP", 2018:2024].values / 1e6
for i, v in enumerate(tot):
    ax.text(i, v + 6, es(v, 0), ha="center", fontsize=LBL, color=TOP, fontweight="bold")
ax.set_xticks(xs)
ax.set_xticklabels(SGb.columns)
ax.set_ylabel("Miles de millones de pesos")
ax.set_ylim(0, 560)
ax.legend(frameon=False, loc="upper left", ncol=2)
# Methods: s35_sgp_gobernacion.png
# 1. Asignaciones del Sistema General de Participaciones al departamento del Meta por sector, pesos corrientes convertidos a miles de millones, DNP vía TerriData; etiqueta = total asignado.
save(fig, "s35_sgp_gobernacion")
(SG / 1e6).round(1).to_csv("tablas3/t_sgp_gobernacion.csv")
(IA / 1e6).round(1).to_csv("tablas3/t_inversion_sectores_gobernacion.csv")
print((IA[[2018, 2020]] / 1e6).round(1))
print((SG / 1e6).round(1))


# ====================================================================================================
# Sección 53. Finanzas municipales por municipio 2025 (OEC histórico DNP)
# ====================================================================================================
plt.close("all")
oe = pd.read_excel(archivo("HistoricoOEC_Con_SGR_Para_Municipios_Periodo_2000_2025.xlsx"), header=17)
print(oe.columns.tolist()[:20])
print(oe.shape)
mo = oe[
    oe.iloc[:, 0].map(str).str.contains("Meta", case=False)
    | oe.apply(lambda r: "Meta" in str(r.values[:4]), axis=1)
]
print(mo.iloc[:5, :12])


# ====================================================================================================
# Sección 54. Tabla municipal 2025 y figura de ingresos tributarios por municipio
# ====================================================================================================
plt.close("all")
print(oe.columns.tolist()[20:])
mo = oe[oe.Departamento.map(str).str.strip() == "Meta"].copy()
mo["Entidad"] = mo.Entidad.map(str).str.strip()
m25 = mo[mo["Año"] == 2025].set_index("Entidad")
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
bal = [c for c in oe.columns if "éficit" in c or "eficit" in c or "uperávit" in c]
print(reg, inv, bal)
T = m25[cols + reg[:1] + inv[:1] + bal[-1:]].copy()
T = T.sort_values("INGRESOS TOTALES", ascending=False)
T.round(0).to_csv("tablas3/t_finanzas_municipios_2025.csv")
print(T.round(0).to_string())
print("n municipios", len(T))


# ====================================================================================================
# Sección 55. Figura de balance municipal y extracción de pilares IDC 2026
# ====================================================================================================
plt.close("all")
b = (T[" Déficit o Superávit Total "] / 1000).sort_values()
fig, ax = new((5.2, 6.2))
hgrid(ax)
y = np.arange(len(b))
ax.barh(y, b, color=[ACC if v < 0 else MH for v in b], height=0.72, zorder=3)
ax.axvline(0, color=HI, lw=0.8)
for i, v in enumerate(b):
    ax.text(
        v + (3 if v >= 0 else -3),
        i,
        es(v),
        va="center",
        ha="left" if v >= 0 else "right",
        fontsize=8,
        color=TOP,
    )
ax.set_yticks(y)
ax.set_yticklabels(b.index, fontsize=8.5)
ax.set_xlabel("Déficit (-) o superávit, 2025 (miles de millones)")
ax.set_xlim(-300, 60)
# Methods: s36_balance_municipios.png
# 1. Déficit o superávit total de cada municipio del Meta en 2025 según operaciones efectivas de caja con SGR, DNP (histórico OEC), millones convertidos a miles de millones.
save(fig, "s36_balance_municipios")
import pypdfium2 as pdfium

pdf = pdfium.PdfDocument(archivo("indice-departamental-de-competitividad-2026.pdf"))
print(len(pdf))
hits = []
for i in range(len(pdf)):
    tx = pdf[i].get_textpage().get_text_range()
    if "Meta" in tx and ("Pilar" in tx or "pilar" in tx):
        hits.append(i)
print(hits[:40])


# ====================================================================================================
# Sección 56. Buscar la ficha del Meta en el IDC 2026
# ====================================================================================================
plt.close("all")
txt = [pdf[i].get_textpage().get_text_range() for i in range(len(pdf))]
for i, tx in enumerate(txt):
    if tx.count("Meta") >= 2 or ("META" in tx):
        print(i, tx.count("Meta"), tx[:150].replace("\n", " | "))
i0 = [i for i, tx in enumerate(txt) if "META" in tx or ("Meta" in tx and "Fortalezas" in tx)]
print(i0)


# ====================================================================================================
# Sección 57. Tabla y figura de pilares del IDC 2026 para el Meta
# ====================================================================================================
plt.close("all")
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
pos = [13, 17, 15, 32, 17, 10, 14, 12, 10, 18, 13, 27, 17]
sc = [5.90, 4.76, 4.57, 6.70, 7.55, 4.51, 5.80, 6.99, 3.80, 5.91, 3.28, 2.27, 3.97]
ch = [0.4, -0.1, 0.1, -0.1, 0.3, 0.3, 0.3, 0.2, 0.3, 0.0, -0.4, 0.2, -0.6]
I = pd.DataFrame(
    {"Pilar": pil, "Puntaje 2026": sc, "Cambio frente a 2025": ch, "Posición 2026 (entre 33)": pos}
)
I.to_csv("tablas3/t_idc_pilares_meta_2026.csv", index=False)
q = I.sort_values("Posición 2026 (entre 33)", ascending=False)
fig, ax = new((5.4, 4.6))
hgrid(ax)
y = np.arange(len(q))
v = q["Posición 2026 (entre 33)"].values
ax.barh(y, v, color=[ACC if p >= 20 else c for p, c in zip(v, grad(-v))], height=0.7, zorder=3)
for i, (p, s_) in enumerate(zip(v, q["Puntaje 2026"])):
    ax.text(p + 0.4, i, f"{p}  ({es(s_,2)})", va="center", fontsize=8.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(q["Pilar"].str.replace(" y formación para el trabajo", " y FpT"), fontsize=8.5)
ax.set_xlabel("Posición entre 33 territorios (1 = mejor)")
ax.set_xlim(0, 38)
# Methods: s37_idc_pilares.png
# 1. Posición (y puntaje de 0 a 10 entre paréntesis) del Meta en los 13 pilares del Índice Departamental de Competitividad 2026, CPC y Universidad del Rosario (perfil departamental).
# 2. Barras coral = posiciones 20 o peores.
save(fig, "s37_idc_pilares")


# ====================================================================================================
# Sección 58. Pilares IDC solo con posiciones
# ====================================================================================================
plt.close("all")
I = pd.DataFrame({"Pilar": pil, "Posición 2026 (entre 33)": pos})
I.to_csv("tablas3/t_idc_pilares_meta_2026.csv", index=False)
q = I.sort_values("Posición 2026 (entre 33)", ascending=False)
fig, ax = new((5.4, 4.6))
hgrid(ax)
y = np.arange(len(q))
v = q["Posición 2026 (entre 33)"].values
ax.barh(y, v, color=[ACC if p >= 20 else c for p, c in zip(v, grad(-v))], height=0.7, zorder=3)
for i, p in enumerate(v):
    ax.text(p + 0.4, i, str(p), va="center", fontsize=8.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(q["Pilar"].str.replace(" y formación para el trabajo", " y FpT"), fontsize=8.5)
ax.set_xlabel("Posición entre 33 territorios (1 = mejor)")
ax.set_xlim(0, 36)
# Methods: s37_idc_pilares.png
# 1. Posición del Meta en los 13 pilares del Índice Departamental de Competitividad 2026, CPC y Universidad del Rosario (perfil departamental, p. 106).
# 2. Barras coral = posiciones 20 o peores.
save(fig, "s37_idc_pilares")


# ====================================================================================================
# Sección 59. Figuras de comercio exterior, turismo y tejido empresarial
# ====================================================================================================
plt.close("all")
cs = pd.read_csv("tablas3/comercio_series_mincit.csv")
fig, ax = new()
x = np.arange(len(cs))
ax.bar(x - 0.2, cs.export_total_musd, 0.4, color=MH, label="Exportaciones (FOB)", zorder=3)
ax.bar(
    x + 0.2, cs.import_total_musd, 0.4, color=SEC, edgecolor=HI, lw=0.5, label="Importaciones (CIF)", zorder=3
)
for i, (a, b_) in enumerate(zip(cs.export_total_musd, cs.import_total_musd)):
    ax.text(i - 0.2, a + 8, str(a), ha="center", fontsize=8, color=TOP)
    ax.text(i + 0.2, b_ + 8, str(b_), ha="center", fontsize=8, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels([str(a).replace("ene-sep ", "Ene-sep\n") for a in cs.anio], fontsize=8.5)
ax.set_ylabel("Millones de dólares")
ax.set_ylim(0, 740)
ax.legend(frameon=False, loc="upper left")
# Methods: s38_comercio_total.png
# 1. Exportaciones totales (FOB) e importaciones (CIF) del Meta, millones de dólares, DANE-DIAN según perfil departamental del MinCIT (noviembre de 2026).
save(fig, "s38_comercio_total")
fig, ax = new()
ax.bar(
    x,
    cs.export_nme_musd,
    0.6,
    color=[
        ACC if "ene" in str(a) and "2026" in str(a) else c for a, c in zip(cs.anio, grad(cs.export_nme_musd))
    ],
    zorder=3,
)
for i, v in enumerate(cs.export_nme_musd):
    ax.text(i, v + 0.6, str(v), ha="center", fontsize=LBL, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels([str(a).replace("ene-sep ", "Ene-sep\n") for a in cs.anio], fontsize=8.5)
ax.set_ylabel("Millones de dólares FOB")
ax.set_ylim(0, 40)
# Methods: s39_export_nme.png
# 1. Exportaciones no minero-energéticas del Meta, millones de dólares FOB, DANE-DIAN según MinCIT (noviembre de 2026).
save(fig, "s39_export_nme")
dd = pd.read_csv("tablas3/comercio_destinos_origenes_mincit.csv")
fig, axs = plt.subplots(1, 2, figsize=(6.5, 3.6))
for ax, tp, c_ in [(axs[0], "destino", MH), (axs[1], "origen", HI)]:
    q = dd[dd.tipo == tp].iloc[::-1]
    y = np.arange(len(q))
    ax.barh(y, q.part_ene_sep_2026, color=c_, height=0.7, zorder=3)
    for i, v in enumerate(q.part_ene_sep_2026):
        ax.text(v + 1, i, es(v), va="center", fontsize=8, color=TOP)
    ax.set_yticks(y)
    ax.set_yticklabels(q.pais, fontsize=8)
    ax.set_xlim(0, 60)
    ax.set_xlabel(("Destinos" if tp == "destino" else "Orígenes") + ", % ene-sep 2026", fontsize=9)
    for s_ in ("top", "right"):
        ax.spines[s_].set_visible(False)
    ax.grid(axis="x", color=SEC, ls="--", lw=0.6)
    ax.set_axisbelow(True)
fig.tight_layout()
# Methods: s40_destinos_origenes.png
# 1. Participación de los principales países de destino de las exportaciones y de origen de las importaciones del Meta, enero-septiembre de 2026, DANE-DIAN según MinCIT.
save(fig, "s40_destinos_origenes")
ts_ = pd.read_csv("tablas3/turismo_series_mincit.csv")
fig, ax = new()
q = ts_.dropna(subset=["turismo_interno_destino_meta_miles"])
x = np.arange(len(q))
ax.bar(x, q.turismo_interno_destino_meta_miles, 0.6, color=MH, label="Turismo interno (pernocta)", zorder=3)
ax.bar(
    x,
    q.excursionismo_destino_meta_miles,
    0.6,
    bottom=q.turismo_interno_destino_meta_miles,
    color=SEC,
    edgecolor=HI,
    lw=0.5,
    label="Excursionismo (sin pernocta)",
    zorder=3,
)
for i, (a, b_) in enumerate(zip(q.turismo_interno_destino_meta_miles, q.excursionismo_destino_meta_miles)):
    ax.text(i, a / 2, es(a), ha="center", va="center", fontsize=8, color="white")
    ax.text(i, a + b_ / 2, es(b_), ha="center", va="center", fontsize=8, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(q.anio.astype(int))
ax.set_ylabel("Visitantes internos (miles)")
ax.set_ylim(0, 150)
ax.legend(frameon=False, loc="upper right")
# Methods: s41_visitantes_internos.png
# 1. Visitantes internos con destino al Meta (residentes de las 24 principales ciudades), turismo interno y excursionismo, miles, DANE EGIT según MinCIT.
save(fig, "s41_visitantes_internos")
te = pd.read_csv("tablas3/tejido_empresarial_mincit.csv")
te = te[te.empresas >= 380].sort_values("empresas")
bars_h(
    list(te.actividad.str.replace("Actividades ", "").str.capitalize()),
    list(te.empresas.astype(float)),
    "Empresas con matrícula mercantil activa, 2025",
    "s42_tejido_empresarial",
    fmt=0,
    hi=["Comercio y reparación de vehículos"],
)


# ====================================================================================================
# Sección 60. Corregir figuras de comercio y tejido; extraer demografía, cultivos y paz
# ====================================================================================================
plt.close("all")
fig, ax = new()
x = np.arange(len(cs))
ax.bar(x - 0.2, cs.export_total_musd, 0.4, color=MH, label="Exportaciones (FOB)", zorder=3)
ax.bar(
    x + 0.2, cs.import_total_musd, 0.4, color=SEC, edgecolor=HI, lw=0.5, label="Importaciones (CIF)", zorder=3
)
for i, (a, b_) in enumerate(zip(cs.export_total_musd, cs.import_total_musd)):
    ax.text(i - 0.2, a + 8, str(a), ha="center", fontsize=8, color=TOP)
    ax.text(i + 0.2, b_ + 8, str(b_), ha="center", fontsize=8, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels([str(a).replace("ene-sep ", "Ene-sep\n") for a in cs.anio], fontsize=8.5)
ax.set_ylabel("Millones de dólares")
ax.set_ylim(0, 860)
ax.legend(frameon=False, loc="upper center", ncol=2)
# Methods: s38_comercio_total.png
# 1. Exportaciones totales (FOB) e importaciones (CIF) del Meta, millones de dólares, DANE-DIAN según perfil departamental del MinCIT (noviembre de 2026).
save(fig, "s38_comercio_total")
te = pd.read_csv("tablas3/tejido_empresarial_mincit.csv")
te = te[te.empresas >= 380].sort_values("empresas")
short2 = {
    "Agricultura, ganadería, caza, silvicultura y pesca": "Agropecuario",
    "Agua, alcantarillado y gestión de desechos": "Agua y gestión de desechos",
    "Actividades profesionales, científicas y técnicas": "Profesionales y técnicas",
    "Actividades artísticas, de entretenimiento y recreación": "Artísticas y recreación",
}
bars_h(
    [short2.get(a, a) for a in te.actividad],
    list(te.empresas.astype(float)),
    "Empresas activas, 2025",
    "s42_tejido_empresarial",
    fmt=0,
    hi=["Comercio y reparación de vehículos"],
    fs=(5.0, 4.4),
)
dem = tdtab(
    dim="Demografía y población",
    y0=2018,
    inds=[
        "Población total de hombres",
        "Población total de mujeres",
        "Población rural",
        "Población urbana",
        "Porcentaje población rural",
        "Población de 60 años y más",
        "Población menor de 15 años",
        "Tasa de dependencia",
        "Índice de envejecimiento",
        "Porcentaje de población de 60 años y más",
        "Porcentaje de población menores de 15 años",
        "Población indígena",
        "Población negra, mulata, afrocolombiana, raizal, o palenquera",
        "Total Personas",
        "Grupo A",
        "Grupo B",
        "Grupo C",
        "Grupo D",
    ],
)
print(dem.loc[:, [2018, 2020, 2024, 2025, 2026, 2030]].round(1).to_string())
eco = t[
    (t.terr == "Meta") & (t["Subcategoría"].str.startswith("Ordenamiento de los cultivos")) & (t.anio >= 2023)
][["Indicador", "anio", "valor", "Dato Cualitativo"]]
print(eco.sort_values(["anio", "Indicador"]).to_string())
print(paz.round(1).to_string())


# ====================================================================================================
# Sección 61. Paz (coca, minas, reincorporación), demografía y cultivos: tablas y figuras
# ====================================================================================================
plt.close("all")
paz = tdtab(dim="Paz y víctimas", y0=2015)
paz.round(1).to_csv("tablas3/t_td_paz.csv")
print(
    paz.loc[
        [
            i
            for i in paz.index
            if i[0]
            in (
                "Hectáreas de cultivo de coca",
                "Personas en proceso de reincorporación",
                "Eventos de Minas Antipersonal",
                "Víctimas por ocurrencia",
            )
        ]
    ]
    .round(0)
    .to_string()
)
dm = dem.loc[
    [
        ("Población total de hombres", "Meta"),
        ("Población total de mujeres", "Meta"),
        ("Población urbana", "Meta"),
        ("Población rural", "Meta"),
    ],
    [2018, 2020, 2022, 2024, 2025, 2026],
]
print(dm.to_string())
dem.round(1).to_csv("tablas3/t_demografia.csv")
cul = pd.DataFrame(
    {
        "Cultivo": ["Palma de aceite", "Arroz", "Maíz", "Yuca", "Caña"],
        "2023": [704623.75, 468577.78, 304982.00, 142985.45, 69375.20],
        "2024": [679676.88, 501147.66, 302609.91, 141230.70, 69375.20],
        "2025": [764959.06, 538414.00, 410391.63, 176538.20, 69375.20],
    }
)
cul.to_csv("tablas3/t_cultivos_principales.csv", index=False)
fig, ax = new()
x = np.arange(5)
w = 0.27
for off, yv, c_ in [(-w, "2023", SEC), (0, "2024", MID), (w, "2025", TOP)]:
    ax.bar(
        x + off, cul[yv] / 1000, w, color=c_, label=yv, zorder=3, edgecolor=HI if c_ == SEC else None, lw=0.5
    )
for i, v in enumerate(cul["2025"] / 1000):
    ax.text(i + w, v + 12, es(v, 0), ha="center", fontsize=8, color=TOP, fontweight="bold")
ax.set_xticks(x)
ax.set_xticklabels(cul.Cultivo)
ax.set_ylabel("Producción (miles de toneladas)")
ax.set_ylim(0, 880)
ax.legend(frameon=False, loc="upper right", ncol=3)
# Methods: s43_cultivos.png
# 1. Producción de los cinco cultivos de mayor producción en el Meta, toneladas convertidas a miles, Evaluaciones Agropecuarias (UPRA-MinAgricultura) vía TerriData; etiqueta = 2025.
save(fig, "s43_cultivos")


# ====================================================================================================
# Sección 62. Figuras de minas antipersonal y víctimas por año de ocurrencia
# ====================================================================================================
plt.close("all")


def barsY(xs, vs, ylab, name, hl_last=True, fmt=0, ylim=None):
    fig, ax = new()
    x = np.arange(len(xs))
    cols = grad(vs)
    if hl_last:
        cols[-1] = ACC
    ax.bar(x, vs, 0.62, color=cols, zorder=3)
    for i, v in enumerate(vs):
        ax.text(i, v + max(vs) * 0.015, es(v, fmt), ha="center", fontsize=LBL, color=TOP)
    ax.set_xticks(x)
    ax.set_xticklabels(xs)
    ax.set_ylabel(ylab)
    ax.set_ylim(*(ylim or (0, max(vs) * 1.15)))
    return fig, ax


xm, ym = ser("Eventos de Minas Antipersonal", "Meta", 2015)
fig, ax = barsY(xm, ym, "Eventos con minas antipersonal", "s44_minas")
# Methods: s44_minas.png
# 1. Eventos con minas antipersonal registrados en el Meta, Oficina del Alto Comisionado para la Paz (Descontamina Colombia) vía TerriData.
save(fig, "s44_minas")
xv, yv = ser("Víctimas por ocurrencia", "Meta", 2015)
fig, ax = barsY(xv, yv, "Víctimas por año de ocurrencia", "s45_victimas_ocurrencia")
# Methods: s45_victimas_ocurrencia.png
# 1. Personas víctimas por hechos ocurridos cada año en el Meta, Unidad para las Víctimas (RUV) vía TerriData.
save(fig, "s45_victimas_ocurrencia")
print(dict(zip(xv, yv)))


# ====================================================================================================
# Sección 63. Recopilar cifras de tablas previas para la redacción
# ====================================================================================================
plt.close("all")
s11 = tdtab(
    sub="Calidad",
    y0=2015,
    inds=[
        "Puntaje promedio Pruebas Saber 11 - Lectura crítica",
        "Puntaje promedio Pruebas Saber 11 - Matemáticas",
    ],
)
print(s11.round(1).to_string())
sup = tdtab(
    sub="Acceso a la educación",
    y0=2015,
    inds=["Cobertura en educación superior", "Tasa de tránsito inmediato a la educación superior"],
)
print(sup.round(1).to_string())
s11.round(1).to_csv("tablas3/t_saber11.csv")
sup.round(1).to_csv("tablas3/t_educacion_superior.csv")


# ====================================================================================================
# Sección 64. Generar tablas APA formateadas
# ====================================================================================================
plt.close("all")
exec(open("tablas_apa.py").read())
