# Construye tablas APA formateadas (coma decimal, punto de miles) en tablas_apa.json
import json, pandas as pd, numpy as np

T3 = "tablas3/"
T2 = "tablas/"


def es(v, d=1):
    if v is None or (isinstance(v, float) and np.isnan(v)):
        return "n.d."
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


out = {}


def add(key, header, rows, align=None):
    out[key] = {"header": header, "rows": rows}


# 1. PIB por ramas (valores)
v = pd.read_csv(T3 + "t_pib_va_ramas_corrientes.csv", index_col=0)
add(
    "pib_valores",
    ["Actividad económica"] + list(v.columns),
    [[i] + [es(x, 1) for x in r] for i, r in v.iterrows()],
)
s = pd.read_csv(T3 + "t_pib_participacion_ramas.csv", index_col=0)
add(
    "pib_part",
    ["Actividad económica"] + list(s.columns),
    [[i] + [es(x, 1) for x in r] for i, r in s.iterrows()],
)
p = pd.read_csv(T3 + "t_pib_peso_meta_en_nacional_ramas.csv", index_col=0)[
    ["2019", "2022", "2023", "2024p", "2025pr"]
]
add(
    "pib_peso",
    ["Actividad económica"] + list(p.columns),
    [[i] + [es(x, 2) for x in r] for i, r in p.iterrows()],
)
g = pd.read_csv(T2 + "pib_meta_crecimiento_actividad.csv").set_index("actividad")
gc = list(g.columns[-6:])
g = g[gc]
g.columns = ["2020", "2021", "2022", "2023", "2024p", "2025pr"]
add(
    "pib_crec",
    ["Actividad económica"] + list(g.columns),
    [[i] + [es(x, 1) for x in r] for i, r in g.iterrows()],
)
c = pd.read_csv(T3 + "t_cultivos_principales.csv")
add(
    "cultivos",
    ["Cultivo", "2023", "2024", "2025"],
    [[r.Cultivo] + [es(r[y] / 1000, 1) for y in ["2023", "2024", "2025"]] for _, r in c.iterrows()],
)
# IPC
d = pd.read_csv(T3 + "t_ipc_divisiones_villavicencio_nov2026.csv", index_col=0)
add(
    "ipc_div",
    [
        "División de gasto",
        "Villavicencio año corrido",
        "Nacional año corrido",
        "Villavicencio anual",
        "Nacional anual",
    ],
    [[i.capitalize().replace(" y ", " y ")] + [es(x, 2) for x in r] for i, r in d.iterrows()],
)
# Comercio
for k, f in [
    ("export15", "exportaciones_productos_mincit.csv"),
    ("import15", "importaciones_productos_mincit.csv"),
]:
    e = pd.read_csv(T3 + f)
    add(
        k,
        ["Partida", "Producto", "2023", "2024", "2025", "Ene-sep 2025", "Ene-sep 2026"],
        [
            [("" if pd.isna(r.partida) else str(r.partida).split(".")[0].zfill(4)), r.producto]
            + [es(r[y], 0) for y in ["2023", "2024", "2025", "ene_sep_2025", "ene_sep_2026"]]
            for _, r in e.iterrows()
        ],
    )
gr = pd.read_csv(T3 + "comercio_grupos_mincit.csv")
for k, fl in [("export_grupos", "X"), ("import_grupos", "M")]:
    q = gr[gr.flujo == fl]
    add(
        k,
        [
            "Grupo",
            "2024",
            "2025",
            "Var. % 2025",
            "Part. % 2025",
            "Ene-sep 2025",
            "Ene-sep 2026",
            "Var. % 2026",
        ],
        [
            [
                r.grupo,
                es(r["2024"], 0),
                es(r["2025"], 0),
                es(r.var_2025),
                es(r.part_2025),
                es(r.ene_sep_2025, 0),
                es(r.ene_sep_2026, 0),
                es(r.var_2026),
            ]
            for _, r in q.iterrows()
        ],
    )
# Finanzas Gobernación OEC
o = pd.read_csv(T3 + "t_oec_gobernacion_2015_2024.csv", index_col=0)[
    ["2019", "2020", "2021", "2022", "2023", "2024"]
]
add("oec_gob", ["Concepto"] + list(o.columns), [[i] + [es(x, 0) for x in r] for i, r in o.iterrows()])
i_ = pd.read_csv(T3 + "t_idf_componentes.csv", index_col=0)
add("idf", ["Componente"] + list(i_.columns), [[i] + [es(x, 1) for x in r] for i, r in i_.iterrows()])
iv = pd.read_csv(T3 + "t_inversion_sectores_gobernacion.csv", index_col=0)[["2016", "2017", "2018", "2020"]]
iv.index = [
    x.replace(" (sin incluir proyectos de vis)", "").replace(
        " (sin incluir proyectos de vivienda de interés social)", ""
    )
    for x in iv.index
]
iv = iv.sort_values("2020", ascending=False)
add("inv_sec", ["Sector"] + list(iv.columns), [[i] + [es(x, 1) for x in r] for i, r in iv.iterrows()])
sg = pd.read_csv(T3 + "t_sgp_gobernacion.csv", index_col=0)
add(
    "sgp",
    ["Sector"] + list(sg.columns),
    [[i.replace(" - Asignaciones Especiales", "")] + [es(x, 1) for x in r] for i, r in sg.iterrows()],
)
m = pd.read_csv(T3 + "t_finanzas_municipios_2025.csv", index_col=0)
m.columns = [c.strip() for c in m.columns]
add(
    "mun_fin",
    [
        "Municipio",
        "Ingresos totales",
        "Tributarios",
        "Predial",
        "Industria y comercio",
        "Regalías",
        "Gastos totales",
        "Funciona- miento",
        "Déficit o superávit",
    ],
    [
        [i]
        + [
            es(r[c] / 1000, 1)
            for c in [
                "INGRESOS TOTALES",
                "Ingresos tributarios",
                "Predial",
                "Industria y comercio",
                "Regalías",
                "GASTOS TOTALES",
                "Gastos de funcionamiento",
                "Déficit o Superávit Total",
            ]
        ]
        for i, r in m.iterrows()
    ],
)
# Competitividad
ip = pd.read_csv(T3 + "t_idc_pilares_meta_2026.csv")
add(
    "idc_pil",
    ["Pilar", "Posición 2026 (entre 33)"],
    [[r.Pilar, str(r["Posición 2026 (entre 33)"])] for _, r in ip.iterrows()],
)
te = pd.read_csv(T3 + "tejido_empresarial_mincit.csv")
add(
    "tejido",
    ["Sección CIIU", "Actividad", "Empresas"],
    [[("" if pd.isna(r.seccion) else r.seccion), r.actividad, es(r.empresas, 0)] for _, r in te.iterrows()]
    + [["", "Total", es(te.empresas.sum(), 0)]],
)
# Laboral
l = pd.read_csv(T3 + "t_laboral_meta_2015_2025.csv", index_col=0).loc[2019:2025]
add(
    "laboral",
    [
        "Año",
        "TGP Meta",
        "TO Meta",
        "TD Meta",
        "TGP 23 dptos.",
        "TO 23 dptos.",
        "TD 23 dptos.",
        "Ocupados (miles)",
        "Desocupados (miles)",
    ],
    [[str(i)] + [es(x) for x in r.values[:8]] for i, r in l.iterrows()],
)
z = pd.read_csv(T3 + "t_laboral_zona_2025.csv", index_col=0)
add(
    "lab_zona",
    ["Indicador", "Cabeceras", "Centros poblados y rural disperso"],
    [
        [{"TGP": "Tasa global de participación", "TO": "Tasa de ocupación", "TD": "Tasa de desempleo"}[i]]
        + [es(x) for x in r]
        for i, r in z.iterrows()
    ],
)
ra = pd.read_csv(T3 + "t_ocupados_rama_2019_2025.csv", index_col=0)
add(
    "ocu_rama",
    ["Rama de actividad", "2019", "2022", "2023", "2024", "2025", "Var. % 2025", "Part. % 2025"],
    [
        [i]
        + [es(r[c]) for c in ["2019", "2022", "2023", "2024", "2025", "Var. 2025/2024 (%)", "Part. 2025 (%)"]]
        for i, r in ra.iterrows()
    ],
)
# Pobreza
pdp = pd.read_csv(T3 + "t_pobreza_departamentos.csv", index_col=0)
add(
    "pob_dep",
    ["Departamento", "Pobreza 2024", "Pobreza 2025", "Extrema 2024", "Extrema 2025", "Gini 2025"],
    [
        [
            i,
            es(r["Pobreza 2024"]),
            es(r["Pobreza 2025"]),
            es(r["Extrema 2024"]),
            es(r["Extrema 2025"]),
            es(r["Gini 2025"], 3),
        ]
        for i, r in pdp.iterrows()
    ],
)
pm = pd.read_csv(T3 + "t_pobreza_meta_2021_2025.csv", index_col=0)
fm = {
    "Gini": 3,
    "Ingreso per cápita (pesos)": 0,
    "Ingreso per cápita nacional (pesos)": 0,
    "Línea de pobreza (pesos)": 0,
    "Línea de pobreza extrema (pesos)": 0,
    "Personas pobres (miles)": 0,
    "Personas en extrema (miles)": 0,
}
add(
    "pob_meta",
    ["Indicador"] + list(pm.columns),
    [[i] + [es(x, fm.get(i, 1)) for x in r] for i, r in pm.iterrows()],
)
pv = pd.read_csv(T3 + "t_ipm_privaciones.csv", index_col=0).sort_values("Total 2025", ascending=False)
add(
    "ipm_priv",
    ["Privación", "Total 2018", "Total 2024", "Total 2025", "Cabecera 2025", "Rural 2025"],
    [[i] + [es(x) for x in r] for i, r in pv.iterrows()],
)
ia = pd.read_csv(T3 + "t_ipm_agregados_2018_2025.csv", index_col=0)
add(
    "ipm_agg",
    ["Indicador"] + list(ia.columns),
    [
        [i.replace("segun", "según").replace("indice", "Índice")] + [es(x) for x in r]
        for i, r in ia.iterrows()
    ],
)
nb = pd.read_csv(T3 + "t_nbi_2018.csv")
nbp = nb.pivot(index="Indicador", columns="terr", values="2018")
add(
    "nbi",
    ["Indicador (censo 2018)", "Meta", "Colombia"],
    [
        [
            i.replace("indice", "Índice")
            .replace("Poblacion", "Población")
            .replace("critico", "crítico")
            .replace("economica", "económica"),
            es(r["Meta"], 2),
            es(r["Colombia"], 2),
        ]
        for i, r in nbp.iterrows()
    ],
)
# Educación
cv = pd.read_csv(T3 + "t_cobertura_nivel_2019_2024.csv", header=0)
cv.columns = ["Tipo", "Nivel"] + list(cv.columns[2:])
add(
    "cobertura",
    ["Tipo", "Nivel", "2019", "2020", "2021", "2022", "2023", "2024"],
    [
        [r.Tipo, r.Nivel] + [es(r[y]) for y in ["2019", "2020", "2021", "2022", "2023", "2024"]]
        for _, r in cv.iterrows()
    ],
)
tr = pd.read_csv(T3 + "t_trayectoria_escolar_2019_2024.csv", index_col=0)
tr = tr.drop(index=["Población 5-16 años"])
add("trayectoria", ["Indicador"] + list(tr.columns), [[i] + [es(x, 2) for x in r] for i, r in tr.iterrows()])
s11 = pd.read_csv(T3 + "t_saber11.csv")
add(
    "saber",
    ["Área", "Territorio", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022"],
    [
        [r.Indicador.replace("Puntaje promedio Pruebas Saber 11 - ", ""), r.terr]
        + [es(r[y]) for y in ["2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022"]]
        for _, r in s11.iterrows()
    ],
)
su = pd.read_csv(T3 + "t_educacion_superior.csv")
add(
    "superior",
    ["Indicador", "Territorio", "2019", "2020", "2021", "2022", "2023", "2024"],
    [
        [
            r.Indicador.replace(
                "Tasa de tránsito inmediato a la educación superior", "Tránsito inmediato a superior"
            ),
            r.terr,
        ]
        + [es(r[y]) for y in ["2019", "2020", "2021", "2022", "2023", "2024"]]
        for _, r in su.iterrows()
    ],
)
# Salud
af = pd.read_csv(T2 + "afiliacion_salud_meta.csv")
add(
    "afiliacion",
    ["Año", "Contributivo", "Subsidiado", "Especiales", "Total"],
    [
        [
            str(r.anio),
            es(r["Afiliados al régimen contributivo"], 0),
            es(r["Afiliados al régimen subsidado"], 0),
            es(r["Afiliados a regímenes especiales"], 0),
            es(
                r["Afiliados al régimen contributivo"]
                + r["Afiliados al régimen subsidado"]
                + r["Afiliados a regímenes especiales"],
                0,
            ),
        ]
        for _, r in af.iterrows()
    ],
)
sr = pd.read_csv(T3 + "t_salud_resumen.csv", index_col=0)
add(
    "salud",
    ["Indicador", "Año", "Meta 2018", "Meta último año", "Colombia último año"],
    [
        [
            r.Indicador,
            str(r["Año"]),
            es(r["Meta 2018"]),
            es(r["Meta último año"]),
            es(r["Colombia último año"]),
        ]
        for _, r in sr.iterrows()
    ],
)
nac = pd.read_csv(T2 + "nacimientos_meta_edad_madre.csv")
add(
    "nacimientos",
    [
        "Año",
        "Nacimientos Meta",
        "Madres 10-14",
        "Madres 15-19",
        "% adolescentes Meta",
        "Nacimientos país",
        "% adolescentes país",
    ],
    [
        [
            str(r.anio) + ("pr" if r.anio == 2025 else ""),
            es(r.meta_total, 0),
            es(r.meta_10_14, 0),
            es(r.meta_15_19, 0),
            es(r.meta_pct_adolescentes),
            es(r.nac_total, 0),
            es(r.nac_pct_adolescentes),
        ]
        for _, r in nac.iterrows()
    ],
)
# Vivienda y servicios
vv = pd.read_csv(T3 + "t_td_vivienda.csv")


def vrow(ind, label, y, d=1):
    a = vv[(vv.Indicador == ind) & (vv.terr == "Meta")]
    b = vv[(vv.Indicador == ind) & (vv.terr == "Colombia")]
    return [
        label,
        str(y),
        es(a[str(y)].values[0], d) if len(a) else "n.d.",
        es(b[str(y)].values[0], d) if len(b) and not pd.isna(b[str(y)].values[0]) else "n.d.",
    ]


rows = [
    vrow("Cobertura de energia eléctrica total", "Energía eléctrica, total", 2024),
    vrow("Cobertura de energia eléctrica urbana", "Energía eléctrica, urbana", 2024),
    vrow("Cobertura de energía eléctrica rural", "Energía eléctrica, rural", 2024),
    vrow("Cobertura de acueducto (REC)", "Acueducto, total", 2023),
    vrow("Cobertura de acueducto urbana (REC)", "Acueducto, urbana", 2023),
    vrow("Cobertura de acueducto rural (REC)", "Acueducto, rural", 2023),
    vrow("Cobertura de alcantarillado (REC)", "Alcantarillado, total", 2023),
    vrow("Cobertura de alcantarillado urbana (REC)", "Alcantarillado, urbana", 2023),
    vrow("Cobertura de alcantarillado rural (REC)", "Alcantarillado, rural", 2023),
    vrow("Cobertura de aseo (REC)", "Aseo, total", 2023),
    vrow("Cobertura de aseo urbana (REC)", "Aseo, urbana", 2023),
    vrow("Cobertura de aseo rural (REC)", "Aseo, rural", 2023),
    vrow("Cobertura de Gas Natural (Censo)", "Gas natural (censo)", 2018),
    vrow("Cobertura de Internet (Censo)", "Internet (censo)", 2018),
    vrow("Penetración de acceso fijo a Internet", "Accesos fijos a internet por 100 hab.", 2025),
]
add("servicios", ["Servicio", "Año", "Meta", "Colombia"], rows)
dr = [
    vrow("Déficit habitacional total", "Déficit habitacional total", y) + []
    for y in [2018, 2020, 2022, 2023, 2024]
]
add(
    "deficit",
    ["Indicador", "Año", "Meta", "Colombia"],
    dr
    + [
        vrow("Déficit habitacional en cabeceras municipales", "Déficit en cabeceras", 2024),
        vrow(
            "Déficit habitacional en centros poblados y rural disperso",
            "Déficit en centros poblados y rural disperso",
            2024,
        ),
    ],
)
# Turismo
tu = pd.read_csv(T3 + "turismo_mincit.csv")
add(
    "turismo",
    ["Indicador", "2024", "2025", "Var. %", "Ene-sep 2025", "Ene-sep 2026", "Var. %"],
    [
        [
            r.indicador,
            es(r["2024"], 0),
            es(r["2025"], 0),
            es(r.var_2025),
            es(r.ene_sep_2025, 0),
            es(r.ene_sep_2026, 0),
            es(r.var_2026),
        ]
        for _, r in tu.iterrows()
    ],
)
# Seguridad
se = pd.read_csv(T3 + "t_seguridad_2022_2025.csv")
add(
    "seguridad",
    ["Delito (tasa por 100.000 hab.)", "Territorio", "2022", "2023", "2024", "2025"],
    [
        [r.Indicador.replace("Tasa de ", "").replace(" por cada 100.000 habitantes", "").capitalize(), r.terr]
        + [es(r[y]) for y in ["2022", "2023", "2024", "2025"]]
        for _, r in se.iterrows()
    ],
)
# Género
vg = pd.read_csv(T2 + "violencia_genero_meta_policia.csv")
vg = vg[vg.anio >= 2019]
add(
    "genero_viol",
    ["Delito", "Año", "Mujeres", "Hombres", "% mujeres"],
    [
        [
            r.delito,
            str(r.anio) + ("*" if r.anio == 2026 else ""),
            es(r.mujeres, 0),
            es(r.hombres, 0),
            es(r.pct_mujeres),
        ]
        for _, r in vg.iterrows()
    ],
)
bg = pd.read_csv(T2 + "brechas_genero_meta_2025.csv")
add(
    "genero_brechas",
    ["Indicador (2025)", "Mujeres", "Hombres", "Brecha (p.p.)"],
    [[r.ind, es(r.M), es(r.H), es(r.M - r.H)] for _, r in bg.iterrows()],
)
# Conflicto
vh = pd.read_csv(T2 + "victimas_meta_hecho_ruv.csv")
vh["hecho"] = (
    vh.hecho.str.replace("Nióos Nióas", "Niños, Niñas")
    .str.replace("Sin informacion", "Sin información")
    .str.replace("Perdida", "Pérdida")
    .str.replace("Fisicas", "físicas")
    .str.replace("Psicologicas", "psicológicas")
)
add(
    "vict_hecho",
    ["Hecho victimizante", "Personas", "Eventos"],
    [[r.hecho, es(r.per_ocu, 0), es(r.eventos, 0)] for _, r in vh.iterrows()],
)
vm = pd.read_csv(T2 + "victimas_meta_municipio_ruv.csv").sort_values("personas_ocurrencia", ascending=False)
add(
    "vict_mun",
    ["Municipio", "Registros de víctimas", "PDET"],
    [[r.ciudad_municipio, es(r.personas_ocurrencia, 0), "Sí" if r.pdet else "No"] for _, r in vm.iterrows()],
)
pz = pd.read_csv(T3 + "t_td_paz.csv")
pz = pz[
    (pz.terr == "Meta")
    & pz.Indicador.isin(
        [
            "Hectáreas de cultivo de coca",
            "Eventos de Minas Antipersonal",
            "Personas en proceso de reincorporación",
            "Víctimas por ocurrencia",
            "Iniciativas PDET con ruta de implementación activada",
            "Iniciativas PDET sin ruta de implementación",
        ]
    )
]
add(
    "paz",
    ["Indicador", "2022", "2023", "2024", "2025"],
    [
        [r.Indicador]
        + [es(r[y], 0) if not pd.isna(r[y]) else "n.d." for y in ["2022", "2023", "2024", "2025"]]
        for _, r in pz.iterrows()
    ],
)
dm = pd.read_csv(T3 + "t_demografia.csv")
dm = dm[dm.terr == "Meta"]
keep = [
    "Población total de hombres",
    "Población total de mujeres",
    "Población urbana",
    "Población rural",
    "Población menor de 15 años",
    "Población de 60 años y más",
    "Índice de envejecimiento",
    "Tasa de dependencia",
    "Población indígena",
    "Población negra, mulata, afrocolombiana, raizal, o palenquera",
]
dm = dm.set_index("Indicador").loc[[k for k in keep if k in dm.Indicador.values]]
add(
    "demografia",
    ["Indicador", "2018", "2020", "2022", "2024", "2025", "2026"],
    [
        [i]
        + [
            es(r[y], 1 if "Índice" in i or "Tasa" in i else 0)
            for y in ["2018", "2020", "2022", "2024", "2025", "2026"]
        ]
        for i, r in dm.iterrows()
    ],
)
json.dump(out, open("tablas_apa.json", "w"), ensure_ascii=False, indent=0)
print(len(out), "tablas")
[print(k, len(v["rows"])) for k, v in out.items()]
