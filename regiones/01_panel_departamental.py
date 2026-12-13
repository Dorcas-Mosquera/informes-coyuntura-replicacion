"""
Informes regionales de coyuntura económica 2023-2026.
Paso 1. Panel de indicadores por departamento y por región natural.

Reúne en una sola tabla los indicadores de los 33 territorios del país (32 departamentos y Bogotá)
y los agrega en las seis regiones naturales: Caribe, Andina, Pacífica, Orinoquía, Amazonía e
Insular. Las sumas (PIB, población, víctimas, producción) se agregan directamente y las tasas se
promedian ponderando por la población de cada departamento.

Entradas: anexos de cuentas departamentales del DANE, extracto departamental de TerriData,
          producción fiscalizada de la ANH, base pecuaria, IDC 2026 y víctimas por departamento (RUV).
Salidas:  tablas/panel_departamentos.csv, tablas/panel_regiones.csv, tablas/series_*.csv y
          datos_regiones.json.

Se ejecuta desde la carpeta regiones:  python 01_panel_departamental.py
"""
import json
import os
import re
import unicodedata

import numpy as np
import pandas as pd
import pdfplumber

from rutas import archivo, archivos

os.makedirs("tablas", exist_ok=True)

# ---------- Regiones naturales (clasificación del DANE por departamento) ----------
REGIONES = {
    "Caribe": ["Atlántico", "Bolívar", "Cesar", "Córdoba", "La Guajira", "Magdalena", "Sucre"],
    "Andina": ["Antioquia", "Bogotá", "Boyacá", "Caldas", "Cundinamarca", "Huila", "Norte de Santander",
               "Quindío", "Risaralda", "Santander", "Tolima"],
    "Pacífica": ["Cauca", "Chocó", "Nariño", "Valle del Cauca"],
    "Orinoquía": ["Arauca", "Casanare", "Meta", "Vichada"],
    "Amazonía": ["Amazonas", "Caquetá", "Guainía", "Guaviare", "Putumayo", "Vaupés"],
    "Insular": ["San Andrés"],
}
REGION_DE = {d: r for r, ds in REGIONES.items() for d in ds}


def norm(s):
    """Nombre sin tildes, en mayúsculas y sin espacios repetidos, para comparar fuentes."""
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", s).strip().upper()


ALIAS = {
    "BOGOTA D.C.": "Bogotá", "BOGOTA, D.C.": "Bogotá", "BOGOTA D. C.": "Bogotá", "BOGOTA": "Bogotá",
    "SAN ANDRES Y PROVIDENCIA": "San Andrés", "SAN ANDRES": "San Andrés",
    "ARCHIPIELAGO DE SAN ANDRES, PROVIDENCIA Y SANTA CATALINA": "San Andrés",
    "ARCHIPIELAGO DE SAN ANDRES": "San Andrés", "SAN ANDRES, PROVIDENCIA Y SANTA CATALINA": "San Andrés",
    "N. SANTANDER": "Norte de Santander", "NORTE SANTANDER": "Norte de Santander",
    "VALLE": "Valle del Cauca", "GUAJIRA": "La Guajira",
}
CANON = {norm(d): d for d in REGION_DE}


def canon(nombre):
    n = norm(nombre)
    if "SAN ANDRES" in n:
        return "San Andrés"
    if n.startswith("BOGOTA"):
        return "Bogotá"
    return ALIAS.get(n, CANON.get(n))


F = {"regiones": REGIONES}

# ---------- PIB departamental (DANE, base 2015) ----------
def bloque_anios(hoja):
    d = pd.read_excel(archivo("anex-PIBDep-TotalDep-2025pr.xlsx"), sheet_name=hoja, header=None)
    hr = next(i for i in range(20) if str(d.iloc[i, 1]).strip().upper() == "DEPARTAMENTOS")
    cols, anios = [], []
    for c in range(2, d.shape[1]):
        v = str(d.iloc[hr, c]).replace(".0", "").strip()
        a = v[:4]
        if a.isdigit() and (not anios or int(a) > int(anios[-1][:4])):
            cols.append(c)
            anios.append(v)
        elif anios:
            break
    t = d.iloc[hr + 1:, [1] + cols].copy()
    t.columns = ["depto"] + anios
    t["depto"] = t.depto.map(lambda x: "Colombia" if norm(x) == "COLOMBIA" else canon(x))
    t = t.dropna(subset=["depto"]).set_index("depto").apply(pd.to_numeric, errors="coerce")
    return t


pib_c = bloque_anios("Cuadro 1")    # miles de millones de pesos corrientes
pib_k = bloque_anios("Cuadro 2")    # miles de millones de pesos constantes de 2015
pib_pc = bloque_anios("Cuadro 3")   # pesos corrientes por habitante
UA = pib_c.columns[-1]              # último año (2025pr)
anios_k = list(pib_k.columns)
crec = pib_k.pct_change(axis=1) * 100
pib_c.to_csv("tablas/series_pib_corrientes.csv")
pib_k.to_csv("tablas/series_pib_constantes.csv")
crec.round(3).to_csv("tablas/series_crecimiento_real.csv")
pib_pc.to_csv("tablas/series_pib_percapita.csv")

# ---------- Valor agregado por actividad y departamento ----------
raw = pd.read_excel(archivo("anex-PIBDep-Activecono-2025pr.xlsx"), sheet_name="Cuadro 1", header=None)
ACT = {"Agricultura": "Agropecuario", "Explotación": "Minas y canteras", "Industrias": "Industria manufacturera",
       "Suministro": "Electricidad, gas y agua", "Construcción": "Construcción", "Comercio": "Comercio, transporte y alojamiento",
       "Información": "Información y comunicaciones", "Actividades financieras": "Financieras y seguros",
       "Actividades inmobiliarias": "Inmobiliarias", "Actividades profesionales": "Profesionales y administrativas",
       "Administración": "Admón. pública, educación y salud", "Actividades artísticas": "Artísticas y otros servicios"}
va_rows = []
act = None
for i in range(len(raw)):
    c0 = str(raw.iloc[i, 0])
    if "Valor agregado a precios corrientes" in c0:
        titulo = c0.split("\n")[0].strip()
        act = next((v for k, v in ACT.items() if titulo.startswith(k)), None)
        continue
    if act and str(raw.iloc[i, 1]).strip().upper() == "DEPARTAMENTOS":
        hdr = raw.iloc[i]
        ccol = [c for c in range(2, raw.shape[1]) if str(hdr[c]).startswith(str(UA)[:4])][0]
        j = i + 1
        while j < len(raw) and pd.notna(raw.iloc[j, 1]):
            nombre = raw.iloc[j, 1]
            dep = "Colombia" if norm(nombre) == "COLOMBIA" else canon(nombre)
            if dep:
                va_rows.append(dict(actividad=act, depto=dep, va=pd.to_numeric(raw.iloc[j, ccol], errors="coerce")))
            j += 1
        act = None
va = pd.DataFrame(va_rows).pivot_table(index="depto", columns="actividad", values="va", aggfunc="first")
va.to_csv("tablas/va_actividad_departamentos.csv")

# ---------- TerriData: extracto de los departamentos ----------
td = pd.read_csv(archivo("terridata_departamentos.txt"), sep="|", dtype=str)
td["valor"] = pd.to_numeric(
    td["Dato Numérico"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False), errors="coerce"
)
td["anio"] = pd.to_numeric(td["Año"], errors="coerce")
td["depto"] = td.Entidad.map(lambda x: "Colombia" if x == "Colombia" else canon(x))
td = td.dropna(subset=["depto", "valor"])


def serie(ind, dim=None, sub=None):
    """Tabla departamento por año de un indicador de TerriData (si hay duplicados se toma el último)."""
    s = td[td.Indicador == ind]
    if dim:
        s = s[s["Dimensión"] == dim]
    if sub:
        s = s[s["Subcategoría"] == sub]
    return s.pivot_table(index="depto", columns="anio", values="valor", aggfunc="last")


INDICADORES = {
    # clave: (nombre en TerriData, dimensión o None, subcategoría o None)
    "poblacion": ("Población total", "Descripción general", None),
    "ipm": ("Índice de pobreza multidimensional - IPM", None, None),
    "formalidad": ("Tasa de formalidad laboral", None, None),
    "cob_neta": ("Cobertura neta en educación - Total", None, None),
    "cob_media": ("Cobertura neta en educación media", None, None),
    "cob_superior": ("Cobertura en educación superior", None, None),
    "saber_mat": ("Puntaje promedio Pruebas Saber 11 - Matemáticas", None, None),
    "mort_inf": ("Tasa de mortalidad infantil en menores de 1 año (x cada 1.000 nacidos vivos)", None, None),
    "mort_mat": ("Razón de mortalidad materna a 42 días", None, None),
    "energia": ("Cobertura de energia eléctrica total", None, None),
    "acueducto": ("Cobertura de acueducto (REC)", None, None),
    "alcantarillado": ("Cobertura de alcantarillado (REC)", None, None),
    "internet": ("Penetración de internet fijo", None, None),
    "deficit": ("Porcentaje de hogares con déficit habitacional", None, None),
    "homicidio": ("Tasa de homicidio intencional por cada 100.000 habitantes", None, None),
    "hom_mujeres": ("Tasa de homicidio intencional en mujeres por cada 100.000 habitantes", None, None),
    "vif": ("Tasa de violencia intrafamiliar por cada 100.000 habitantes", None, None),
    "del_sex": ("Tasa de delitos sexuales por cada 100.000 habitantes", None, None),
    "extorsion": ("Tasa de extorsión por cada 100.000 habitantes", None, None),
    "idf": ("Puntaje nuevo Índice de Desempeño Fiscal", None, None),
    "idic": ("Puntaje del IDIC", None, None),
    "victimas_anio": ("Víctimas por ocurrencia", None, None),
    "coca": ("Hectáreas de cultivo de coca", None, None),
    "indigena": ("Población indígena", None, None),
    "rural_pct": ("Porcentaje población rural", None, None),
}
# El nombre de la penetración de internet cambia entre versiones de TerriData
if "Penetración de internet fijo" not in set(td.Indicador):
    cand = [i for i in td.Indicador.unique() if "internet" in i.lower() and "fijo" in i.lower()]
    if cand:
        INDICADORES["internet"] = (cand[0], None, None)

SERIES = {}
for k, (ind, dim, sub) in INDICADORES.items():
    s = serie(ind, dim, sub)
    if len(s):
        SERIES[k] = s
        s.to_csv(f"tablas/series_{k}.csv")
    else:
        print("sin datos:", ind)

# ---------- Producción de crudo por departamento (ANH), promedio de barriles por día ----------
MES = ("ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SEP", "OCT", "NOV", "DIC")


def crudo_por_depto(f):
    for s in pd.ExcelFile(f).sheet_names:
        t = pd.read_excel(f, sheet_name=s, header=None)
        hr = [i for i in range(min(30, len(t))) if t.iloc[i].astype(str).str.strip().str.upper().eq("DEPARTAMENTO").any()]
        if hr:
            break
    t.columns = [str(c).strip().upper() for c in t.iloc[hr[0]]]
    t = t.iloc[hr[0] + 1:]
    mcols = [c for c in t.columns if c[:3] in MES]
    vals = t[mcols].apply(pd.to_numeric, errors="coerce")
    dep = t["DEPARTAMENTO"].map(canon)
    g = vals.groupby(dep).sum()
    g = g.loc[:, g.sum() > 0]
    return g.mean(axis=1)


CRUDO = {}
for f in archivos("*Fiscalizada_Crudo_20*.xlsx"):
    y = int(re.search(r"Crudo_(20\d\d)", f).group(1))
    if y >= 2019:
        CRUDO[y] = crudo_por_depto(f)
crudo = pd.DataFrame(CRUDO).fillna(0)
crudo.to_csv("tablas/series_crudo_bpd.csv")

# ---------- Inventario bovino 2025 por departamento ----------
b = pd.read_excel(archivo("BasePecuaria20192025.xlsx"), sheet_name="InvBovino", header=None)
hr = next(i for i in range(15) if b.iloc[i].astype(str).str.upper().str.contains("DEPARTAMENTO").any())
b.columns = [str(c).strip().upper() for c in b.iloc[hr]]
b = b.iloc[hr + 1:]
dcol = [c for c in b.columns if "DEPARTAMENTO" in c][0]
ycols = [c for c in b.columns if re.search(r"20\d\d", c)]
num = [c for c in b.columns if "TOTAL" in c and "BOVINO" in c]
if num:
    bov = pd.to_numeric(b[num[0]], errors="coerce").groupby(b[dcol].map(canon)).sum()
else:
    bov = pd.Series(dtype=float)
# ---------- IDC 2026: puntaje y posición de los 33 territorios ----------
tx = pdfplumber.open(archivo("indice-departamental-de-competitividad-2026.pdf")).pages[15].extract_text()
idc_rows = []
for line in tx.split("\n"):
    m = re.match(r"^([\d,]+) (\d+) (.+?) \((\d+)\)(?: ([\d,]+))? (-?\d+)$", line.strip())
    if m:
        idc_rows.append(dict(depto=canon(m.group(3)) or m.group(3), r2026=int(m.group(4)),
                             p2026=float(m.group(5).replace(",", ".")) if m.group(5) else np.nan))
idc = pd.DataFrame(idc_rows).set_index("depto")
idc.loc["Norte de Santander", "p2026"] = 5.39   # el puntaje no se lee en el PDF; se toma de la ficha

# ---------- Víctimas del conflicto armado por departamento (RUV, corte 31 de octubre de 2026) ----------
vic = pd.read_csv(archivo("victimas_departamentos_oct2026.csv"), dtype=str)
for c in ("per_ocu", "per_ubic"):
    vic[c] = pd.to_numeric(vic[c], errors="coerce")
# El archivo de datos abiertos trae algunos caracteres dañados (ó, ñ); se corrigen antes de agrupar
FIX = {"Desaparici\ufffdn": "Desaparición", "Munici\ufffdn": "Munición", "Vinculaci\ufffdn": "Vinculación",
       "Ni\ufffdos": "Niños", "Ni\ufffdas": "Niñas", "Nari\ufffdo": "Nariño"}
for c in ("hecho", "estado_depto"):
    for a, b_ in FIX.items():
        vic[c] = vic[c].str.replace(a, b_, regex=False)
vic["depto"] = vic.estado_depto.map(canon)
vic_dep = vic.groupby("depto")[["per_ocu", "per_ubic"]].sum()
vic_hecho = vic.groupby(["depto", "hecho"]).per_ocu.sum().unstack(fill_value=0)
vic_hecho.to_csv("tablas/victimas_hecho_departamentos.csv")
vic_sexo = vic.groupby(["depto", "sexo"]).per_ocu.sum().unstack(fill_value=0)

# ---------- Panel departamental: último dato disponible de cada indicador ----------
def ultimo(s, hasta=2026):
    cols = [c for c in s.columns if c <= hasta]
    sub = s[cols]
    n = sub.notna().sum()
    umbral = 25 if (n >= 25).any() else n.max()   # último año con al menos 25 territorios, o el más completo
    anio = n[n >= umbral].index.max()
    return sub[anio], int(anio)


panel = pd.DataFrame(index=list(REGION_DE) + ["Colombia"])
panel["region"] = panel.index.map(lambda d: REGION_DE.get(d, "Nacional"))
ANIO = {}
for k, s in SERIES.items():
    v, a = ultimo(s)
    panel[k] = v
    ANIO[k] = a
panel["pib_" + str(UA)] = pib_c[UA]
panel["poblacion_2025"] = SERIES["poblacion"][2025]
panel["poblacion_2018"] = SERIES["poblacion"][2018]
panel["pib_2019"] = pib_c["2019"]
panel["pib_k_" + str(UA)] = pib_k[anios_k[-1]]
panel["pib_k_2019"] = pib_k["2019"]
panel["crec_" + str(UA)] = crec[anios_k[-1]]
panel["pib_pc_" + str(UA)] = pib_pc[pib_pc.columns[-1]]
panel["crudo_2025"] = crudo.get(2025)
panel["bovinos_2025"] = bov
panel["idc_puntaje"] = idc.p2026
panel["idc_posicion"] = idc.r2026
panel["victimas_ocu"] = vic_dep.per_ocu
panel["victimas_ubic"] = vic_dep.per_ubic
panel.loc["Colombia", "victimas_ocu"] = vic_dep.per_ocu.sum()
panel.loc["Colombia", "crudo_2025"] = crudo.get(2025).sum() if 2025 in crudo else np.nan
for a in va.columns:
    panel["va_" + a] = va[a]
panel.to_csv("tablas/panel_departamentos.csv")

# ---------- Agregación por región ----------
SUMAS = ["poblacion", "poblacion_2025", "poblacion_2018", "pib_" + str(UA), "pib_2019", "pib_k_" + str(UA), "pib_k_2019", "crudo_2025",
         "bovinos_2025", "victimas_ocu", "victimas_ubic", "victimas_anio", "coca", "indigena"] + ["va_" + a for a in va.columns]
TASAS = ["ipm", "formalidad", "cob_neta", "cob_media", "cob_superior", "saber_mat", "mort_inf", "mort_mat", "energia",
         "acueducto", "alcantarillado", "internet", "deficit", "homicidio", "hom_mujeres", "vif", "del_sex", "extorsion",
         "idf", "idic", "rural_pct", "idc_puntaje"]
filas = {}
for r, ds in REGIONES.items():
    sub = panel.loc[ds]
    w = sub.poblacion
    f = {c: sub[c].sum(min_count=1) for c in SUMAS if c in sub}
    for c in TASAS:
        if c in sub:
            ok = sub[c].notna() & w.notna()
            f[c] = float((sub.loc[ok, c] * w[ok]).sum() / w[ok].sum()) if ok.any() else np.nan
    filas[r] = f
reg = pd.DataFrame(filas).T
col = panel.loc["Colombia"]
reg.loc["Colombia"] = {c: col.get(c, np.nan) for c in reg.columns}
reg.loc["Colombia", "poblacion"] = panel.loc[list(REGION_DE), "poblacion"].sum()
reg.loc["Colombia", "poblacion_2025"] = panel.loc[list(REGION_DE), "poblacion_2025"].sum()
reg.loc["Colombia", "poblacion_2018"] = panel.loc[list(REGION_DE), "poblacion_2018"].sum()
reg.loc["Colombia", "pib_" + str(UA)] = pib_c.loc["Colombia", UA]
reg.loc["Colombia", "pib_k_" + str(UA)] = pib_k.loc["Colombia", anios_k[-1]]
reg.loc["Colombia", "pib_k_2019"] = pib_k.loc["Colombia", "2019"]
reg.loc["Colombia", "pib_2019"] = pib_c.loc["Colombia", "2019"]
reg["pib_pc"] = reg["pib_" + str(UA)] * 1e9 / reg.poblacion_2025
reg["part_pib"] = reg["pib_" + str(UA)] / pib_c.loc["Colombia", UA] * 100
reg["part_pob"] = reg.poblacion / reg.loc["Colombia", "poblacion"] * 100
reg["crec_2019_" + str(UA)] = (reg["pib_k_" + str(UA)] / reg.pib_k_2019 - 1) * 100
reg["victimas_por_100mil"] = reg.victimas_ocu / reg.poblacion * 1e5
reg["crec_pob_2018_2026"] = (reg.poblacion / reg.poblacion_2018 - 1) * 100
reg.to_csv("tablas/panel_regiones.csv")

# Series regionales de crecimiento real (suma de PIB constante)
crec_reg = {}
for r, ds in REGIONES.items():
    s = pib_k.loc[ds].sum()
    crec_reg[r] = s.pct_change() * 100
crec_reg["Colombia"] = pib_k.loc["Colombia"].pct_change() * 100
crec_reg = pd.DataFrame(crec_reg).T
crec_reg.round(3).to_csv("tablas/series_crecimiento_regiones.csv")
part_reg = pd.DataFrame({r: pib_c.loc[ds].sum() / pib_c.loc["Colombia"] * 100 for r, ds in REGIONES.items()}).T
part_reg.round(3).to_csv("tablas/series_participacion_regiones.csv")

F["ultimo_anio_pib"] = str(UA)
F["anio_indicador"] = ANIO
F["vic_hecho_region"] = {r: vic_hecho.reindex(ds).sum().sort_values(ascending=False).head(10).to_dict() for r, ds in REGIONES.items()}
F["vic_sexo_region"] = {r: vic_sexo.reindex(ds).sum().to_dict() for r, ds in REGIONES.items()}
json.dump(F, open("datos_regiones.json", "w"), ensure_ascii=False, indent=1, default=float)
print(reg[["poblacion", "part_pob", "part_pib", "pib_pc", "ipm", "homicidio", "victimas_ocu", "idc_puntaje"]].round(1).to_string())
print(ANIO)
