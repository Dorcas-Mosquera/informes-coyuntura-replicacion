"""
Informes regionales de coyuntura económica 2023-2026.
Paso 6. Informe comparativo de las seis regiones naturales de Colombia.

Dibuja las figuras que comparan las regiones entre sí y con el total nacional, arma las tablas y
redacta los capítulos a partir del panel regional del paso 1.
Uso:  python 06_comparativo.py
Salidas: comparativo/figuras/, comparativo/documento/capitulo1.js a capitulo5.js, tablas_apa.json y cifras.json
"""
import json
import os
import importlib.util

import numpy as np
import pandas as pd

import estilo as E
from estilo import ACC, HI, MH, SEC, TOP, es, grad, hgrid, new, plt

SLUG = "comparativo"
OUT = os.path.join(SLUG, "figuras")
os.makedirs(OUT, exist_ok=True)
os.makedirs(os.path.join(SLUG, "documento"), exist_ok=True)
E.OUT = OUT
D = json.load(open("datos_regiones.json"))
R = pd.read_csv("tablas/panel_regiones.csv", index_col=0)
PART = pd.read_csv("tablas/series_participacion_regiones.csv", index_col=0)
CRR = pd.read_csv("tablas/series_crecimiento_regiones.csv", index_col=0)
UA, AN = D["ultimo_anio_pib"], D["anio_indicador"]
REG = ["Caribe", "Andina", "Pacífica", "Orinoquía", "Amazonía", "Insular"]
RR, col = R.loc[REG], R.loc["Colombia"]
# un color fijo por región, el mismo en todas las figuras
CREG = dict(zip(REG, ["#00c2c7", "#00304a", "#0086ad", "#005582", "#97ebdb", "#ff8a7a"]))
NOMBRE = {"Caribe": "la región Caribe", "Andina": "la región Andina", "Pacífica": "la región Pacífica",
          "Orinoquía": "la Orinoquía", "Amazonía": "la Amazonía", "Insular": "la región Insular"}

# Las funciones de redacción se toman del paso 3 para que las reglas de estilo sean idénticas
spec = importlib.util.spec_from_file_location("t3", "03_texto_region.py")
src = open("03_texto_region.py").read()
ini = src.index("def es(v, d=1):")
fin = src.index("SRC_DANE")
ns = {}
exec(src[ini:fin].replace("CONTEXTO[REGION]", "''"), ns)
js, ep, act = ns["js"], ns["ep"], ns["act"]


def fig_reg(k, lab, nombre, fmt=1, nac=None):
    s = RR[k].dropna().sort_values()
    fig, ax = new((6.5, 3.4))
    hgrid(ax)
    y = np.arange(len(s))
    ax.barh(y, s.values, color=[CREG[i] for i in s.index], height=0.68, zorder=3,
            edgecolor=[TOP if i == "Amazonía" else "none" for i in s.index], linewidth=0.6)
    for i, v in enumerate(s.values):
        ax.text(v + abs(s.max()) * 0.01, i, es(v, fmt), va="center", fontsize=8, color=TOP)
    nac = col.get(k) if nac is None else nac
    if nac is not None and not pd.isna(nac):
        ax.axvline(nac, color=HI, lw=1.3, ls="--", zorder=4)
        ax.text(nac, len(s) - 0.4, f"Colombia {es(nac, fmt)}", fontsize=7.5, color=TOP, va="bottom")
    ax.set_yticks(y)
    ax.set_yticklabels(s.index, fontsize=8.5)
    ax.set_xlabel(lab)
    ax.set_xlim(0, max(s.max(), nac if nac is not None and not pd.isna(nac) else 0) * 1.18)
    E.save(fig, nombre)


def rank(k, alto=True):
    s = RR[k].dropna().sort_values(ascending=not alto)
    return list(s.items())


# c01 población frente a PIB
fig, ax = new((6.5, 3.4))
hgrid(ax)
y = np.arange(len(REG))[::-1]
ax.barh(y + 0.19, RR.part_pob, 0.36, color=SEC, label="Población", zorder=3)
ax.barh(y - 0.19, RR.part_pib, 0.36, color="#005582", label=f"PIB {UA}", zorder=3)
for yi, a, b in zip(y, RR.part_pob, RR.part_pib):
    ax.text(a + 0.6, yi + 0.19, ep(a), va="center", fontsize=7.5, color=TOP)
    ax.text(b + 0.6, yi - 0.19, ep(b), va="center", fontsize=7.5, color=TOP)
ax.set_yticks(y)
ax.set_yticklabels(REG, fontsize=8.5)
ax.set_xlabel("Participación en el total nacional (%)")
ax.set_xlim(0, 75)
ax.legend(frameon=False, loc="lower right")
E.save(fig, "c01_poblacion_pib")
# c02 evolución de la participación en el PIB (sin la región Andina, que va en el texto)
fig, ax = new((6.5, 3.6))
yrs = list(PART.columns)
for r in REG:
    if r == "Andina":
        continue
    ax.plot(range(len(yrs)), PART.loc[r, yrs], color=CREG[r], lw=1.8, marker="o", ms=2.5, label=r)
    off = {"Caribe": 1.12, "Pacífica": 0.88}.get(r, 1.0)
    ax.text(len(yrs) - 0.6, PART.loc[r, yrs[-1]] * off, r, fontsize=7.5, color=TOP, va="center")
ax.set_xticks(range(0, len(yrs), 2))
ax.set_xticklabels(yrs[::2], fontsize=7.5)
ax.set_ylabel("Participación en el PIB nacional (%)")
ax.set_xlim(-0.5, len(yrs) + 1.5)
ax.set_yscale("log")
ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: es(v, 1 if v < 10 else 0)))
ax.set_yticks([0.1, 0.5, 1, 2, 5, 10, 15])
E.save(fig, "c02_participacion_series")
# c03 crecimiento acumulado 2019-último año
fig_reg("crec_2019_" + UA, f"Crecimiento real acumulado del PIB 2019-{UA} (%)", "c03_crecimiento_acumulado")
# c04 PIB por habitante
RR = RR.assign(pib_pc_m=RR.pib_pc / 1e6)
col["pib_pc_m"] = col.pib_pc / 1e6
fig_reg("pib_pc_m", f"PIB por habitante, {UA} (millones de pesos)", "c04_pib_percapita")
# c05 estructura del valor agregado por región (mapa de calor con valores)
vac = [c for c in R.columns if c.startswith("va_")]
EST = R.loc[REG + ["Colombia"], vac].div(R.loc[REG + ["Colombia"], vac].sum(axis=1), axis=0) * 100
EST.columns = [c[3:] for c in vac]
EST = EST[EST.loc["Colombia"].sort_values(ascending=False).index]
fig, ax = new((6.8, 5.0))
im = ax.imshow(EST.T.values, cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list(
    "p", ["#daf8e3", "#97ebdb", "#00c2c7", "#0086ad", "#005582", "#00304a"]), aspect="auto", vmin=0, vmax=40)
for i in range(EST.shape[1]):
    for j in range(EST.shape[0]):
        v = EST.iloc[j, i]
        ax.text(j, i, es(v), ha="center", va="center", fontsize=7, color="white" if v > 18 else TOP)
ax.set_xticks(range(EST.shape[0]))
ax.set_xticklabels(EST.index, fontsize=8, rotation=0)
ax.set_yticks(range(EST.shape[1]))
ax.set_yticklabels(EST.columns, fontsize=7.5)
for s_ in ax.spines.values():
    s_.set_visible(False)
ax.tick_params(length=0)
cb = fig.colorbar(im, ax=ax, fraction=0.035, pad=0.02)
cb.set_label("Participación en el valor agregado (%)", fontsize=7.5)
cb.ax.tick_params(labelsize=7)
E.save(fig, "c05_estructura_va")
# c06 PIB por habitante frente a pobreza multidimensional
fig, ax = new((6.5, 4.0))
hgrid(ax)
for r in REG:
    ax.scatter(RR.loc[r, "pib_pc_m"], RR.loc[r, "ipm"], s=max(RR.loc[r, "part_pob"] * 18, 30), color=CREG[r],
               edgecolor=TOP, lw=0.6, zorder=3)
    ax.annotate(r, (RR.loc[r, "pib_pc_m"], RR.loc[r, "ipm"]), xytext=(14, 10) if r == "Andina" else (8, 4), textcoords="offset points", fontsize=8, color=TOP)
ax.scatter(col.pib_pc_m, col.ipm, marker="D", s=40, color="white", edgecolor=TOP, zorder=4)
ax.annotate("Colombia", (col.pib_pc_m, col.ipm), xytext=(8, -10), textcoords="offset points", fontsize=8, color=TOP)
ax.set_xlabel(f"PIB por habitante, {UA} (millones de pesos)")
ax.set_ylabel(f"Pobreza multidimensional, {AN['ipm']} (%)")
ax.set_xlim(10, 50)
ax.set_ylim(0, 22)
E.save(fig, "c06_pib_ipm")
IND = [("ipm", f"Pobreza multidimensional, {AN['ipm']} (%)", "c07_ipm", 1, None),
       ("formalidad", f"Tasa de formalidad laboral, {AN['formalidad']} (%)", "c08_formalidad", 1, None),
       ("cob_media", f"Cobertura neta en educación media, {AN['cob_media']} (%)", "c09_cobertura_media", 1, None),
       ("mort_inf", f"Mortalidad infantil por 1.000 nacidos vivos, {AN['mort_inf']}", "c10_mortalidad_infantil", 1, None),
       ("acueducto", f"Cobertura de acueducto, {AN['acueducto']} (%)", "c11_acueducto", 1, None),
       ("alcantarillado", f"Cobertura de alcantarillado, {AN['alcantarillado']} (%)", "c12_alcantarillado", 1, None),
       ("internet", f"Accesos a internet fijo por cada 100 habitantes, {AN['internet']}", "c13_internet", 1, None),
       ("deficit", f"Hogares con déficit habitacional, {AN['deficit']} (%)", "c14_deficit", 1, None),
       ("homicidio", f"Homicidios por 100.000 habitantes, {AN['homicidio']}", "c15_homicidio", 1, None),
       ("vif", f"Violencia intrafamiliar por 100.000 habitantes, {AN['vif']}", "c16_vif", 1, None),
       ("del_sex", f"Delitos sexuales por 100.000 habitantes, {AN['del_sex']}", "c17_delitos_sexuales", 1, None),
       ("victimas_por_100mil", "Registros de víctimas por cada 100.000 habitantes", "c18_victimas", 0, None),
       ("idc_puntaje", "Puntaje promedio en el IDC 2026 (0 a 10)", "c19_idc", 2, 5.07),
       ("idf", f"Índice de desempeño fiscal de las gobernaciones, {AN['idf']}", "c20_idf", 1, None)]
for k, lab, nm, fmt, nac in IND:
    fig_reg(k, lab, nm, fmt, nac)

# ---------- Tablas ----------
T = {}
T["economia"] = {"header": ["Región", f"Población {AN['poblacion']} (miles)", "Part. población (%)", f"PIB {UA} (miles de millones)",
                            "Part. PIB (%)", "PIB por habitante (millones)", f"Crec. real 2019-{UA} (%)"],
                 "rows": [[r, es(f.poblacion / 1e3, 0), ep(f.part_pob), es(f["pib_" + UA], 0), ep(f.part_pib), es(f.pib_pc / 1e6),
                           es(f["crec_2019_" + UA])] for r, f in R.loc[REG + ["Colombia"]].iterrows()]}


def tab(cols, tit):
    rows = []
    for r, f in R.loc[REG + ["Colombia"]].iterrows():
        rows.append([r] + [es(f[c]) if pd.notna(f[c]) else "n.d." for c in cols])
    return {"header": ["Región"] + tit, "rows": rows}


T["social"] = tab(["ipm", "formalidad", "cob_neta", "cob_media", "mort_inf"],
                  [f"IPM {AN['ipm']} (%)", f"Formalidad {AN['formalidad']} (%)", f"Cob. neta {AN['cob_neta']} (%)",
                   f"Cob. media {AN['cob_media']} (%)", f"Mort. infantil {AN['mort_inf']}"])
T["vivienda"] = tab(["energia", "acueducto", "alcantarillado", "internet", "deficit"],
                    [f"Energía {AN['energia']} (%)", f"Acueducto {AN['acueducto']} (%)", f"Alcantarillado {AN['alcantarillado']} (%)",
                     f"Internet fijo {AN['internet']}", f"Déficit habitacional {AN['deficit']} (%)"])
T["seguridad"] = tab(["homicidio", "hom_mujeres", "vif", "del_sex", "extorsion"],
                     [f"Homicidio {AN['homicidio']}", f"Homicidio de mujeres {AN['hom_mujeres']}", f"Violencia intrafamiliar {AN['vif']}",
                      f"Delitos sexuales {AN['del_sex']}", f"Extorsión {AN['extorsion']}"])
json.dump(T, open(os.path.join(SLUG, "documento", "tablas_apa.json"), "w"), ensure_ascii=False, indent=1)

# ---------- Texto ----------
SRC_DANE = "Elaboración propia con datos del DANE (2026a)."
SRC_TD = "Elaboración propia con datos del DNP (2026), TerriData."
N = col


def hi_lo(k, alto=True):
    rk = rank(k, alto)
    return rk[0], rk[-1]


c = [("h1", "Introducción")]
c.append(("p", "El presente informe compara la situación económica y social de las seis regiones naturales de Colombia, la Caribe, "
               "la Andina, la Pacífica, la Orinoquía, la Amazonía y la Insular, y cierra una serie de informes de coyuntura que "
               "examina cada región con la misma estructura y las mismas fuentes oficiales. Su propósito es identificar las brechas "
               "territoriales más importantes del país en producción, mercado laboral, pobreza, educación, salud, servicios "
               "públicos, seguridad y conflicto armado, y ofrecer una base común para el análisis de las políticas de desarrollo regional."))
c.append(("p", "La clasificación regional sigue la división en regiones naturales que agrupa a los 32 departamentos y a Bogotá según sus "
               "rasgos geográficos, de modo que Guaviare se incluye en la Amazonía y la Orinoquía comprende a Arauca, Casanare, Meta y "
               "Vichada. Los valores regionales de las tasas y porcentajes son promedios de los departamentos ponderados por su "
               "población mientras que el PIB, la población y las víctimas se suman directamente, y todas las cifras corresponden a "
               "la publicación más reciente disponible al 12 de diciembre de 2026 en el DANE (2026a, 2026b), TerriData (DNP, 2026) y "
               "el Registro Único de Víctimas (Unidad para la Atención y Reparación Integral a las Víctimas [UARIV], 2026)."))
c.append(("h1", "Indicadores económicos"))
c.append(("h2", "1. Población y producción"))
a = RR.part_pib - RR.part_pob
txt = (f"La distribución de la población y de la producción entre las regiones es muy desigual dado que la región Andina reúne "
       f"{es(RR.loc['Andina', 'part_pob'])}% de los habitantes del país y genera {es(RR.loc['Andina', 'part_pib'])}% del PIB nacional, "
       f"mientras que la región Caribe concentra {es(RR.loc['Caribe', 'part_pob'])}% de la población y solo {es(RR.loc['Caribe', 'part_pib'])}% "
       f"de la producción (DANE, 2026a). La Tabla {{economia}} y la Figura {{c01_poblacion_pib}} muestran que solo la región Andina, la "
       f"Orinoquía y la región Insular tienen una participación en el PIB mayor que su peso en la población.")
c.append(("p", txt))
c.append(("tab", "economia", "Población y PIB de las regiones naturales de Colombia", "Miles de millones de pesos corrientes y millones de pesos por habitante. pr = preliminar. Elaboración propia con datos del DANE (2026a) y del DNP (2026)."))
c.append(("fig", "c01_poblacion_pib", f"Participación de las regiones en la población y el PIB de Colombia, {UA}", SRC_DANE))
p0, p1 = PART.columns[0], PART.columns[-1]
txt = (f"La participación de las regiones en el PIB nacional cambió poco en las dos últimas décadas aunque con diferencias en la "
       f"dirección de los movimientos, ya que la región Andina pasó de {es(PART.loc['Andina', p0])}% en {p0} a {es(PART.loc['Andina', p1])}% "
       f"en {p1[:4]} y la Orinoquía pasó de {es(PART.loc['Orinoquía', p0])}% a {es(PART.loc['Orinoquía', p1])}% con un máximo de "
       f"{es(PART.loc['Orinoquía'].max())}% en {PART.loc['Orinoquía'].idxmax()[:4]} asociado a los precios y la producción del petróleo "
       f"(DANE, 2026a). La Figura {{c02_participacion_series}} presenta estas trayectorias en escala logarítmica, sin la región Andina, para "
       f"que las regiones pequeñas puedan compararse entre sí.")
c.append(("p", txt))
c.append(("fig", "c02_participacion_series", f"Participación de las regiones en el PIB nacional, {p0}-{p1}", SRC_DANE))
(rmx, vmx), (rmn, vmn) = hi_lo("crec_2019_" + UA)
txt = (f"El crecimiento real acumulado entre 2019 y {UA[:4]}, que mide la recuperación de cada economía regional después de la "
       f"pandemia, fue mayor en {NOMBRE[rmx]}, con {es(vmx)}%, y menor en {NOMBRE[rmn]}, con {es(vmn)}%, frente a {es(N['crec_2019_' + UA])}% "
       f"del país (DANE, 2026a). La Figura {{c03_crecimiento_acumulado}} muestra que el estancamiento de la Orinoquía coincide con la menor dinámica de "
       f"la producción de hidrocarburos mientras que las regiones con economías más diversificadas superaron con holgura su nivel previo a la pandemia.")
c.append(("p", txt))
c.append(("fig", "c03_crecimiento_acumulado", f"Crecimiento real acumulado del PIB de las regiones, 2019-{UA}", SRC_DANE))
(rmx, vmx), (rmn, vmn) = hi_lo("pib_pc_m")
txt = (f"El PIB por habitante, que resulta de dividir el valor de la producción entre la población proyectada, alcanzó su nivel más "
       f"alto en {NOMBRE[rmx]}, con {es(vmx)} millones de pesos en {UA[:4]}, y el más bajo en {NOMBRE[rmn]}, con {es(vmn)} millones, de modo "
       f"que la brecha entre ambas regiones es de {es(vmx / vmn)} veces frente a un promedio nacional de {es(N.pib_pc_m)} millones (DANE, 2026a). "
       f"La Figura {{c04_pib_percapita}} ordena las seis regiones según este indicador.")
c.append(("p", txt))
c.append(("fig", "c04_pib_percapita", f"PIB por habitante de las regiones naturales, {UA}", SRC_DANE))
c.append(("h2", "2. Estructura productiva"))
txt = (f"La estructura del valor agregado revela especializaciones regionales muy marcadas en la medida en que la explotación de minas y "
       f"canteras aporta {es(EST.loc['Orinoquía', 'Minas y canteras'])}% del valor agregado de la Orinoquía, el comercio, el transporte y el "
       f"alojamiento {es(EST.loc['Insular', 'Comercio, transporte y alojamiento'])}% del de la región Insular y la administración pública, "
       f"la educación y la salud {es(EST.loc['Amazonía', 'Admón. pública, educación y salud'])}% del de la Amazonía, frente a "
       f"{es(EST.loc['Colombia', 'Minas y canteras'])}%, {es(EST.loc['Colombia', 'Comercio, transporte y alojamiento'])}% y "
       f"{es(EST.loc['Colombia', 'Admón. pública, educación y salud'])}% en el total nacional (DANE, 2026a). La Figura {{c05_estructura_va}} "
       f"presenta la participación de cada rama de actividad en el valor agregado de las regiones y del país.")
c.append(("p", txt))
c.append(("fig", "c05_estructura_va", f"Participación de las ramas de actividad en el valor agregado de las regiones, {UA}", SRC_DANE))
txt = (f"La región Andina tiene la estructura más cercana a la nacional y concentra la mayor parte de la industria manufacturera, las "
       f"actividades financieras y las actividades profesionales del país, mientras que la región Caribe y la región Pacífica muestran un peso "
       f"de la industria de {es(EST.loc['Caribe', 'Industria manufacturera'])}% y {es(EST.loc['Pacífica', 'Industria manufacturera'])}% del "
       f"valor agregado, respectivamente, frente a {es(EST.loc['Colombia', 'Industria manufacturera'])}% en el país (DANE, 2026a).")
c.append(("p", txt))
cap1 = c

c = [("h2", "3. Mercado laboral y pobreza")]
txt = (f"La relación entre el producto por habitante y la pobreza multidimensional no es lineal porque la Orinoquía, con el mayor PIB "
       f"por habitante del país, registra una pobreza de {es(RR.loc['Orinoquía', 'ipm'])}%, superior al {es(N.ipm)}% nacional, mientras que la "
       f"región Insular combina un producto alto con la menor pobreza del país, de {es(RR.loc['Insular', 'ipm'])}% (DANE, 2026a, 2026b). "
       f"La Figura {{c06_pib_ipm}} relaciona ambos indicadores y el tamaño de cada círculo representa la participación de la región en la población nacional.")
c.append(("p", txt))
c.append(("fig", "c06_pib_ipm", f"PIB por habitante y pobreza multidimensional de las regiones naturales", "Elaboración propia con datos del DANE (2026a, 2026b)."))
(rmx, vmx), (rmn, vmn) = hi_lo("ipm")
txt = (f"La pobreza multidimensional, que mide las privaciones de los hogares en educación, niñez, salud, trabajo y vivienda, afectó en "
       f"promedio a {es(vmx)}% de la población de {NOMBRE[rmx]} y a {es(RR.loc['Caribe', 'ipm'])}% de la de la región Caribe en {AN['ipm']}, "
       f"frente a {es(vmn)}% en {NOMBRE[rmn]} y {es(RR.loc['Andina', 'ipm'])}% en la región Andina (DANE, 2026b). La Tabla {{social}} y la "
       f"Figura {{c07_ipm}} presentan estos resultados junto con otros indicadores sociales.")
c.append(("p", txt))
c.append(("tab", "social", "Indicadores sociales de las regiones naturales", "IPM = índice de pobreza multidimensional. Mortalidad infantil por 1.000 nacidos vivos. Promedios regionales ponderados por población. " + SRC_TD))
c.append(("fig", "c07_ipm", f"Incidencia de la pobreza multidimensional en las regiones, {AN['ipm']}", "Elaboración propia con datos del DANE (2026b) consultados en TerriData."))
(rmx, vmx), (rmn, vmn) = hi_lo("formalidad")
txt = (f"La formalidad laboral muestra una brecha amplia entre regiones dado que alcanzó {es(vmx)}% en {NOMBRE[rmx]} y "
       f"{es(RR.loc['Andina', 'formalidad'])}% en la región Andina en {AN['formalidad']}, mientras que en {NOMBRE[rmn]} fue de apenas "
       f"{es(vmn)}%, frente a una tasa nacional de {es(N.formalidad)}% (DNP, 2026). La Figura {{c08_formalidad}} ordena las regiones según este indicador.")
c.append(("p", txt))
c.append(("fig", "c08_formalidad", f"Tasa de formalidad laboral de las regiones, {AN['formalidad']}", SRC_TD))
c.append(("h1", "Indicadores sociales"))
c.append(("h2", "4. Educación y salud"))
(rmx, vmx), (rmn, vmn) = hi_lo("cob_media")
txt = (f"La cobertura neta en educación media, que mide la proporción de jóvenes de 15 y 16 años matriculados en los grados décimo y once, "
       f"fue de {es(vmx)}% en {NOMBRE[rmx]} y de {es(vmn)}% en {NOMBRE[rmn]} en {AN['cob_media']}, frente a {es(N.cob_media)}% en el país, de "
       f"modo que en todas las regiones cerca de la mitad o más de los jóvenes en edad de cursar la media no está matriculado en el nivel "
       f"que le corresponde (Ministerio de Educación Nacional [MEN], 2025). La Figura {{c09_cobertura_media}} compara este indicador entre las regiones.")
c.append(("p", txt))
c.append(("fig", "c09_cobertura_media", f"Cobertura neta en educación media de las regiones, {AN['cob_media']}", SRC_TD))
(rmx, vmx), (rmn, vmn) = hi_lo("mort_inf")
txt = (f"En salud, la tasa de mortalidad infantil promedio más alta se registró en {NOMBRE[rmx]}, con {es(vmx)} por cada 1.000 nacidos "
       f"vivos en {AN['mort_inf']}, y la más baja en {NOMBRE[rmn]}, con {es(vmn)}, frente a {es(N.mort_inf)} en el país, como se observa en la "
       f"Figura {{c10_mortalidad_infantil}} (DNP, 2026).")
c.append(("p", txt))
c.append(("fig", "c10_mortalidad_infantil", f"Tasa de mortalidad infantil de las regiones, {AN['mort_inf']}", SRC_TD))
c.append(("h2", "5. Servicios públicos y vivienda"))
(rmx, vmx), (rmn, vmn) = hi_lo("acueducto")
txt = (f"Las mayores brechas territoriales del país se encuentran en el acceso al agua potable y al saneamiento puesto que la cobertura "
       f"de acueducto fue de {es(vmx)}% en {NOMBRE[rmx]} y de {es(vmn)}% en {NOMBRE[rmn]} en {AN['acueducto']}, y la de alcantarillado fue de "
       f"{es(RR.loc['Andina', 'alcantarillado'])}% en la región Andina y de {es(RR.loc['Amazonía', 'alcantarillado'])}% en la Amazonía, "
       f"frente a {es(N.acueducto)}% y {es(N.alcantarillado)}% en el país (DNP, 2026). La Tabla {{vivienda}}, la Figura {{c11_acueducto}} y la "
       f"Figura {{c12_alcantarillado}} presentan estos indicadores, cuyo valor en la región Insular refleja las dificultades de abastecimiento propias del archipiélago.")
c.append(("p", txt))
c.append(("tab", "vivienda", "Servicios públicos y vivienda en las regiones naturales", "Porcentaje de cobertura y, para internet fijo, accesos por cada 100 habitantes. Promedios regionales ponderados por población. " + SRC_TD))
c.append(("fig", "c11_acueducto", f"Cobertura de acueducto de las regiones, {AN['acueducto']}", SRC_TD))
c.append(("fig", "c12_alcantarillado", f"Cobertura de alcantarillado de las regiones, {AN['alcantarillado']}", SRC_TD))
(rmx, vmx), (rmn, vmn) = hi_lo("internet")
txt = (f"La conectividad digital reproduce el mismo patrón territorial ya que los accesos a internet fijo llegaron a {es(vmx)} por cada "
       f"100 habitantes en {NOMBRE[rmx]} y a solo {es(vmn)} en {NOMBRE[rmn]} en {AN['internet']}, frente a {es(N.internet)} en el país, como se "
       f"aprecia en la Figura {{c13_internet}} (DNP, 2026).")
c.append(("p", txt))
c.append(("fig", "c13_internet", f"Accesos a internet fijo por cada 100 habitantes en las regiones, {AN['internet']}", SRC_TD))
(rmx, vmx), (rmn, vmn) = hi_lo("deficit")
txt = (f"Las carencias en servicios se reflejan en las condiciones de la vivienda en la medida en que el porcentaje de hogares con déficit "
       f"habitacional fue de {es(vmx)}% en {NOMBRE[rmx]} y de {es(RR.loc['Amazonía', 'deficit'])}% en la Amazonía en {AN['deficit']}, frente a "
       f"{es(vmn)}% en {NOMBRE[rmn]} y {es(N.deficit)}% en el país (DNP, 2026). La Figura {{c14_deficit}} compara este indicador entre las regiones.")
c.append(("p", txt))
c.append(("fig", "c14_deficit", f"Porcentaje de hogares con déficit habitacional en las regiones, {AN['deficit']}", SRC_TD))
cap2 = c

c = [("h2", "6. Seguridad y violencia contra las mujeres")]
(rmx, vmx), (rmn, vmn) = hi_lo("homicidio")
txt = (f"La tasa de homicidio intencional fue más alta en {NOMBRE[rmx]}, con {es(vmx)} por cada 100.000 habitantes en {AN['homicidio']}, "
       f"seguida por la región Pacífica, con {es(RR.loc['Pacífica', 'homicidio'])}, mientras que la más baja se registró en {NOMBRE[rmn]}, con "
       f"{es(vmn)}, frente a {es(N.homicidio)} en el país (DNP, 2026). La Tabla {{seguridad}} y la Figura {{c15_homicidio}} presentan este y otros "
       f"indicadores de seguridad, cuya lectura en la región Insular debe tener en cuenta que su población reducida amplifica las tasas.")
c.append(("p", txt))
c.append(("tab", "seguridad", f"Indicadores de seguridad de las regiones naturales, {AN['homicidio']}", "Tasas por cada 100.000 habitantes. Promedios regionales ponderados por población. " + SRC_TD))
c.append(("fig", "c15_homicidio", f"Tasa de homicidio intencional de las regiones, {AN['homicidio']}", SRC_TD))
(r1, v1), (r2, v2) = hi_lo("vif")
(s1, w1), (s2, w2) = hi_lo("del_sex")
txt = (f"Las violencias que afectan principalmente a las mujeres presentan tasas denunciadas de violencia intrafamiliar que van desde "
       f"{es(v2)} por cada 100.000 habitantes en {NOMBRE[r2]} hasta {es(v1)} en {NOMBRE[r1]} y tasas de delitos sexuales que van desde "
       f"{es(w2)} en {NOMBRE[s2]} hasta {es(w1)} en {NOMBRE[s1]} en {AN['vif']} (DNP, 2026). La Figura {{c16_vif}} y la Figura "
       f"{{c17_delitos_sexuales}} presentan estas tasas, que dependen de la denuncia y por ello tienden a ser más altas donde hay mayor "
       f"presencia institucional y no necesariamente donde la violencia es mayor.")
c.append(("p", txt))
c.append(("fig", "c16_vif", f"Tasa de violencia intrafamiliar de las regiones, {AN['vif']}", SRC_TD))
c.append(("fig", "c17_delitos_sexuales", f"Tasa de delitos sexuales de las regiones, {AN['del_sex']}", SRC_TD))
c.append(("h2", "7. Conflicto armado"))
(rmx, vmx), (rmn, vmn) = hi_lo("victimas_por_100mil")
txt = (f"El Registro Único de Víctimas, con corte al 31 de octubre de 2026, contabiliza {es(N.victimas_ocu, 0)} registros de víctimas por "
       f"hechos ocurridos en el país, de los cuales {es(RR.loc['Andina', 'victimas_ocu'], 0)} corresponden a la región Andina y "
       f"{es(RR.loc['Caribe', 'victimas_ocu'], 0)} a la región Caribe (UARIV, 2026). En relación con la población actual la incidencia es "
       f"mayor en {NOMBRE[rmx]}, con {es(vmx, 0)} registros por cada 100.000 habitantes, seguida por {NOMBRE[rank('victimas_por_100mil')[1][0]]}, con "
       f"{es(rank('victimas_por_100mil')[1][1], 0)}, y por {NOMBRE[rank('victimas_por_100mil')[2][0]]}, con {es(rank('victimas_por_100mil')[2][1], 0)}, como se observa en la Figura {{c18_victimas}}.")
c.append(("p", txt))
c.append(("fig", "c18_victimas", "Registros de víctimas del conflicto armado por cada 100.000 habitantes en las regiones", "Elaboración propia con datos de la UARIV (2026) y del DNP (2026)."))
c.append(("h2", "8. Competitividad y desempeño fiscal"))
(rmx, vmx), (rmn, vmn) = hi_lo("idc_puntaje")
txt = (f"En el Índice Departamental de Competitividad de 2026, que elaboran el Consejo Privado de Competitividad y la Universidad del Rosario, "
       f"el promedio ponderado más alto correspondió a {NOMBRE[rmx]}, con {es(vmx, 2)} puntos sobre 10, y el más bajo a {NOMBRE[rmn]}, con "
       f"{es(vmn, 2)}, frente a un promedio nacional de 5,07 (Consejo Privado de Competitividad [CPC] y Universidad del Rosario, 2026). "
       f"La Figura {{c19_idc}} compara el puntaje de las seis regiones.")
c.append(("p", txt))
c.append(("fig", "c19_idc", "Puntaje promedio de las regiones en el Índice Departamental de Competitividad, 2026", "Elaboración propia con datos del CPC y la Universidad del Rosario (2026)."))
(rmx, vmx), (rmn, vmn) = hi_lo("idf")
txt = (f"El nuevo índice de desempeño fiscal de las gobernaciones, que combina la capacidad de generar recursos propios, el ahorro, el "
       f"endeudamiento y la ejecución de la inversión, promedió {es(vmx)} puntos en {NOMBRE[rmx]} y {es(vmn)} en {NOMBRE[rmn]} en {AN['idf']}, "
       f"de modo que ninguna región alcanza en promedio el rango sostenible de la clasificación del DNP (DNP, 2026). La Figura {{c20_idf}} "
       f"presenta estos resultados.")
c.append(("p", txt))
c.append(("fig", "c20_idf", f"Índice de desempeño fiscal de las gobernaciones por región, {AN['idf']}", SRC_TD))
cap3 = c

c = [("h1", "Conclusiones")]
c.append(("p", f"La comparación entre regiones confirma que la actividad económica de Colombia está muy concentrada en la región Andina, "
               f"que genera {es(RR.loc['Andina', 'part_pib'])}% del PIB nacional con {es(RR.loc['Andina', 'part_pob'])}% de la población, "
               f"mientras que la región Caribe y la región Pacífica, con cerca de dos de cada cinco habitantes del país, aportan una "
               f"proporción de la producción menor que su peso demográfico y tienen productos por habitante inferiores al promedio nacional."))
c.append(("p", f"La Orinoquía ilustra que un PIB por habitante alto no se traduce por sí solo en bienestar puesto que su producto, el mayor "
               f"del país, depende de los hidrocarburos y convive con una pobreza multidimensional de {es(RR.loc['Orinoquía', 'ipm'])}%, "
               f"un déficit habitacional de {es(RR.loc['Orinoquía', 'deficit'])}% y una economía que creció apenas "
               f"{es(RR.loc['Orinoquía', 'crec_2019_' + UA])}% entre 2019 y {UA[:4]}."))
c.append(("p", f"Las mayores brechas sociales del país se concentran en la Amazonía y la región Caribe, que registran las tasas de pobreza "
               f"multidimensional más altas, y en el acceso al agua potable, al saneamiento y a la conectividad, donde la distancia "
               f"entre la región mejor y la peor ubicada es de varias veces, lo que indica que la inversión en infraestructura básica "
               f"sigue siendo la principal tarea pendiente de la política de desarrollo territorial."))
c.append(("p", f"La violencia y el conflicto armado afectan con mayor intensidad a la Amazonía, la Orinoquía, la región Pacífica y la región Caribe, "
               f"donde la incidencia de víctimas en relación con la población supera el promedio nacional, de modo que las políticas "
               f"de seguridad, de reparación de las víctimas y de atención a las violencias contra las mujeres deben tener un enfoque "
               f"territorial que reconozca estas diferencias."))
cap4 = c
doc = os.path.join(SLUG, "documento")
for i, cap in enumerate([cap1, cap2, cap3, [], cap4], 1):
    open(os.path.join(doc, f"capitulo{i}.js"), "w").write(js(cap))
json.dump(dict(reg=RR.to_dict(orient="index"), col=col.to_dict(), est=EST.to_dict(orient="index")),
          open(os.path.join(SLUG, "cifras.json"), "w"), ensure_ascii=False, indent=1, default=float)
print("ok", sorted(os.listdir(OUT)))
