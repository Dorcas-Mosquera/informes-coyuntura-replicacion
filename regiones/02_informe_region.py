"""
Informes regionales de coyuntura económica 2023-2026.
Paso 2. Figuras, tablas y texto del informe de una región natural.

Usa el panel del paso 1 para dibujar las figuras que comparan los departamentos de la región entre
sí y con el total nacional, arma las tablas y redacta los capítulos del informe a partir de las
cifras, de modo que cada número del texto proviene directamente de los datos. En la región Insular,
que tiene un solo departamento, las comparaciones se hacen entre las seis regiones del país.

Uso:  python 02_informe_region.py Caribe
Salidas: <region>/figuras/, <region>/documento/capitulo1.js a capitulo5.js y tablas_apa.json.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

import estilo as E
from estilo import ACC, BG, HI, MH, MID, SEC, TOP, es, grad, hgrid, new, plt

REGION = sys.argv[1]
SLUG = {"Caribe": "caribe", "Andina": "andina", "Pacífica": "pacifica", "Orinoquía": "orinoquia",
        "Amazonía": "amazonia", "Insular": "insular"}[REGION]
D = json.load(open("datos_regiones.json"))
DEPS = D["regiones"][REGION]
P = pd.read_csv("tablas/panel_departamentos.csv", index_col=0)
R = pd.read_csv("tablas/panel_regiones.csv", index_col=0)
CRR = pd.read_csv("tablas/series_crecimiento_regiones.csv", index_col=0)
UA = D["ultimo_anio_pib"]
AN = D["anio_indicador"]
OUT = os.path.join(SLUG, "figuras")
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(SLUG, "documento"), exist_ok=True)
E.OUT = OUT
UNO = len(DEPS) == 1
NOMBRE_REG = {"Caribe": "la región Caribe", "Andina": "la región Andina", "Pacífica": "la región Pacífica",
              "Orinoquía": "la Orinoquía", "Amazonía": "la Amazonía", "Insular": "la región Insular"}[REGION]
Nreg = NOMBRE_REG[0].upper() + NOMBRE_REG[1:]
reg = R.loc[REGION]
col = R.loc["Colombia"]
pc = P.loc["Colombia"]


def unidades():
    """Filas que se comparan en las figuras: departamentos de la región, o las seis regiones si hay uno solo."""
    if UNO:
        return R.drop(index="Colombia"), REGION
    return P.loc[DEPS], None


def fig_barras(serie, nacional, etiqueta, nombre, fmt=1, orden=True, invertir=False):
    """Barras horizontales por departamento (o región) con una línea en el valor nacional."""
    s = serie.dropna()
    s = s.sort_values(ascending=not invertir) if orden else s
    fig, ax = new((6.5, max(2.6, 0.42 * len(s) + 1.2)))
    hgrid(ax)
    y = np.arange(len(s))
    cols = grad(s.values) if len(s) > 1 else [MH]
    if UNO:
        cols = [ACC if i == REGION else c for i, c in zip(s.index, cols)]
    ax.barh(y, s.values, color=cols, height=0.7, zorder=3)
    for i, v in enumerate(s.values):
        ax.text(v + max(abs(s.max()), 1e-9) * 0.01, i, es(v, fmt), va="center", fontsize=8, color=TOP)
    if nacional is not None and not np.isnan(nacional):
        ax.axvline(nacional, color=ACC if not UNO else HI, lw=1.4, ls="--", zorder=4)
        ax.text(nacional, len(s) - 0.4, f"Colombia {es(nacional, fmt)}", fontsize=7.5, color=TOP, ha="left", va="bottom")
    ax.set_yticks(y)
    ax.set_yticklabels(s.index, fontsize=8.5)
    ax.set_xlabel(etiqueta)
    hi = max(s.max(), nacional if nacional is not None and not np.isnan(nacional) else 0)
    ax.set_xlim(min(0, s.min() * 1.15), hi * 1.18)
    E.save(fig, nombre)


U, _ = unidades()
FIG = []   # figuras dibujadas
# r01 participación de los departamentos en el PIB regional (o de las regiones en el PIB nacional)
if UNO:
    sh = R.drop(index="Colombia")["part_pib"]
    fig_barras(sh, None, f"Participación en el PIB nacional, {UA} (%)", "r01_participacion_pib")
else:
    sh = P.loc[DEPS, "pib_" + UA] / P.loc[DEPS, "pib_" + UA].sum() * 100
    fig_barras(sh, None, f"Participación en el PIB de la región, {UA} (%)", "r01_participacion_pib")
FIG.append("r01")
# r02 crecimiento real de la región y de Colombia
yrs = [c for c in CRR.columns if c >= "2016"]
fig, ax = new()
x = np.arange(len(yrs))
vr = CRR.loc[REGION, yrs].values
vc = CRR.loc["Colombia", yrs].values
ax.bar(x - 0.2, vr, 0.4, color=[MH if v >= 0 else ACC for v in vr], label=REGION, zorder=3)
ax.bar(x + 0.2, vc, 0.4, color=SEC, label="Colombia", zorder=3)
ax.axhline(0, color=HI, lw=0.8)
for i, v in enumerate(vr):
    ax.text(i - 0.2, v + (0.3 if v >= 0 else -0.9), es(v), ha="center", va="bottom" if v >= 0 else "top", fontsize=7, color=TOP)
ax.set_xticks(x)
ax.set_xticklabels(yrs, fontsize=8)
ax.set_ylabel("Crecimiento real anual (%)")
ax.legend(frameon=False, loc="lower left")
E.save(fig, "r02_crecimiento")
FIG.append("r02")
# r03 PIB per cápita
pcs = (R.drop(index="Colombia")["pib_pc"] if UNO else P.loc[DEPS, "pib_pc_" + UA]) / 1e6
fig_barras(pcs, col.pib_pc / 1e6, f"PIB por habitante, {UA} (millones de pesos)", "r03_pib_percapita")
# r04 estructura del valor agregado: región frente a Colombia
vac = [c for c in R.columns if c.startswith("va_")]
er = (reg[vac] / reg[vac].sum() * 100).rename(lambda c: c[3:])
en = (col[vac] / col[vac].sum() * 100).rename(lambda c: c[3:])
er = er.sort_values()
fig, ax = new((6.5, 4.8))
hgrid(ax)
y = np.arange(len(er))
ax.barh(y + 0.2, er.values, 0.38, color=MH, label=REGION, zorder=3)
ax.barh(y - 0.2, en[er.index].values, 0.38, color=SEC, label="Colombia", zorder=3)
for i, v in enumerate(er.values):
    ax.text(v + 0.3, i + 0.2, es(v), va="center", fontsize=7.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(er.index, fontsize=8)
ax.set_xlabel(f"Participación en el valor agregado, {UA} (%)")
ax.legend(frameon=False, loc="lower right")
E.save(fig, "r04_estructura_va")
# r05 población
pob = (R.drop(index="Colombia")["poblacion"] if UNO else P.loc[DEPS, "poblacion"]) / 1e3
fig_barras(pob, None, f"Población {AN['poblacion']} (miles de personas)", "r05_poblacion", fmt=0)
# Indicadores sociales y de seguridad por departamento
SOC = [("ipm", f"Pobreza multidimensional, {AN['ipm']} (%)", "r06_ipm", 1),
       ("formalidad", f"Tasa de formalidad laboral, {AN['formalidad']} (%)", "r07_formalidad", 1),
       ("cob_neta", f"Cobertura neta total en educación, {AN['cob_neta']} (%)", "r08_cobertura_neta", 1),
       ("cob_media", f"Cobertura neta en educación media, {AN['cob_media']} (%)", "r09_cobertura_media", 1),
       ("mort_inf", f"Mortalidad infantil por 1.000 nacidos vivos, {AN['mort_inf']}", "r10_mortalidad_infantil", 1),
       ("energia", f"Cobertura de energía eléctrica, {AN['energia']} (%)", "r11_energia", 1),
       ("acueducto", f"Cobertura de acueducto, {AN['acueducto']} (%)", "r12_acueducto", 1),
       ("deficit", f"Hogares con déficit habitacional, {AN['deficit']} (%)", "r13_deficit", 1),
       ("homicidio", f"Homicidios por 100.000 habitantes, {AN['homicidio']}", "r14_homicidio", 1),
       ("vif", f"Violencia intrafamiliar por 100.000 habitantes, {AN['vif']}", "r15_vif", 1),
       ("del_sex", f"Delitos sexuales por 100.000 habitantes, {AN['del_sex']}", "r16_delitos_sexuales", 1),
       ("idc_puntaje", "Puntaje en el IDC 2026 (0 a 10)", "r17_idc", 2),
       ("idf", f"Índice de desempeño fiscal de la gobernación, {AN['idf']}", "r18_idf", 1)]
NAC = {k: col.get(k, np.nan) for k, *_ in SOC}
NAC["idc_puntaje"] = 5.07
for k, lab, nombre, fmt in SOC:
    s = R.drop(index="Colombia")[k] if UNO else P.loc[DEPS, k]
    if s.notna().sum():
        fig_barras(s, NAC[k], lab, nombre, fmt=fmt)
# r19 víctimas por departamento (registros por ocurrencia)
vs = (R.drop(index="Colombia")["victimas_ocu"] if UNO else P.loc[DEPS, "victimas_ocu"]) / 1e3
fig_barras(vs, None, "Registros de víctimas por ocurrencia (miles)", "r19_victimas", fmt=1)
# r20 víctimas por hecho en la región
vh = pd.Series(D["vic_hecho_region"][REGION]).sort_values(ascending=False)
NMH = {"Acto terrorista / Atentados / Combates / Enfrentamientos / Hostigamientos": "Actos terroristas y combates",
       "Perdida de Bienes Muebles o Inmuebles": "Pérdida de bienes",
       "Delitos contra la libertad y la integridad sexual en desarrollo del conflicto armado": "Delitos sexuales",
       "Vinculación de Niños Niñas y Adolescentes a Actividades Relacionadas con grupos armados": "Reclutamiento de menores",
       "Minas Antipersonal, Munición sin Explotar y Artefacto Explosivo improvisado": "Minas y artefactos explosivos",
       "Abandono o despojo forzado de tierras": "Despojo de tierras", "Lesiones Personales Fisicas": "Lesiones físicas",
       "Lesiones Personales Psicologicas": "Lesiones psicológicas", "Sin informacion": "Sin información"}
vh = vh[vh.index != "Sin informacion"].head(8)
vh.index = [NMH.get(i, i) for i in vh.index]
fig, ax = new((6.5, 3.8))
hgrid(ax)
y = np.arange(len(vh))[::-1]
ax.barh(y, vh.values, color=grad(vh.values), height=0.7, zorder=3)
ax.set_xscale("log")
for i, v in zip(y, vh.values):
    ax.text(v * 1.08, i, es(v, 0), va="center", fontsize=8, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(vh.index, fontsize=8.5)
ax.set_xlabel("Personas (escala logarítmica)")
ax.set_xlim(max(vh.min() * 0.5, 1), vh.max() * 5)
ax.xaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{int(v):,}".replace(",", ".")))
E.save(fig, "r20_victimas_hecho")
# r21 producción de crudo (solo si la región produce)
cr = P.loc[DEPS, "crudo_2025"].fillna(0)
cr = cr[cr >= 100]   # se omiten los departamentos con producción marginal o nula
HAY_CRUDO = len(cr) > 0
if HAY_CRUDO:
    fig_barras(cr / 1e3, None, "Producción de crudo 2025 (miles de barriles por día)", "r21_crudo", fmt=1)

# ---------- Tablas ----------
T = {}


def add(k, header, rows):
    T[k] = {"header": header, "rows": rows}


if UNO:
    filas = R.drop(index="Colombia")
    add("deptos", ["Región", f"Población {AN['poblacion']} (miles)", f"PIB {UA} (miles de millones)", "Part. PIB (%)",
                   "PIB por habitante (millones)", f"Crec. real 2019-{UA} (%)"],
        [[r, es(f.poblacion / 1e3, 0), es(f["pib_" + UA], 0), es(f.part_pib), es(f.pib_pc / 1e6), es(f["crec_2019_" + UA])]
         for r, f in filas.iterrows()] +
        [["Colombia", es(col.poblacion / 1e3, 0), es(col["pib_" + UA], 0), "100,0", es(col.pib_pc / 1e6), es(col["crec_2019_" + UA])]])
else:
    tot = P.loc[DEPS, "pib_" + UA].sum()
    add("deptos", ["Departamento", f"Población {AN['poblacion']} (miles)", f"PIB {UA} (miles de millones)", "Part. en la región (%)",
                   "PIB por habitante (millones)", f"Crec. real {UA} (%)"],
        [[d, es(P.loc[d, "poblacion"] / 1e3, 0), es(P.loc[d, "pib_" + UA], 0), es(P.loc[d, "pib_" + UA] / tot * 100),
          es(P.loc[d, "pib_pc_" + UA] / 1e6), es(P.loc[d, "crec_" + UA])] for d in P.loc[DEPS].sort_values("pib_" + UA, ascending=False).index] +
        [[REGION, es(reg.poblacion / 1e3, 0), es(reg["pib_" + UA], 0), "100,0", es(reg.pib_pc / 1e6), es(CRR.loc[REGION, UA])],
         ["Colombia", es(col.poblacion / 1e3, 0), es(col["pib_" + UA], 0), "", es(col.pib_pc / 1e6), es(CRR.loc["Colombia", UA])]])


def tabla_ind(k, cols, titulos):
    filas = R.drop(index="Colombia") if UNO else P.loc[DEPS]
    rows = [[i] + [es(f[c]) if pd.notna(f[c]) else "n.d." for c in cols] for i, f in filas.iterrows()]
    if not UNO:
        rows.append([REGION] + [es(reg[c]) if pd.notna(reg[c]) else "n.d." for c in cols])
    rows.append(["Colombia"] + [es(NAC.get(c, col.get(c))) if pd.notna(NAC.get(c, col.get(c))) else "n.d." for c in cols])
    add(k, [("Región" if UNO else "Departamento")] + titulos, rows)


tabla_ind("social", ["ipm", "formalidad", "cob_neta", "cob_media", "mort_inf"],
          [f"IPM {AN['ipm']} (%)", f"Formalidad {AN['formalidad']} (%)", f"Cob. neta {AN['cob_neta']} (%)",
           f"Cob. media {AN['cob_media']} (%)", f"Mort. infantil {AN['mort_inf']}"])
tabla_ind("vivienda", ["energia", "acueducto", "alcantarillado", "internet", "deficit"],
          [f"Energía {AN['energia']} (%)", f"Acueducto {AN['acueducto']} (%)", f"Alcantarillado {AN['alcantarillado']} (%)",
           f"Internet fijo {AN['internet']}", f"Déficit habitacional {AN['deficit']} (%)"])
tabla_ind("seguridad", ["homicidio", "hom_mujeres", "vif", "del_sex", "extorsion"],
          [f"Homicidio {AN['homicidio']}", f"Homicidio de mujeres {AN['hom_mujeres']}", f"Violencia intrafamiliar {AN['vif']}",
           f"Delitos sexuales {AN['del_sex']}", f"Extorsión {AN['extorsion']}"])
json.dump(T, open(os.path.join(SLUG, "documento", "tablas_apa.json"), "w"), ensure_ascii=False, indent=1)

# ---------- Cifras para el texto ----------
def mx(k, dat=None):
    s = (R.drop(index="Colombia")[k] if UNO else P.loc[DEPS, k]).dropna()
    return s.idxmax(), s.max(), s.idxmin(), s.min()


C = dict(region=REGION, deps=DEPS, uno=UNO, hay_crudo=bool(HAY_CRUDO), ua=UA, an=AN,
         reg=reg.to_dict(), col=col.to_dict(), nac=NAC, crec=CRR.loc[REGION].to_dict(), crec_col=CRR.loc["Colombia"].to_dict(),
         est_reg=er.to_dict(), est_col=en.to_dict(), vic_hecho=pd.Series(D["vic_hecho_region"][REGION]).to_dict(),
         vic_sexo=D["vic_sexo_region"][REGION], crudo=cr.to_dict(), part_deps=sh.to_dict(), pib_pc_deps=pcs.to_dict())
for k in ["ipm", "formalidad", "cob_neta", "cob_media", "mort_inf", "energia", "acueducto", "deficit", "homicidio", "vif",
          "del_sex", "idc_puntaje", "idf", "victimas_ocu", "poblacion", "hom_mujeres", "alcantarillado", "internet", "extorsion"]:
    try:
        C["mx_" + k] = mx(k)
    except Exception:
        pass
if not UNO:
    C["pob_deps"] = P.loc[DEPS, "poblacion"].to_dict()
    C["vic_deps"] = P.loc[DEPS, "victimas_ocu"].to_dict()
    C["idc_pos"] = P.loc[DEPS, "idc_posicion"].to_dict()
    C["crec_deps"] = P.loc[DEPS, "crec_" + UA].to_dict()
json.dump(C, open(os.path.join(SLUG, "cifras.json"), "w"), ensure_ascii=False, indent=1, default=float)
print("figuras:", sorted(os.listdir(OUT)))
