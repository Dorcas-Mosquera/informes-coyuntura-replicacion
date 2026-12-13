"""
Informe de coyuntura económica de Vichada 2023-2026.
Paso 2. Petróleo, gas, valor agregado municipal, cultivos y ganadería.

Promedia la producción fiscalizada de crudo y gas por año y por municipio, calcula la distribución
municipal del valor agregado y resume la producción agrícola y el inventario bovino.

Entradas: Producción fiscalizada de crudo y gas de la ANH, valor agregado municipal del DANE, Evaluaciones
Agropecuarias Municipales (EVA) y base pecuaria.
Salidas: Figuras c12 a c19, tablas t_crudo*, t_gas, t_va_municipal, t_cultivos y t_bovinos*, y facts.json actualizado.

Se ejecuta desde la carpeta del departamento:  python 02_petroleo_agro_municipios.py
"""
import json, re, glob, os, unicodedata

from estilo import *  # paleta, utilidades de figuras y lectura de TerriData
from matplotlib.patches import Patch
from rutas import archivo, archivos

F = json.load(open("facts.json"))


def strip(s):
    return (
        "".join(c for c in unicodedata.normalize("NFD", str(s)) if unicodedata.category(c) != "Mn")
        .upper()
        .strip()
    )


DEPU = strip(DEP)

# ---------- Crudo (ANH), barriles por día promedio ----------
MES = ("ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC")


def crude(f):
    xf = pd.ExcelFile(f)
    for s in xf.sheet_names:
        t = pd.read_excel(f, sheet_name=s, header=None)
        if t.shape[0] == 0:
            continue
        hr = [
            i
            for i in range(min(30, len(t)))
            if t.iloc[i].astype(str).str.strip().str.upper().isin(["DEPARTAMENTO"]).any()
        ]
        if hr:
            break
    hr = hr[0]
    t.columns = [str(c).strip().upper() for c in t.iloc[hr]]
    t = t.iloc[hr + 1 :]
    mcols = [c for c in t.columns if c[:3] in MES]
    vals = t[mcols].apply(pd.to_numeric, errors="coerce")
    dep = t["DEPARTAMENTO"].map(strip)
    mun = t["MUNICIPIO"].map(strip) if "MUNICIPIO" in t.columns else None
    d = vals[dep == DEPU].sum()
    nat = vals[t["DEPARTAMENTO"].notna() & ~dep.str.contains("TOTAL") & (dep != "NAN")].sum()
    bym = vals[dep == DEPU].assign(m=mun[dep == DEPU]).groupby("m").sum() if mun is not None else None
    return d[d > 0], nat[nat > 0], bym


res = []
munis = {}
# Solo los años 2019 a 2026, que son los que analiza el informe (la carpeta Data tiene desde 2013)
CRUDO = [f for f in archivos("*Fiscalizada_Crudo_20*.xlsx") if int(re.search(r"Crudo_(20\d\d)", f).group(1)) >= 2019]
for f in sorted(CRUDO):
    y = int(re.search(r"Crudo_(20\d\d)", f).group(1))
    d, n, bym = crude(f)
    res.append(dict(anio=y, meses=len(d), dep_bpd=d.mean(), nacional_bpd=n.mean()))
    if bym is not None:
        munis[y] = bym.replace(0, np.nan).mean(axis=1)
cr = pd.DataFrame(res).sort_values("anio").reset_index(drop=True)
cr["participacion_pct"] = cr.dep_bpd / cr.nacional_bpd * 100
cr.round(2).to_csv("tablas/t_crudo.csv", index=False)
print(cr.round(1).to_string())
F["crudo"] = cr.round(2).to_dict("records")
# Vichada no registra producción fiscalizada de crudo; las figuras de petróleo solo se dibujan si hay datos
HAY_CRUDO = cr.dep_bpd.fillna(0).sum() > 0
F["hay_crudo"] = bool(HAY_CRUDO)
if HAY_CRUDO:
    fig, ax = new()
    x = cr.anio.values
    v = cr.dep_bpd.values / 1000
    ax.bar(x, v, color=[ACC if a == x.max() else MH for a in x], zorder=3, width=0.7)
    for a, b, m in zip(x, v, cr.meses):
        ax.text(a, b + 2, es(b) + ("" if m == 12 else f"\n({m} meses)"), ha="center", fontsize=7.5, color=TOP)
    ax.set_xticks(x)
    ax.set_ylabel("Miles de barriles por día")
    ax.set_ylim(0, v.max() * 1.22)
    save(fig, "c12_crudo")
    fig, ax = new()
    ax.plot(x, cr.participacion_pct, color=MH, lw=2.6, marker="o", ms=6, markeredgecolor=HI)
    ax.fill_between(x, cr.participacion_pct, 0, color=BG)
    for a, b in zip(x, cr.participacion_pct):
        ax.annotate(
            es(b), (a, b), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=LBL, color=TOP
        )
    ax.set_xticks(x)
    ax.set_ylabel("Participación en la producción nacional (%)")
    ax.set_ylim(0, cr.participacion_pct.max() * 1.3)
    save(fig, "c13_crudo_participacion")
    M = pd.DataFrame(munis)
    ylast = max(M.columns)
    yfull = max([r["anio"] for r in res if r["meses"] == 12])
    mm = M[[yfull - 1, yfull, ylast]].sort_values(ylast, ascending=False).dropna(how="all")
    mm.round(1).to_csv("tablas/t_crudo_municipios.csv")
    print(mm.head(10).round(0).to_string())
    F["crudo_munis"] = {k.title(): round(float(v), 1) for k, v in mm[ylast].dropna().head(8).items()}
    F["crudo_ylast"] = int(ylast)
    mm = mm[~mm.index.str.contains("NN")]
    mm.index = [
        {
            "VILLA NUEVA": "Villanueva",
            "OROCUE": "Orocué",
            "MANI": "Maní",
            "PAZ DE ARIPORO": "Paz de Ariporo",
            "SAN LUIS DE PALENQUE": "San Luis de Palenque",
            "PUERTO RONDON": "Puerto Rondón",
        }.get(i, i.title())
        for i in mm.index
    ]
    F["crudo_munis"] = {k: round(float(v), 1) for k, v in mm[ylast].dropna().head(8).items()}
    top = mm[ylast].dropna().head(10)[::-1]
    bars_h(
        list(top.index),
        list(top.values / 1000),
        f"Producción promedio {ylast} (miles de barriles por día)",
        "c14_crudo_municipios",
        fmt=1,
    )

# ---------- Gas fiscalizado (ANH), miles de pies cúbicos ----------
g = pd.read_csv(archivo("Produccion_Fiscalizada_Gas_Consolidada_20261125.csv"), encoding="latin1")
g["kpc"] = pd.to_numeric(g["ProduccionKpc"].astype(str).str.replace(",", ""), errors="coerce")
g["dep"] = g["Departamento"].map(strip)
ga = (
    g.groupby(["Vigencia", "Mes"])
    .kpc.sum()
    .rename("nac")
    .to_frame()
    .join(g[g.dep == DEPU].groupby(["Vigencia", "Mes"]).kpc.sum().rename("dep"))
)
ga["dias"] = [pd.Period(f"{y}-{m:02d}").days_in_month for y, m in ga.index]
gy = ga.groupby(level=0).apply(
    lambda d: pd.Series(
        {
            "meses": len(d),
            "dep_mpcd": (d.dep / d.dias).mean() / 1000,
            "nac_mpcd": (d.nac / d.dias).mean() / 1000,
        }
    )
)
gy["participacion_pct"] = gy.dep_mpcd / gy.nac_mpcd * 100
gy.round(2).to_csv("tablas/t_gas.csv")
print(gy.round(1).to_string())
F["gas"] = gy.round(2).reset_index().to_dict("records")
fig, ax = new()
x = gy.index.values
ax.bar(x - 0.2, gy.dep_mpcd, 0.4, color=MH, label=DEP, zorder=3)
ax2 = ax.twinx()
ax2.plot(
    x, gy.participacion_pct, color=ACC, lw=2.2, marker="o", ms=5, label="Participación nacional (eje derecho)"
)
for s in ("top",):
    ax2.spines[s].set_visible(False)
ax.set_xticks(x)
ax.set_xticklabels([str(int(a)) for a in x], fontsize=8)
ax.set_ylabel("Millones de pies cúbicos por día")
ax2.set_ylabel("Participación nacional (%)", color=ACC)
ax.set_ylim(0, gy.dep_mpcd.max() * 1.3)
ax2.set_ylim(0, gy.participacion_pct.max() * 1.3)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, loc="upper left", fontsize=8)
save(fig, "c15_gas")

# ---------- Valor agregado municipal (DANE) ----------
va = pd.read_excel(archivo("anex-PIBDep-ValorAgreMuni-2011-2024p.xlsx"), sheet_name="Cuadro 1", header=None)
hr = [i for i in range(30) if str(va.iloc[i, 0]).startswith("Código Municipio")][0]
va.columns = [str(c).strip().replace(".0", "") for c in va.iloc[hr]]
va = va.iloc[hr + 1 :]
vm = va[va["Departamento"].astype(str).str.strip() == DEP].copy()
yc = [c for c in vm.columns if c[:2] == "20"]
vm[yc] = vm[yc].apply(pd.to_numeric, errors="coerce")
vm = vm.set_index(vm.columns[1].strip() if False else "Municipio")
yl = yc[-1]
vm["part"] = vm[yl] / vm[yl].sum() * 100
vm = vm.sort_values(yl, ascending=False)
vm[[yc[0], "2019", "2023", yl, "part"]].round(2).to_csv("tablas/t_va_municipal.csv")
print(yl, vm[[yl, "part"]].head(8).round(1).to_string())
F["va_muni_year"] = yl
F["va_muni"] = {
    k.strip(): [round(float(a), 1), round(float(b), 2)] for k, a, b in zip(vm.index, vm[yl], vm["part"])
}
bars_h(
    [k.strip() for k in vm.index[::-1]],
    list(vm["part"][::-1].values),
    f"Participación en el valor agregado departamental, {yl} (%)",
    "c16_va_municipal",
    fmt=1,
    fs=(6.5, 4.8),
)

# ---------- Evaluaciones agropecuarias municipales (EVA) ----------
e = pd.read_csv(archivo("Evaluaciones_Agropecuarias_Municipales___EVA._2019_-_2025._Base_Agr_cola.csv"))
e = e[e["Departamento"].map(strip) == DEPU]
for c in ("Área sembrada", "Área cosechada", "Producción"):
    e[c] = pd.to_numeric(e[c], errors="coerce")
ec = e.groupby(["Cultivo", "Año"])[["Área sembrada", "Área cosechada", "Producción"]].sum().reset_index()
pv = ec.pivot(index="Cultivo", columns="Año", values="Producción")
ya = pv.columns.max()
pv = pv.sort_values(ya, ascending=False)
ar = ec.pivot(index="Cultivo", columns="Año", values="Área sembrada").reindex(pv.index)
tc = pd.DataFrame(
    {f"Producción {ya-1} (t)": pv[ya - 1], f"Producción {ya} (t)": pv[ya], f"Área sembrada {ya} (ha)": ar[ya]}
).head(10)
tc["Variación (%)"] = (tc.iloc[:, 1] / tc.iloc[:, 0] - 1) * 100
tc.round(1).to_csv("tablas/t_cultivos.csv")
print(tc.round(0).to_string())
F["eva_year"] = int(ya)
F["cultivos"] = tc.round(1).reset_index().to_dict("records")
F["area_total"] = {
    int(y): round(float(ec[ec["Año"] == y]["Área sembrada"].sum()), 0) for y in sorted(ec["Año"].unique())
}
top5 = list(pv.index[:5])
fig, ax = new()
x = np.arange(5)
w = 0.27
for off, yv, c_ in [(-w, ya - 2, SEC), (0, ya - 1, MID), (w, ya, TOP)]:
    ax.bar(x + off, pv.loc[top5, yv] / 1000, w, color=c_, label=str(yv), zorder=3)
for i, v in enumerate(pv.loc[top5, ya] / 1000):
    ax.text(
        i + w,
        v + pv.loc[top5].max().max() / 1000 * 0.02,
        es(v, 0),
        ha="center",
        fontsize=7.5,
        color=TOP,
        fontweight="bold",
    )
ax.set_xticks(x)
ax.set_xticklabels(top5, fontsize=8.5)
ax.set_ylabel("Producción (miles de toneladas)")
ax.set_ylim(0, pv.loc[top5].max().max() / 1000 * 1.18)
ax.legend(frameon=False, loc="upper right", ncol=3)
save(fig, "c17_cultivos")
at = pd.Series(F["area_total"])
fig, ax = new()
xx = np.arange(len(at))
vv = at.values / 1000
ax.bar(xx, vv, color=grad(vv), zorder=3, width=0.7)
for i in range(len(vv)):
    ax.text(i, vv[i] + vv.max() * 0.015, es(vv[i]), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(xx)
ax.set_xticklabels(at.index)
ax.set_ylabel("Área sembrada (miles de hectáreas)")
ax.set_ylim(0, vv.max() * 1.15)
save(fig, "c18_area_sembrada")

# ---------- Inventario bovino (ICA vía UPRA) ----------
b = pd.read_excel(archivo("BasePecuaria20192025.xlsx"), sheet_name="InvBovino", header=None)
hr = [i for i in range(15) if str(b.iloc[i, 0]).strip() == "Departamento"][0]
b.columns = [str(c).strip() for c in b.iloc[hr]]
b = b.iloc[hr + 1 :]
tcol = [c for c in b.columns if c.lower().startswith("total bovino")][0]
b[tcol] = pd.to_numeric(b[tcol], errors="coerce")
b["Año"] = pd.to_numeric(b["Año"], errors="coerce")
bd = b[b["Departamento"].map(strip) == DEPU].groupby("Año")[tcol].sum()
bn = b.groupby("Año")[tcol].sum()
bov = pd.DataFrame({DEP: bd, "Colombia": bn})
bov["participacion_pct"] = bov.iloc[:, 0] / bov.Colombia * 100
bov.to_csv("tablas/t_bovinos.csv")
print(bov.round(1).to_string())
rk = b[b["Año"] == b["Año"].max()].groupby("Departamento")[tcol].sum().rank(ascending=False)
F["bovinos"] = bov.round(2).reset_index().to_dict("records")
F["bovinos_rank"] = int(rk[[k for k in rk.index if strip(k) == DEPU][0]])
bm = (
    b[(b["Departamento"].map(strip) == DEPU) & (b["Año"] == b["Año"].max())]
    .groupby("Municipio")[tcol]
    .sum()
    .sort_values(ascending=False)
)
bm.to_csv("tablas/t_bovinos_municipios.csv")
F["bovinos_munis"] = {k: int(v) for k, v in bm.head(5).items()}
fig, ax = new()
xx = bov.index.values
vv = bov.iloc[:, 0].values / 1e6
ax.bar(xx, vv, color=grad(vv), zorder=3, width=0.7)
for a, v in zip(xx, vv):
    ax.text(a, v + vv.max() * 0.015, es(v, 2), ha="center", fontsize=7.5, color=TOP)
ax.set_xticks(xx)
ax.set_ylabel("Cabezas de ganado bovino (millones)")
ax.set_ylim(0, vv.max() * 1.15)
save(fig, "c19_bovinos")
json.dump(F, open("facts.json", "w"), ensure_ascii=False, indent=1, default=float)
