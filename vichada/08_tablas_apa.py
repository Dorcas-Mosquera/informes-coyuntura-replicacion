"""
Informe de coyuntura económica de Vichada 2023-2026.
Paso 8. Tablas del documento.

Convierte las tablas CSV de la carpeta tablas/ al formato que usa el generador del documento, con los
números escritos en español (punto de miles y coma decimal).

Entradas: Archivos de la carpeta tablas/.
Salidas: documento/tablas_apa.json.

Se ejecuta desde la carpeta del departamento:  python 08_tablas_apa.py
"""
import pandas as pd, json, numpy as np, os


def es(v, d=1):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "-"
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


T = {}


def add(k, header, rows):
    T[k] = {"header": header, "rows": [[str(c) for c in r] for r in rows]}


pt = pd.read_csv("tablas/t_pib_totales.csv", index_col=0)
yy = ["2019", "2020", "2021", "2022", "2023", "2024p", "2025pr"]
add(
    "pib_tot",
    ["Indicador"] + yy,
    [
        ["PIB corriente (miles de millones)"] + [es(pt.loc[y].iloc[0], 0) for y in yy],
        ["Participación en el PIB nacional (%)"] + [es(pt.loc[y].iloc[1], 2) for y in yy],
        ["PIB constante 2015 (miles de millones)"] + [es(pt.loc[y].iloc[2], 0) for y in yy],
        ["Crecimiento real de Vichada (%)"] + [es(pt.loc[y].iloc[3]) for y in yy],
        ["Crecimiento real de Colombia (%)"] + [es(pt.loc[y].iloc[4]) for y in yy],
        ["PIB per cápita de Vichada (millones)"] + [es(pt.loc[y].iloc[5] / 1e6) for y in yy],
        ["PIB per cápita de Colombia (millones)"] + [es(pt.loc[y].iloc[6] / 1e6) for y in yy],
    ],
)
ta = pd.read_csv("tablas/t_pib_actividad.csv", index_col=0)
add(
    "pib_act",
    ["Actividad", "VA 2025pr", "Part. 2024p (%)", "Part. 2025pr (%)", "Crec. 2024p (%)", "Crec. 2025pr (%)"],
    [
        [i, es(r.iloc[0], 0), es(r.iloc[1]), es(r.iloc[2]), es(r.iloc[3]), es(r.iloc[4])]
        for i, r in ta.iterrows()
    ],
)
va = pd.read_csv("tablas/t_va_actividad_corrientes.csv", index_col=0)
cols = ["2019", "2021", "2022", "2023", "2024p", "2025pr"]
add(
    "va_corr",
    ["Actividad"] + cols,
    [[i] + [es(va.loc[i, c], 0) for c in cols] for i in va.index if i not in ("Impuestos",)],
)
if os.path.exists("tablas/t_crudo_municipios.csv"):
    cr = pd.read_csv("tablas/t_crudo.csv")
    add(
        "crudo",
        ["Año", "Meses", "Vichada (bpd)", "Colombia (bpd)", "Participación (%)"],
        [
            [int(r.anio), int(r.meses), es(r.dep_bpd, 0), es(r.nacional_bpd, 0), es(r.participacion_pct)]
            for r in cr.itertuples()
        ],
    )
    cm = pd.read_csv("tablas/t_crudo_municipios.csv", index_col=0)
    NM = {
        "VILLA NUEVA": "Villanueva",
        "OROCUE": "Orocué",
        "MANI": "Maní",
        "PAZ DE ARIPORO": "Paz de Ariporo",
        "SAN LUIS DE PALENQUE": "San Luis de Palenque",
        "PUERTO RONDON": "Puerto Rondón",
    }
    cm = cm[~cm.index.str.contains("NN")]
    add(
        "crudo_mun",
        ["Municipio"] + list(cm.columns),
        [[NM.get(i, i.title())] + [es(v, 0) for v in r] for i, r in cm.head(9).iterrows()],
    )

gs = pd.read_csv("tablas/t_gas.csv", index_col=0)
add(
    "gas",
    ["Año", "Meses", "Vichada (Mpcd)", "Colombia (Mpcd)", "Participación (%)"],
    [
        [int(i), int(r.meses), es(r.dep_mpcd), es(r.nac_mpcd), es(r.participacion_pct)]
        for i, r in gs.loc[2018:].iterrows()
    ],
)
vm = pd.read_csv("tablas/t_va_municipal.csv", index_col=0)
add(
    "va_mun",
    ["Municipio", "2011", "2019", "2023", "2024p", "Part. 2024p (%)"],
    [[i.strip()] + [es(v, 0) for v in r.iloc[:4]] + [es(r.iloc[4])] for i, r in vm.iterrows()],
)
tc = pd.read_csv("tablas/t_cultivos.csv", index_col=0)
add(
    "cultivos",
    ["Cultivo", "Producción 2024 (t)", "Producción 2025 (t)", "Área sembrada 2025 (ha)", "Variación (%)"],
    [[i] + [es(v, 0) for v in r.iloc[:3]] + [es(r.iloc[3])] for i, r in tc.iterrows()],
)
bv = pd.read_csv("tablas/t_bovinos.csv", index_col=0)
add(
    "bovinos",
    ["Año", "Vichada (cabezas)", "Colombia (cabezas)", "Participación (%)"],
    [[int(i), es(r.iloc[0], 0), es(r.iloc[1], 0), es(r.iloc[2])] for i, r in bv.iterrows()],
)
ip = pd.read_csv("tablas/t_ipc_divisiones.csv")
add(
    "ipc_div",
    ["División de gasto", "Villavicencio (%)", "Nacional (%)"],
    [
        [r.division.capitalize().replace(" y ", " y "), es(r.Villavicencio, 2), es(r.Nacional, 2)]
        for r in ip.itertuples()
    ],
)
cg = pd.read_csv("tablas/t_expo_grupos.csv")
add(
    "expo",
    ["Grupo de producto", "2024", "2025", "Ene-sep 2025", "Ene-sep 2026"],
    [[r[0]] + [es(v, 0) for v in r[1:]] for r in cg.itertuples(index=False)],
)
ig = pd.read_csv("tablas/t_impo_grupos.csv")
add(
    "impo",
    ["Grupo de producto", "2024", "2025", "Ene-sep 2025", "Ene-sep 2026"],
    [[r[0]] + [es(v, 0) for v in r[1:]] for r in ig.itertuples(index=False)],
)
oe = pd.read_csv("tablas/t_oec_gobernacion.csv", index_col=0)
cy = ["2019", "2020", "2021", "2022", "2023", "2024"]
add("oec", ["Concepto"] + cy, [[i] + [es(oe.loc[i, c], 0) for c in cy] for i in oe.index])
idf = pd.read_csv("tablas/t_idf.csv", index_col=0)
add(
    "idf",
    ["Componente"] + list(idf.columns),
    [[i[0] + i[1:].lower().replace("índice", "Índice")] + [es(v) for v in r] for i, r in idf.iterrows()],
)
sg = pd.read_csv("tablas/t_sgp.csv", index_col=0)
sc = [c for c in sg.columns if int(c) >= 2019]
add(
    "sgp",
    ["Sector"] + sc,
    [
        [i.replace("Fonpet - Asignaciones Especiales", "Fonpet, asignaciones especiales")]
        + [es(v / 1e6, 1) for v in sg.loc[i, sc]]
        for i in [
            "Educación",
            "Salud",
            "Agua potable",
            "Fonpet - Asignaciones Especiales",
            "Total asignado SGP",
        ]
    ],
)
fm = pd.read_csv("tablas/t_finanzas_municipios.csv", index_col=0)
add(
    "fin_mun",
    ["Municipio", "Ingresos totales", "Tributarios", "Gastos totales", "Funcionamiento", "Balance"],
    [
        [
            i,
            es(r.iloc[0] / 1000),
            es(r.iloc[1] / 1000),
            es(r.iloc[4] / 1000),
            es(r.iloc[5] / 1000),
            es(r.iloc[-1] / 1000),
        ]
        for i, r in fm.iterrows()
    ],
)
ic = pd.read_csv("tablas/t_idc_pilares.csv")
add(
    "idc",
    ["Pilar", "Puntaje 2026", "Cambio frente a 2025", "Posición 2026"],
    [[r[0], es(r[1], 2), es(r[2]), int(r[3])] for r in ic.itertuples(index=False)],
)
emp = pd.read_csv("tablas/t_tejido_empresarial.csv", index_col=0).iloc[:, 0]
tot = emp.sum()
add(
    "empresas",
    ["Sección CIIU", "Empresas", "Participación (%)"],
    [[i, es(v, 0), es(v / tot * 100)] for i, v in emp.items()] + [["Total", es(tot, 0), "100,0"]],
)
lb = pd.read_csv("tablas/t_laboral_region.csv", index_col=0)
ly = [2019, 2021, 2022, 2023, 2024, 2025]
add(
    "laboral",
    ["Indicador"] + [str(y) for y in ly],
    [
        [c.replace("Región", "Orinoquía-Amazonía").replace("Nacional", "Colombia")]
        + [es(lb.loc[y, c]) for y in ly]
        for c in lb.columns
    ],
)
ipm = pd.read_csv("tablas/t_ipm.csv", index_col=0)
add(
    "ipm",
    ["Año", "Vichada", "Cabeceras", "Centros poblados y rural disperso", "Orinoquía-Amazonía", "Colombia"],
    [
        [
            int(i),
            es(r["Total"]),
            es(r["Cabeceras"]),
            es(r["Centros poblados y rural disperso"]),
            es(r["Orinoquía-Amazonía"]),
            es(r["Nacional"]),
        ]
        for i, r in ipm.iterrows()
    ],
)
pv = pd.read_csv("tablas/t_ipm_privaciones.csv")
add(
    "ipm_priv",
    ["Privación", "Total 2024", "Total 2025", "Cabeceras 2025", "Rural 2025"],
    [[r[0]] + [es(v) for v in r[1:]] for r in pv.itertuples(index=False)],
)
ed = pd.read_csv("tablas/t_educacion.csv", index_col=0)
ec = ["2019", "2021", "2022", "2023", "2024"]
rows = [
    k
    for k in ed.index
    if k.startswith(("Neta", "Deserción total", "Repitencia total", "Aprobación total", "Reprobación total"))
]
add("educ", ["Indicador (%)"] + ec, [[k.capitalize()] + [es(ed.loc[k, c]) for c in ec] for k in rows])
sp = pd.read_csv("tablas/t_servicios_publicos.csv")
add(
    "servicios",
    ["Servicio", "Año", "Vichada (%)", "Colombia (%)"],
    [[r.servicio, int(r.anio), es(r.dep), es(r.Colombia)] for r in sp.itertuples()],
)
tu = pd.read_csv("tablas/t_turismo.csv", index_col=0)
add("turismo", ["Indicador"] + list(tu.columns), [[i] + [es(v, 0) for v in r] for i, r in tu.iterrows()])
gv = pd.read_csv("tablas/t_violencia_genero.csv")
gv = gv[gv.anio >= 2021]
add(
    "genero",
    ["Delito", "Año", "Mujeres", "Hombres", "Mujeres (%)"],
    [
        [
            r.delito,
            str(int(r.anio)) + ("*" if r.anio == 2026 else ""),
            es(r.mujeres, 0),
            es(r.hombres, 0),
            es(r.pct_mujeres),
        ]
        for r in gv.itertuples()
    ],
)
vh = pd.read_csv("tablas/t_victimas_hecho.csv")
tot = vh.per_ocu.sum()
nm = {
    "Acto terrorista / Atentados / Combates / Enfrentamientos / Hostigamientos": "Actos terroristas, combates y hostigamientos",
    "Delitos contra la libertad y la integridad sexual en desarrollo del conflicto armado": "Delitos contra la libertad y la integridad sexual",
    "Vinculación de Niños Niñas y Adolescentes a Actividades Relacionadas con grupos armados": "Vinculación de niños, niñas y adolescentes",
    "Minas Antipersonal, Munición sin Explotar y Artefacto Explosivo improvisado": "Minas antipersonal y munición sin explotar",
    "Perdida de Bienes Muebles o Inmuebles": "Pérdida de bienes muebles o inmuebles",
    "Sin informacion": "Sin información",
    "Lesiones Personales Fisicas": "Lesiones personales físicas",
    "Lesiones Personales Psicologicas": "Lesiones personales psicológicas",
    "Abandono o despojo forzado de tierras": "Abandono o despojo forzado de tierras",
}
add(
    "victimas",
    ["Hecho victimizante", "Personas", "Participación (%)"],
    [[nm.get(r.hecho, r.hecho), es(r.per_ocu, 0), es(r.per_ocu / tot * 100)] for r in vh.itertuples()],
)
mv = pd.read_csv("tablas/t_victimas_municipio.csv")
tot = mv.registros.sum()
add(
    "vic_mun",
    ["Municipio", "Registros", "Participación (%)"],
    [[r.nombre, es(r.registros, 0), es(r.registros / tot * 100)] for r in mv.itertuples()],
)
json.dump(T, open("documento/tablas_apa.json", "w"), ensure_ascii=False, indent=1)
print(len(T))
for k in ["pib_act", "oec", "idf", "sgp", "fin_mun"]:
    print(k, T[k]["rows"][:3])
