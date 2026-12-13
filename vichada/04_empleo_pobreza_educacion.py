"""
Informe de coyuntura económica de Vichada 2023-2026.
Paso 4. Mercado laboral, pobreza y educación.

El DANE no publica tasas anuales de empleo ni pobreza monetaria para este departamento, por lo que
se usa el dominio urbano de las capitales de la Orinoquía, la Amazonía y San Andrés de la GEIH y el
índice de pobreza multidimensional (IPM) departamental. La educación se toma del Ministerio de
Educación y de TerriData.

Entradas: Anexo regional de la GEIH, anexo del IPM departamental, estadísticas del MEN y .cache/td.pkl.
Salidas: Figuras c35 a c53, tablas t_laboral_region, t_ipm*, t_educacion y t_saber11, y facts.json actualizado.

Se ejecuta desde la carpeta del departamento:  python 04_empleo_pobreza_educacion.py
"""
import json, re, os

from estilo import *  # paleta, utilidades de figuras y lectura de TerriData
from matplotlib.patches import Patch
from rutas import archivo, archivos

F = json.load(open("facts.json"))

# ---------- Mercado laboral ----------
# DANE no publica tasas departamentales para Vichada: se usa el dominio urbano Orinoquía, Amazonía e Insular (GEIH regiones)
RG = archivo("anex-GEIHRegiones-Isem2026.xls")


def regblock(sheet, label):
    t = pd.read_excel(RG, sheet, header=None)
    i = [k for k in range(len(t)) if str(t.iloc[k, 0]).strip().startswith(label)][0]
    yr = t.iloc[i + 1].ffill()
    sem = t.iloc[i + 2]
    cols = [c for c in t.columns[1:] if pd.notna(sem[c])]
    idx = [f"{int(float(yr[c]))}-{sem[c]}" for c in cols]
    blk = t.iloc[i + 3 : i + 17]
    blk = blk[blk[0].notna()]
    return pd.DataFrame(
        blk[cols].apply(pd.to_numeric, errors="coerce").values,
        index=[str(x).strip() for x in blk[0]],
        columns=idx,
    )


R = regblock("Regiones TNal ", "Total regiones Orinoquía")
N = regblock("Regiones TNal ", "Total nacional")
RH = regblock("Regiones TNal segun sexo", "Total regiones Orinoquía, Amazonía e Insular* - Ho")
RM = regblock("Regiones TNal segun sexo", "Total regiones Orinoquía, Amazonía e Insular* - Mu")
key = lambda df, w: [i for i in df.index if i.startswith(w)][0]


def annual(df, w):
    s = df.loc[key(df, w)]
    s = s[s > 0]
    yrs_ = sorted({int(c[:4]) for c in s.index})
    return pd.Series(
        {
            y: s[[c for c in s.index if c.startswith(str(y))]].mean()
            for y in yrs_
            if len([c for c in s.index if c.startswith(str(y))]) == 2
        }
    )


L = pd.DataFrame(
    {
        f"Región {k}": annual(R, w)
        for k, w in [("TGP", "Tasa Global"), ("TO", "Tasa de Oc"), ("TD", "Tasa de De")]
    }
)
for k, w in [("TGP", "Tasa Global"), ("TO", "Tasa de Oc"), ("TD", "Tasa de De")]:
    L[f"Nacional {k}"] = annual(N, w)
for k, w in [("TGP", "Tasa Global"), ("TD", "Tasa de De")]:
    L[f"Hombres {k}"] = annual(RH, w)
    L[f"Mujeres {k}"] = annual(RM, w)
L = L.loc[2015:]
L.round(2).to_csv("tablas/t_laboral_region.csv")
print(L.round(1).to_string())
sem26 = {
    k: round(float(R.loc[key(R, w), "2026-I"]), 2)
    for k, w in [("TGP", "Tasa Global"), ("TO", "Tasa de Oc"), ("TD", "Tasa de De")]
}
sem25 = {
    k: round(float(R.loc[key(R, w), "2025-I"]), 2)
    for k, w in [("TGP", "Tasa Global"), ("TO", "Tasa de Oc"), ("TD", "Tasa de De")]
}
nsem26 = {
    k: round(float(N.loc[key(N, w), "2026-I"]), 2)
    for k, w in [("TGP", "Tasa Global"), ("TO", "Tasa de Oc"), ("TD", "Tasa de De")]
}
F["laboral_region"] = L.round(2).reset_index().rename(columns={"index": "anio"}).to_dict("records")
F["laboral_sem"] = {"2026-I": sem26, "2025-I": sem25, "nac 2026-I": nsem26}
yrs = list(L.index)
for k, lab, nm, yl in [
    ("TD", "Tasa de desempleo (%)", "c35_td", (0, 20)),
    ("TO", "Tasa de ocupación (%)", "c36_to", (40, 72)),
    ("TGP", "Tasa global de participación (%)", "c37_tgp", (50, 78)),
]:
    lines2(
        yrs,
        L[f"Región {k}"].values,
        L[f"Nacional {k}"].values,
        lab,
        nm,
        ylim=yl,
        lm="Orinoquía, Amazonía e Insular (urbano)",
        lc="Colombia",
    )


def sexlines(k, ylab, name, ylim):
    fig, ax = new()
    y0 = [y for y in yrs if y >= 2019]
    h = L.loc[y0, f"Hombres {k}"]
    w = L.loc[y0, f"Mujeres {k}"]
    ax.plot(y0, h, color=HI, lw=2.4, marker="s", ms=6, label="Hombres")
    ax.plot(y0, w, color=ACC, lw=2.4, marker="o", ms=6, label="Mujeres")
    ax.fill_between(y0, h, w, color=BG, alpha=0.8)
    for s_, c_ in [(h, HI), (w, ACC)]:
        ax.annotate(
            es(s_.iloc[-1]),
            (y0[-1], s_.iloc[-1]),
            xytext=(7, 0),
            textcoords="offset points",
            va="center",
            fontsize=LBL,
            color=c_,
            fontweight="bold",
        )
    ax.set_ylabel(ylab)
    ax.set_xticks(y0)
    ax.set_xlim(y0[0] - 0.4, y0[-1] + 0.7)
    ax.set_ylim(*ylim)
    ax.legend(frameon=False, loc="upper right", ncol=2)
    save(fig, name)


sexlines("TD", "Tasa de desempleo (%)", "c39_desempleo_sexo", (0, 25))
sexlines("TGP", "Tasa global de participación (%)", "c40_participacion_sexo", (30, 95))
x_, y_ = ser("Tasa Global de Participación", DEP, 2018)
F["tgp_td"] = {int(a): round(float(b), 2) for a, b in zip(x_, y_)}
x_, y_ = ser("Tasa Global de Participación", "Colombia", 2018)
F["tgp_td_col"] = {int(a): round(float(b), 2) for a, b in zip(x_, y_)}
tdlines(
    "Tasa de formalidad laboral", "Tasa de formalidad laboral (%)", "c42_formalidad", y0=2021, ylim=(0, 60)
)
for terr in (DEP, "Colombia"):
    x_, y_ = ser("Tasa de formalidad laboral", terr, 2021)
    F["formalidad_" + terr] = {int(a): round(float(b), 2) for a, b in zip(x_, y_)}
x_, y_ = ser("Personas ocupadas en actividades asociadas a turismo", DEP, 2018)
F["ocup_turismo"] = {int(a): round(float(b), 0) for a, b in zip(x_, y_)}

# ---------- Pobreza ----------
# DANE no publica pobreza monetaria departamental para Vichada; se usa el IPM departamental (ECV) y el histórico de TerriData
IP = archivo("anex-PMultidimensional-Departamental-2025.xlsx")
y = pd.read_excel(IP, "IPM_Departamentos", header=None)
hy = y.iloc[11].ffill()
cols = [
    (int(str(hy[c])[:4]), z)
    for c, z in zip(y.columns[1:], ["Total", "Cabeceras", "Centros poblados y rural disperso"] * 8)
]
ipm_all = pd.DataFrame(
    y.iloc[13:46, 1:25].apply(pd.to_numeric, errors="coerce").values,
    index=[str(v).strip() for v in y.iloc[13:46, 0]],
    columns=pd.MultiIndex.from_tuples(cols),
).dropna(how="all")
yr_ = pd.read_excel(IP, "IPM_Regiones", header=None)
rn = [
    i
    for i in range(len(yr_))
    if str(yr_.iloc[i, 0]).strip().lower().startswith("total nacional")
    or str(yr_.iloc[i, 0]).strip().lower() == "nacional"
]
nat = pd.to_numeric(yr_.iloc[rn[0], 1:25], errors="coerce").values if rn else np.full(24, np.nan)
print("nacional IPM", nat)
ipz = pd.DataFrame(
    {z: ipm_all.loc[DEP].xs(z, level=1) for z in ["Total", "Cabeceras", "Centros poblados y rural disperso"]}
)
xn, yn = ser("Índice de pobreza multidimensional - IPM", "Colombia", 2018)
ipz["Nacional"] = [
    19.1,
    17.5,
    18.1,
    16.0,
    12.9,
    12.1,
    11.5,
    9.9,
]  # DANE, IPM nacional publicado (TerriData duplica 2019)
reg = yr_[yr_[0].astype(str).str.startswith("Orinoqu")].iloc[0, 1:25:3].astype(float).values
ipz["Orinoquía-Amazonía"] = reg
ipz.to_csv("tablas/t_ipm.csv")
print(ipz.to_string())
F["ipm_serie"] = ipz.reset_index().rename(columns={"index": "anio"}).to_dict("records")
r25 = ipm_all.xs("Total", axis=1, level=1)[2025].sort_values()
F["ipm_rank"] = int(list(r25.index).index(DEP) + 1)
F["ipm_n"] = len(r25)
r25.to_csv("tablas/t_ipm_departamentos.csv")
fig, ax = new()
x = ipz.index.values
for col, c_, mk, ls in [
    ("Total", MH, "o", "-"),
    ("Cabeceras", MID, "s", "-"),
    ("Centros poblados y rural disperso", SEC, "D", "-"),
    ("Nacional", TOP, "^", "--"),
]:
    ax.plot(x, ipz[col], color=c_, marker=mk, ls=ls, lw=2.2, ms=5, markeredgecolor=HI, label=col)
    ax.annotate(
        es(ipz[col].iloc[-1]),
        (x[-1], ipz[col].iloc[-1]),
        xytext=(7, {"Total": -5, "Nacional": 5}.get(col, 0)),
        textcoords="offset points",
        va="center",
        fontsize=7.5,
        color=TOP,
    )
ax.set_xticks(x)
ax.set_ylabel("Personas en pobreza multidimensional (%)")
ax.set_ylim(0, max(40, np.nanmax(ipz.drop(columns=["Nacional"], errors="ignore").values) * 1.15))
ax.set_xlim(x[0] - 0.4, x[-1] + 0.8)
ax.legend(frameon=False, loc="upper right", ncol=2, fontsize=8)
save(fig, "c43_ipm")
q = r25
fig, ax = new((6.5, 5.4))
hgrid(ax)
yy_ = np.arange(len(q))
ax.barh(yy_, q, color=[ACC if k == DEP else c for k, c in zip(q.index, grad(q))], height=0.72, zorder=3)
for i, v in enumerate(q):
    ax.text(v + 0.5, i, es(v), va="center", fontsize=7, color=TOP)
ax.set_yticks(yy_)
ax.set_yticklabels(q.index, fontsize=7.5)
ax.set_xlabel("Incidencia de la pobreza multidimensional, 2025 (%)")
ax.set_xlim(0, q.max() * 1.12)
save(fig, "c44_ipm_departamentos")
z = pd.read_excel(IP, "IPM_Sexo Jefe", header=None)
rr_ = z[z[0].astype(str).str.strip() == DEP].iloc[0, 1:17].astype(float).values
ipsx = pd.DataFrame(
    {"Jefatura masculina": rr_[0::2], "Jefatura femenina": rr_[1::2]}, index=range(2018, 2026)
)
ipsx.to_csv("tablas/t_ipm_sexo_jefe.csv")
print(ipsx)
F["ipm_sexo"] = ipsx.reset_index().rename(columns={"index": "anio"}).to_dict("records")
fig, ax = new()
x = ipsx.index.values
ax.plot(x, ipsx["Jefatura masculina"], color=HI, lw=2.4, marker="s", ms=6, label="Jefatura masculina")
ax.plot(x, ipsx["Jefatura femenina"], color=ACC, lw=2.4, marker="o", ms=6, label="Jefatura femenina")
ax.fill_between(x, ipsx["Jefatura masculina"], ipsx["Jefatura femenina"], color=BG)
for col, c_ in [("Jefatura masculina", HI), ("Jefatura femenina", ACC)]:
    ax.annotate(
        es(ipsx[col].iloc[-1]),
        (x[-1], ipsx[col].iloc[-1]),
        xytext=(7, 0),
        textcoords="offset points",
        va="center",
        fontsize=LBL,
        color=c_,
        fontweight="bold",
    )
ax.set_xticks(x)
ax.set_ylabel("Pobreza multidimensional (%)")
ax.set_ylim(0, max(30, float(np.nanmax(ipsx[["Jefatura masculina", "Jefatura femenina"]].values)) * 1.2))
ax.set_xlim(x[0] - 0.4, x[-1] + 0.7)
ax.legend(frameon=False, loc="upper right")
save(fig, "c45_ipm_sexo_jefe")
t_ = td()
pr = (
    t_[(t_.terr == DEP) & (t_["Subcategoría"] == "Privaciones por hogar del IPM")]
    .dropna(subset=["valor"])
    .pivot_table(index="Indicador", columns="anio", values="valor", aggfunc="last")
)
base = [i for i in pr.index if not i.endswith("en Cabecera") and "Centros poblados" not in i]
lab = {
    "Acceso inadecuado a eliminacion de excretas": "Inadecuada eliminación de excretas",
    "Analfabetismo": "Analfabetismo",
    "Bajo logro educativo": "Bajo logro educativo",
    "Barreras de acceso a servicios de salud": "Barreras de acceso a servicios de salud",
    "Cuidado integral a primera infancia": "Barreras de cuidado de primera infancia",
    "Desempleo de larga duracion": "Desempleo de larga duración",
    "Hacinamiento critico": "Hacinamiento crítico",
    "Inasistencia escolar": "Inasistencia escolar",
    "Material inadecuado de paredes exteriores": "Material inadecuado de paredes",
    "Material inadecuado de pisos": "Material inadecuado de pisos",
    "Rezago escolar": "Rezago escolar",
    "Sin acceso a fuente de agua mejorada": "Sin acceso a fuente de agua mejorada",
    "Sin aseguramiento en salud": "Sin aseguramiento en salud",
    "Trabajo infantil": "Trabajo infantil",
    "Trabajo informal": "Trabajo informal",
}
y1 = int(pr.columns.max())
y0 = y1 - 1
rows = []
for k in base:
    rur = [i for i in pr.index if i.startswith(k + " en Centros")]
    rows.append(
        {
            "Variable": lab.get(k, k),
            f"Total {y0}": pr.loc[k, y0],
            f"Total {y1}": pr.loc[k, y1],
            f"Cabeceras {y1}": pr.loc[k + " en Cabecera", y1] if k + " en Cabecera" in pr.index else np.nan,
            f"Rural {y1}": pr.loc[rur[0], y1] if rur else np.nan,
        }
    )
ipm = pd.DataFrame(rows).sort_values(f"Total {y1}", ascending=False).round(1)
print(ipm.to_string())
ipm.columns = ["Variable", "Total 2024", "Total 2025", "Cabeceras 2025", "Rural 2025"]
ipm.to_csv("tablas/t_ipm_privaciones.csv", index=False)
F["ipm_priv"] = ipm.to_dict("records")
q = ipm.set_index("Variable").sort_values("Total 2025")
fig, ax = new((6.5, 5.0))
hgrid(ax)
yy_ = np.arange(len(q))
ax.barh(yy_ + 0.2, q["Rural 2025"], 0.4, color=SEC, label="Centros poblados y rural disperso", zorder=3)
ax.barh(yy_ - 0.2, q["Cabeceras 2025"], 0.4, color=MH, label="Cabeceras", zorder=3)
ax.set_yticks(yy_)
ax.set_yticklabels(q.index, fontsize=8)
ax.set_xlabel("Hogares con la privación, 2025 (%)")
ax.set_xlim(0, 100)
ax.legend(frameon=False, loc="lower right")
save(fig, "c46_ipm_privaciones")
hist = {}
for k in [
    "Incidencia de la pobreza monetaria - Metodología Antigua",
    "Incidencia de la pobreza monetaria extrema - Metodología Antigua",
    "Coeficiente de Gini",
]:
    for terr in (DEP, "Colombia"):
        x_, y_ = ser(k, terr, 2002)
        hist[f"{k} | {terr}"] = {int(a): round(float(b), 3) for a, b in zip(x_, y_)}
F["pobreza_hist"] = hist
pd.DataFrame(hist).to_csv("tablas/t_pobreza_historica.csv")
print(pd.DataFrame(hist).tail(8))
# ---------- Educación: MEN y TerriData ----------
men = pd.read_csv(archivo("MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR__B_SICA_Y_MEDIA_POR_DEPARTAMENTO.csv"))
men.columns = [c.strip() for c in men.columns]
mt = men[men.DEPARTAMENTO.str.upper().str.strip() == DEP.upper()].copy()
for c in mt.columns[3:]:
    mt[c] = pd.to_numeric(mt[c].astype(str).str.replace("%", "").str.replace(",", "."), errors="coerce")
mt = mt.set_index("AÑO").sort_index()
yy = [y for y in range(2015, 2025) if y in mt.index]
nat = men.copy()
for c in nat.columns[3:]:
    nat[c] = pd.to_numeric(nat[c].astype(str).str.replace("%", "").str.replace(",", "."), errors="coerce")
cov = pd.DataFrame(
    {
        f"{t_} {n}": mt[f"COBERTURA_{t_.upper()}{s}"]
        for t_ in ("Neta", "Bruta")
        for n, s in [
            ("total", ""),
            ("transición", "_TRANSICIÓN"),
            ("primaria", "_PRIMARIA"),
            ("secundaria", "_SECUNDARIA"),
            ("media", "_MEDIA"),
        ]
    }
)
tr = pd.DataFrame(
    {
        "Deserción total": mt["DESERCIÓN"],
        "Deserción primaria": mt["DESERCIÓN_PRIMARIA"],
        "Deserción secundaria": mt["DESERCIÓN_SECUNDARIA"],
        "Deserción media": mt["DESERCIÓN_MEDIA"],
        "Deserción transición": mt["DESERCIÓN_TRANSICIÓN"],
        "Aprobación total": mt["APROBACIÓN"],
        "Reprobación total": mt["REPROBACIÓN"],
        "Repitencia total": mt["REPITENCIA"],
        "Repitencia primaria": mt["REPITENCIA_PRIMARIA"],
        "Repitencia secundaria": mt["REPITENCIA_SECUNDARIA"],
        "Repitencia media": mt["REPITENCIA_MEDIA"],
        "Población 5-16 años": mt["POBLACIÓN_5_16"],
    }
)
E = pd.concat([cov, tr], axis=1).loc[yy]
E.T.round(2).to_csv("tablas/t_educacion.csv")
print(E.T.round(1).to_string())
F["educacion"] = {
    c: {int(y): (None if pd.isna(v) else round(float(v), 2)) for y, v in E[c].items()} for c in E.columns
}
fig, ax = new()
sty = {
    "transición": (SEC, "D", "-"),
    "primaria": (MID, "o", "-"),
    "secundaria": (MH, "s", "--"),
    "media": (TOP, "^", "-"),
}
for n, (c_, mk, ls) in sty.items():
    s = cov[f"Neta {n}"].loc[yy]
    ax.plot(s.index, s.values, color=c_, marker=mk, ls=ls, lw=2.2, markeredgecolor=HI, label=n.capitalize())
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
ax.set_ylabel("Cobertura neta (%)")
ax.set_xticks(yy)
ax.set_xlim(yy[0] - 0.5, yy[-1] + 1)
ax.set_ylim(20, 105)
ax.legend(frameon=False, loc="lower left", ncol=4)
save(fig, "c49_cobertura_neta")
fig, ax = new()
x = np.arange(4)
lv = ["transición", "primaria", "secundaria", "media"]
y1, y2 = 2019, yy[-1]
v1 = [tr[f"Deserción {l}"].loc[y1] for l in lv]
v2 = [tr[f"Deserción {l}"].loc[y2] for l in lv]
ax.bar(x - 0.2, v1, 0.4, color=SEC, label=str(y1), zorder=3)
ax.bar(x + 0.2, v2, 0.4, color=MH, label=str(y2), zorder=3)
for i in range(4):
    ax.text(i - 0.2, v1[i] + 0.1, es(v1[i], 2), ha="center", fontsize=LBL, color=TOP)
    ax.text(i + 0.2, v2[i] + 0.1, es(v2[i], 2), ha="center", fontsize=LBL, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels([l.capitalize() for l in lv])
ax.set_ylabel("Deserción intraanual (%)")
ax.set_ylim(0, max(v1 + v2) * 1.3)
ax.legend(frameon=False, loc="upper left")
save(fig, "c50_desercion")
tdlines(
    "Cobertura en educación superior",
    "Cobertura en educación superior (%)",
    "c51_educacion_superior",
    y0=2015,
    ylim=(0, 65),
)
tdlines(
    "Tasa de tránsito inmediato a la educación superior",
    "Tránsito inmediato a superior (%)",
    "c52_transito_superior",
    y0=2015,
    ylim=(0, 55),
)
sab = {}
for k in [
    "Puntaje promedio Pruebas Saber 11 - Lectura crítica",
    "Puntaje promedio Pruebas Saber 11 - Matemáticas",
]:
    for terr in (DEP, "Colombia"):
        x_, y_ = ser(k, terr, 2015)
        sab[(k.split(" - ")[1], terr)] = pd.Series(y_, index=x_)
SB = pd.DataFrame(sab)
SB.round(1).to_csv("tablas/t_saber11.csv")
print(SB.round(1).to_string())
F["saber11"] = {
    f"{a} {b}": {int(y): round(float(v), 1) for y, v in SB[(a, b)].dropna().items()} for a, b in SB.columns
}
fig, ax = new()
for (a, b), c_, mk, ls in [
    (("Lectura crítica", DEP), MH, "o", "-"),
    (("Lectura crítica", "Colombia"), MH, "o", ":"),
    (("Matemáticas", DEP), ACC, "s", "-"),
    (("Matemáticas", "Colombia"), ACC, "s", ":"),
]:
    s = SB[(a, b)].dropna()
    ax.plot(
        s.index,
        s.values,
        color=c_,
        marker=mk,
        ls=ls,
        lw=2,
        ms=5,
        label=f"{a}, {b}",
        mfc=c_ if b == DEP else "white",
    )
ax.set_ylabel("Puntaje promedio (0 a 100)")
lo = SB.min().min()
hi_ = SB.max().max()
ax.set_ylim(lo - 2, hi_ + 4)
ax.legend(frameon=False, ncol=2, loc="upper left", fontsize=8)
save(fig, "c53_saber11")
json.dump(F, open("facts.json", "w"), ensure_ascii=False, indent=1, default=float)
