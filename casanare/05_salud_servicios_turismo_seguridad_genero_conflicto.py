"""
Informe de coyuntura económica de Casanare 2023-2026.
Paso 5. Salud, servicios públicos, turismo, seguridad, género y conflicto armado.

Reúne los indicadores sociales de TerriData, los nacimientos de madres adolescentes del DANE, los
indicadores de turismo del MinCIT, los registros de violencia intrafamiliar y delitos sexuales de la
Policía Nacional y el Registro Único de Víctimas (UARIV), con el que dibuja el mapa municipal.

Entradas: Cuadros de nacimientos del DANE, reportes de la Policía Nacional, extracto del RUV, cartografía MGN
del DANE y .cache/td.pkl.
Salidas: Figuras c54 a c72, tablas de salud, servicios, turismo, violencia y víctimas, y facts.json actualizado.

Se ejecuta desde la carpeta del departamento:  python 05_salud_servicios_turismo_seguridad_genero_conflicto.py
"""
import json, os

from estilo import *  # paleta, utilidades de figuras y lectura de TerriData
from matplotlib.patches import Patch
from matplotlib.ticker import FuncFormatter
from rutas import archivo, archivos

F = json.load(open("facts.json"))


def last2(ind, y0=2015):
    xm, ym = ser(ind, DEP, y0)
    xc, yc = ser(ind, "Colombia", y0)
    return {
        "dep": {int(a): round(float(b), 2) for a, b in zip(xm, ym)},
        "col": {int(a): round(float(b), 2) for a, b in zip(xc, yc)},
    }


def safe_tdlines(key, *a, **k):
    try:
        tdlines(*a, **k)
        F["td"][key] = last2(a[0], k.get("y0", 2015))
    except Exception as e:
        print("SKIP", a[2], e)


F["td"] = {}
# ---------- Salud ----------
t = td()
af = {}
for k in [
    "Afiliados al régimen contributivo",
    "Afiliados al régimen subsidado",
    "Afiliados a regímenes especiales",
]:
    x_, y_ = ser(k, DEP, 2015)
    af[
        k.replace("Afiliados al régimen ", "")
        .replace("Afiliados al régimen subsidado", "Subsidiado")
        .replace("Afiliados a regímenes ", "")
        .capitalize()
    ] = pd.Series(y_, index=x_)
AF = pd.DataFrame(af).rename(columns={"Subsidado": "Subsidiado"})
AF.to_csv("tablas/t_afiliacion.csv")
print(AF.tail(4))
F["afiliacion"] = {c: {int(y): float(v) for y, v in AF[c].dropna().items()} for c in AF.columns}
if len(AF):
    fig, ax = new()
    x = AF.index.values
    bot = np.zeros(len(x))
    for c, cc in zip(AF.columns, [MH, SEC, TOP]):
        v = AF[c].fillna(0).values / 1000
        ax.bar(x, v, bottom=bot, color=cc, label=c, zorder=3, width=0.7)
        bot += v
    ax.set_xticks(x)
    ax.set_xticklabels([str(int(a)) for a in x], fontsize=8, rotation=45)
    ax.set_ylabel("Afiliados (miles de personas)")
    ax.set_ylim(0, bot.max() * 1.2)
    ax.legend(frameon=False, ncol=3, loc="upper left", fontsize=8)
    save(fig, "c54_afiliacion_salud")
safe_tdlines(
    "mort_inf",
    "Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)",
    "Mortalidad infantil (por 1.000 nacidos vivos)",
    "c55_mortalidad_infantil",
    y0=2017,
    ylim=(0, 22),
)
safe_tdlines(
    "mort_mat",
    "Razón de mortalidad materna a 42 días",
    "Mortalidad materna (por 100.000 nacidos vivos)",
    "c56_mortalidad_materna",
    fmt=1,
    y0=2015,
    ylim=(0, 165),
)
safe_tdlines(
    "desnut",
    "Mortalidad por desnutrición en menores de 5 años",
    "Mortalidad por desnutrición (por 100.000 menores de 5)",
    "c57_desnutricion",
    y0=2015,
    ylim=(0, 25),
)
# Nacimientos de madres adolescentes (DANE, estadísticas vitales)
bir = []
for y in [2024, 2025]:
    tb = pd.read_excel(archivo(f"nacimientos_dane_{y}.xlsx"), sheet_name="Cuadro7", header=None)
    r = tb[tb[2].astype(str).str.contains(DEP, case=False)].iloc[0]
    n = tb.iloc[9]
    bir.append(
        dict(
            anio=y,
            dep_total=r[4],
            dep_10_14=r[5],
            dep_15_19=r[6],
            nac_total=n[4],
            nac_10_14=n[5],
            nac_15_19=n[6],
        )
    )
b = pd.DataFrame(bir).apply(pd.to_numeric)
b["dep_pct"] = (b.dep_10_14 + b.dep_15_19) / b.dep_total * 100
b["nac_pct"] = (b.nac_10_14 + b.nac_15_19) / b.nac_total * 100
b.to_csv("tablas/t_nacimientos_adolescentes.csv", index=False)
print(b.round(1).to_string())
F["nacimientos"] = b.round(2).to_dict("records")
fig, ax = new()
x = np.arange(2)
ax.bar(x - 0.2, b.dep_pct, 0.4, color=MH, label=DEP, zorder=3)
ax.bar(x + 0.2, b.nac_pct, 0.4, color=SEC, label="Nacional", zorder=3)
for i in range(2):
    ax.text(
        i - 0.2, b.dep_pct[i] + 0.3, es(b.dep_pct[i]), ha="center", fontsize=LBL, color=TOP, fontweight="bold"
    )
    ax.text(i + 0.2, b.nac_pct[i] + 0.3, es(b.nac_pct[i]), ha="center", fontsize=LBL, color=TOP)
    ax.text(
        i - 0.2,
        b.dep_pct[i] / 2,
        f"{int(b.dep_10_14[i] + b.dep_15_19[i]):,}".replace(",", ".") + "\nnacimientos",
        ha="center",
        va="center",
        fontsize=7.5,
        color="white",
    )
ax.set_xticks(x)
ax.set_xticklabels(["2024", "2025pr"])
ax.set_ylabel("Nacimientos de madres de 10 a 19 años (%)")
ax.set_ylim(0, max(b.dep_pct.max(), b.nac_pct.max()) * 1.3)
ax.legend(frameon=False, loc="upper right", ncol=2)
save(fig, "c59_nacimientos_adolescentes")
# ---------- Servicios públicos y vivienda ----------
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
rows_ = []
for lab_, ind in items:
    xm, ym = ser(ind, DEP, 2015)
    xc, yc = ser(ind, "Colombia", 2015)
    if len(xm) == 0:
        continue
    yr = int(xm.max())
    vc = yc[list(xc).index(yr)] if yr in list(xc) else np.nan
    rows_.append(dict(servicio=lab_, anio=yr, dep=ym[-1], Colombia=vc))
sp = pd.DataFrame(rows_)
sp.to_csv("tablas/t_servicios_publicos.csv", index=False)
print(sp.round(1).to_string())
F["servicios"] = sp.round(2).to_dict("records")
sp = sp.iloc[::-1].reset_index(drop=True)
fig, ax = new()
hgrid(ax)
y = np.arange(len(sp))
for i, r in sp.iterrows():
    ax.plot([r.Colombia, r.dep], [i, i], color=SEC, lw=4, solid_capstyle="round", zorder=2)
ax.scatter(sp.Colombia, y, s=60, color="white", edgecolor=TOP, lw=1.4, zorder=3)
ax.scatter(
    sp.dep,
    y,
    s=85,
    color=[MH if m >= c else ACC for m, c in zip(sp.dep, sp.Colombia)],
    edgecolor=TOP,
    zorder=4,
)
for i, r in sp.iterrows():
    ax.text(
        np.nanmax([r.dep, r.Colombia]) + 2,
        i,
        es(r.dep),
        va="center",
        fontsize=7.5,
        color=TOP,
        fontweight="bold",
    )
from matplotlib.lines import Line2D

ax.set_yticks(y)
ax.set_yticklabels([f"{s} ({a})" for s, a in zip(sp.servicio, sp.anio)], fontsize=8)
ax.set_xlabel("Cobertura (%)")
ax.set_xlim(0, 112)
ax.legend(
    handles=[
        Line2D([0], [0], marker="o", ls="", mfc="white", mec=TOP, label="Colombia"),
        Line2D([0], [0], marker="o", ls="", mfc=MH, mec=TOP, label=DEP + ", igual o mejor"),
        Line2D([0], [0], marker="o", ls="", mfc=ACC, mec=TOP, label=DEP + ", por debajo"),
    ],
    frameon=False,
    loc="upper left",
    fontsize=8,
)
save(fig, "c60_servicios_publicos")
safe_tdlines(
    "deficit",
    "Porcentaje de hogares con déficit habitacional",
    "Hogares con déficit habitacional (%)",
    "c61_deficit_habitacional",
    y0=2018,
    ylim=(0, 50),
)
for k in ["Porcentaje de hogares con déficit cuantitativo", "Porcentaje de hogares con déficit cualitativo"]:
    try:
        F["td"][k] = last2(k, 2018)
    except Exception:
        pass
# ---------- Turismo (MinCIT) ----------
tur = pd.DataFrame(
    {
        "2024": [1628, 1775, 151873, 0],
        "2025": [410, 1851, 147107, 43],
        "ene-sep 2025": [410, 1293, 102858, 0],
        "ene-sep 2026": [4151, 1469, 115036, 0],
    },
    index=[
        "Área licenciada para alojamiento (m²)",
        "Visitantes extranjeros no residentes",
        "Pasajeros aéreos nacionales",
        "Pasajeros aéreos internacionales",
    ],
)
tur.to_csv("tablas/t_turismo.csv")
F["turismo"] = tur.to_dict()
F["turismo_part_visitantes"] = 0.04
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
x_, y_ = ser("Personas ocupadas en actividades asociadas a turismo", DEP, 2018)
if len(x_):
    fig, ax = new()
    ax.bar(x_, y_ / 1000, color=grad(y_), zorder=3, width=0.7)
    for a, b_ in zip(x_, y_ / 1000):
        ax.text(a, b_ + (y_.max() / 1000) * 0.015, es(b_), ha="center", fontsize=7.5, color=TOP)
    ax.set_xticks(x_)
    ax.set_ylabel("Ocupados en actividades de turismo (miles)")
    ax.set_ylim(0, y_.max() / 1000 * 1.18)
    save(fig, "c63_ocupados_turismo")
# ---------- Seguridad ----------
safe_tdlines(
    "homicidio",
    "Tasa de homicidio intencional por cada 100.000 habitantes",
    "Homicidios (por 100.000 habitantes)",
    "c64_homicidios",
    y0=2018,
    ylim=(0, 40),
)
safe_tdlines(
    "extorsion",
    "Tasa de extorsión por cada 100.000 habitantes",
    "Extorsión (por 100.000 habitantes)",
    "c65_extorsion",
    y0=2018,
    ylim=(0, 60),
)
labs = [
    "Violencia intrafamiliar",
    "Delitos sexuales",
    "Hurto a personas",
    "Extorsión",
    "Homicidio intencional",
]
inds = [
    "Tasa de violencia intrafamiliar por cada 100.000 habitantes",
    "Tasa de delitos sexuales por cada 100.000 habitantes",
    "Tasa de hurto a personas por cada 100.000 habitantes",
    "Tasa de extorsión por cada 100.000 habitantes",
    "Tasa de homicidio intencional por cada 100.000 habitantes",
]
vm, vc, ly, lb = [], [], [], []
for l_, i_ in zip(labs, inds):
    xm, ym = ser(i_, DEP)
    xc, yc = ser(i_, "Colombia")
    if len(xm) and len(xc):
        vm.append(ym[-1])
        vc.append(yc[list(xc).index(xm[-1])] if xm[-1] in list(xc) else yc[-1])
        ly.append(int(xm[-1]))
        lb.append(l_)
        F["td"][i_] = last2(i_, 2018)
fig, ax = new()
x = np.arange(len(lb))
ax.bar(x - 0.2, vm, 0.4, color=[ACC if a > b_ else MH for a, b_ in zip(vm, vc)], zorder=3)
ax.bar(x + 0.2, vc, 0.4, color=SEC, zorder=3)
for i, (a, b_) in enumerate(zip(vm, vc)):
    ax.text(i - 0.2, a + max(vm + vc) * 0.015, es(a), ha="center", fontsize=7, color=TOP, fontweight="bold")
    ax.text(i + 0.2, b_ + max(vm + vc) * 0.015, es(b_), ha="center", fontsize=7, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels([l.replace(" ", "\n", 1) for l in lb], fontsize=8)
ax.set_ylabel(f"Tasa por 100.000 habitantes ({max(ly)})")
ax.set_ylim(0, max(vm + vc) * 1.22)
ax.legend(
    handles=[
        Patch(fc=ACC, label=DEP + ", por encima del país"),
        Patch(fc=MH, label=DEP + ", por debajo"),
        Patch(fc=SEC, label="Colombia"),
    ],
    frameon=False,
    loc="upper right",
    fontsize=8,
)
save(fig, "c66_delitos_tasa")
# ---------- Género: Policía Nacional ----------
g_rows = []
for fn, k in [
    ("Reporte_Delito_Violencia_Intrafamiliar_Polic_a_Nacional.csv", "Violencia intrafamiliar"),
    ("Reporte__Delitos_sexuales_Polic_a_Nacional.csv", "Delitos sexuales"),
]:
    v = pd.read_csv(archivo(fn), dtype=str)
    v.columns = [c.upper().replace(" ", "_") for c in v.columns]
    v = v[v.DEPARTAMENTO.str.upper().str.strip() == DEP.upper()].copy()
    v["anio"] = pd.to_datetime(v.FECHA_HECHO, dayfirst=True, errors="coerce").dt.year
    v["CANTIDAD"] = pd.to_numeric(v.CANTIDAD, errors="coerce")
    p = v.pivot_table(index="anio", columns="GENERO", values="CANTIDAD", aggfunc="sum").fillna(0)
    lastm = pd.to_datetime(v.FECHA_HECHO, dayfirst=True, errors="coerce").max()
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
    F["policia_corte_" + k] = str(lastm.date())
gv = pd.DataFrame(g_rows)
gv["pct_mujeres"] = gv.mujeres / (gv.mujeres + gv.hombres) * 100
gv.to_csv("tablas/t_violencia_genero.csv", index=False)
print(gv[gv.anio >= 2022].round(1).to_string())
F["violencia_genero"] = gv.round(2).to_dict("records")


def stack(dl, name):
    q = gv[(gv.delito == dl) & (gv.anio >= 2019)]
    xx = q.anio.astype(str).tolist()
    xx[-1] = xx[-1] + "*"
    fig, ax = new()
    tot_ = (q.mujeres + q.hombres).max()
    ax.bar(xx, q.mujeres, color=HI, label="Mujeres", zorder=3, width=0.7)
    ax.bar(xx, q.hombres, bottom=q.mujeres, color=SEC, label="Hombres", zorder=3, width=0.7)
    for i, (m_, h_, p_) in enumerate(zip(q.mujeres, q.hombres, q.pct_mujeres)):
        ax.text(
            i, m_ / 2, f"{p_:.0f}%", ha="center", va="center", fontsize=7.5, color="white", fontweight="bold"
        )
        ax.text(
            i,
            m_ + h_ + tot_ * 0.015,
            f"{int(m_ + h_):,}".replace(",", "."),
            ha="center",
            fontsize=LBL,
            color=TOP,
        )
    ax.patches[len(xx) - 1].set_edgecolor(ACC)
    ax.patches[len(xx) - 1].set_linewidth(2)
    ax.set_ylabel("Casos denunciados")
    ax.set_ylim(0, tot_ * 1.2)
    ax.legend(frameon=False, loc="upper left", ncol=2)
    save(fig, name)


stack("Violencia intrafamiliar", "c67_violencia_intrafamiliar")
stack("Delitos sexuales", "c68_delitos_sexuales")
safe_tdlines(
    "hom_mujeres",
    "Tasa de homicidio intencional en mujeres por cada 100.000 habitantes",
    "Homicidio de mujeres (por 100.000)",
    "c69_homicidio_mujeres",
    y0=2015,
    ylim=(0, 10),
)
# ---------- Conflicto armado: RUV (UARIV) ----------
import geopandas as gpd

vic = pd.read_csv(
    archivo("victimas_casanare_agregado_9qih-4vkc.csv"), encoding="utf-8", encoding_errors="replace"
)
FIX = {
    "ci\ufffdn": "ción",
    "Ni\ufffdos": "Niños",
    "Ni\ufffdas": "Niñas",
    "f\ufffdsica": "física",
    "P\ufffdrdida": "Pérdida",
    "Abandono o Despojo Forzado de Tierras": "Abandono o despojo forzado de tierras",
    "Ind\ufffdgena": "Indígena",
    "Afrocolombiano": "Afrocolombiano",
    "Gitano": "Gitano",
    "Ra\ufffdzal": "Raizal",
    "a\ufffdos": "años",
    "\ufffdtnico": "étnico",
}


def fx(x):
    x = str(x)
    for k, v in FIX.items():
        x = x.replace(k, v)
    return x.replace("\ufffd", "")


for c in ["hecho", "sexo", "etnia", "ciclo_vital"]:
    vic[c] = vic[c].map(fx)
NOMS = {
    "Mani": "Maní",
    "Orocue": "Orocué",
    "Tamara": "Támara",
    "Chameza": "Chámeza",
    "Sacama": "Sácama",
    "Nunchia": "Nunchía",
    "Paz De Ariporo": "Paz de Ariporo",
    "San Luis De Palenque": "San Luis de Palenque",
    "Pore": "Pore",
}
vic["ciudad_municipio"] = vic.ciudad_municipio.map(lambda x: NOMS.get(fx(x).strip(), fx(x).strip()))
for c in ["per_ocu", "per_ubic", "per_decla", "eventos"]:
    vic[c] = pd.to_numeric(vic[c], errors="coerce")
fc = pd.to_datetime(vic.fecha_corte, dayfirst=True, errors="coerce")
lastc = fc.max()
last = vic[fc == lastc]
F["ruv_corte"] = str(lastc.date())
dh = last.groupby("hecho")[["per_ocu", "eventos"]].sum().sort_values("per_ocu", ascending=False).reset_index()
dh.to_csv("tablas/t_victimas_hecho.csv", index=False)
print(dh.head(10).to_string())
F["victimas_hecho"] = {h: int(v) for h, v in zip(dh.hecho, dh.per_ocu)}
F["victimas_sexo"] = {k: int(v) for k, v in last.groupby("sexo").per_ocu.sum().items()}
F["victimas_ciclo"] = {k: int(v) for k, v in last.groupby("ciclo_vital").per_ocu.sum().items()}
F["victimas_etnia"] = {k: int(v) for k, v in last.groupby("etnia").per_ocu.sum().items()}
F["victimas_ubic_total"] = int(last.per_ubic.sum())
F["victimas_ocu_total"] = int(last.per_ocu.sum())
F["victimas_sa"] = int(pd.to_numeric(last.per_sa, errors="coerce").sum())
short_h = {
    "Acto terrorista / Atentados / Combates / Enfrentamientos / Hostigamientos": "Actos terroristas y combates",
    "Perdida de Bienes Muebles o Inmuebles": "Pérdida de bienes",
}


def nmh(h_):
    if h_.startswith("Delitos contra la libertad"):
        return "Delitos sexuales"
    if h_.startswith("Minas"):
        return "Minas antipersonal"
    if h_.startswith("Vincula"):
        return "Reclutamiento de menores"
    return short_h.get(h_, h_)


hh = dh[~dh.hecho.str.startswith("Sin info")].head(9).iloc[::-1]
fig, ax = new()
hgrid(ax)
y = np.arange(len(hh))
ax.barh(y, hh.per_ocu, color=grad(np.log10(hh.per_ocu.clip(lower=1))), zorder=3, height=0.7)
ax.set_xscale("log")
for i, v in enumerate(hh.per_ocu):
    ax.text(v * 1.12, i, f"{int(v):,}".replace(",", "."), va="center", fontsize=LBL, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels([nmh(h) for h in hh.hecho], fontsize=8.5)
ax.set_xlabel("Personas (escala logarítmica)")
ax.set_xlim(hh.per_ocu.min() * 0.5, hh.per_ocu.max() * 4)
ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{int(v):,}".replace(",", ".")))
save(fig, "c70_victimas_hecho")
mv = (
    last.groupby("cod_ciudad_muni")
    .agg(registros=("per_ocu", "sum"), nombre=("ciudad_municipio", "first"))
    .reset_index()
)
mv["cod"] = mv.cod_ciudad_muni.astype(str).str.zfill(5)
mv = mv[mv.cod.str.startswith("85")]
mv.sort_values("registros", ascending=False).to_csv("tablas/t_victimas_municipio.csv", index=False)
F["victimas_munis"] = {
    r.nombre: int(r.registros) for r in mv.sort_values("registros", ascending=False).itertuples()
}
gdf = gpd.read_file(archivo("MGN_ADM_MPIO_GRAFICO.shp"))
gm = gdf[gdf.dpto_ccdgo == "85"].merge(mv, left_on="mpio_cdpmp", right_on="cod", how="left")
qs = np.nanpercentile(gm.registros, [0, 25, 50, 75, 90, 100])
bins = sorted(set([0] + [round(v, -2) for v in qs[1:-1]] + [gm.registros.max() + 1]))
cols = [SEC, MID, MH, HI, TOP][: len(bins) - 1]
fig, ax = plt.subplots(figsize=FS)
gm["cls"] = pd.cut(gm.registros, bins, labels=False, include_lowest=True)
for k_, c_ in enumerate(cols):
    gm[gm.cls == k_].plot(ax=ax, color=c_, edgecolor="white", lw=0.5)
for _, r in gm.sort_values("registros", ascending=False).head(5).iterrows():
    pt = r.geometry.representative_point()
    ax.annotate(
        NOMS.get(r.mpio_cnmbr.title(), r.mpio_cnmbr.title()),
        (pt.x, pt.y),
        fontsize=7.5,
        ha="center",
        color="white" if r.cls >= 2 else TOP,
        fontweight="bold",
    )
hs = [
    Patch(fc=c_, ec="none", label=f"{es(bins[k_], 0)} a {es(bins[k_ + 1] - 1, 0)}")
    for k_, c_ in enumerate(cols)
]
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
fig.set_layout_engine("none")
save(fig, "c71_mapa_victimas")
t10 = mv.sort_values("registros", ascending=False).head(10).iloc[::-1]
bars_h(
    list(t10.nombre),
    list(t10.registros / 1000),
    "Registros de víctimas por ocurrencia (miles)",
    "c72_victimas_municipios",
    fmt=1,
)
paz = (
    t[(t.terr == DEP) & (t["Dimensión"] == "Paz y víctimas")]
    .dropna(subset=["valor"])
    .pivot_table(index="Indicador", columns="anio", values="valor", aggfunc="last")
)
paz.round(1).to_csv("tablas/t_paz.csv")
print(paz.loc[:, [c for c in paz.columns if c >= 2018]].round(0).to_string())
F["paz"] = {k: {int(y): float(v) for y, v in paz.loc[k].dropna().items() if y >= 2010} for k in paz.index}
json.dump(F, open("facts.json", "w"), ensure_ascii=False, indent=1, default=float)
