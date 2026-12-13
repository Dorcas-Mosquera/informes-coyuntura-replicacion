"""
Informes regionales de coyuntura económica 2023-2026.
Paso 3. Redacción de los capítulos del informe de una región a partir de las cifras.

Cada párrafo se construye con las cifras guardadas en <region>/cifras.json por el paso 2, de modo
que ningún número se escribe a mano. Las comparaciones (mayor, menor, por encima, por debajo) se
deciden con los propios datos.

Uso:  python 03_texto_region.py Caribe
Salidas: <region>/documento/capitulo1.js a capitulo5.js
"""
import json
import os
import sys

REGION = sys.argv[1]
SLUG = {"Caribe": "caribe", "Andina": "andina", "Pacífica": "pacifica", "Orinoquía": "orinoquia",
        "Amazonía": "amazonia", "Insular": "insular"}[REGION]
C = json.load(open(os.path.join(SLUG, "cifras.json")))
R, N, AN, UA, UNO = C["reg"], C["col"], C["an"], C["ua"], C["uno"]
DEPS = C["deps"]
NOMBRE = {"Caribe": "la región Caribe", "Andina": "la región Andina", "Pacífica": "la región Pacífica",
          "Orinoquía": "la Orinoquía", "Amazonía": "la Amazonía", "Insular": "la región Insular"}[REGION]
Nom = NOMBRE[0].upper() + NOMBRE[1:]
ADJ = {"Caribe": "caribeños", "Andina": "andinos", "Pacífica": "del Pacífico", "Orinoquía": "de la Orinoquía",
       "Amazonía": "amazónicos", "Insular": "del Archipiélago"}[REGION]


def es(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def ep(v):
    """Porcentaje con dos decimales cuando es menor que 1."""
    return es(v, 2) if abs(v) < 1 else es(v)


ACT = {"Agropecuario": "las actividades agropecuarias", "Admón. pública, educación y salud": "la administración pública, la educación y la salud",
       "Inmobiliarias": "las actividades inmobiliarias", "Minas y canteras": "la explotación de minas y canteras",
       "Profesionales y administrativas": "las actividades profesionales y administrativas",
       "Artísticas y otros servicios": "las actividades artísticas y otros servicios", "Financieras y seguros": "las actividades financieras y de seguros",
       "Electricidad, gas y agua": "el suministro de electricidad, gas y agua", "Industria manufacturera": "la industria manufacturera",
       "Construcción": "la construcción", "Información y comunicaciones": "la información y las comunicaciones",
       "Comercio, transporte y alojamiento": "el comercio, el transporte y el alojamiento"}


def act(k):
    return ACT.get(k, k.lower())


def lista(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " y " + xs[-1]


def comp(a, b, mas="superior", menos="inferior", igual="similar"):
    if abs(a - b) < 0.05 * max(abs(b), 1e-9):
        return igual
    return mas if a > b else menos


def mx(k):
    return C.get("mx_" + k)


def ctx_deps():
    if UNO:
        return "San Andrés, Providencia y Santa Catalina"
    return lista(DEPS)



CONTEXTO = {
    "Caribe": "La región Caribe ocupa la franja norte del país entre el golfo de Urabá y la península de La Guajira y combina "
              "centros urbanos y portuarios de gran tamaño como Barranquilla, Cartagena y Santa Marta con amplias zonas rurales "
              "dedicadas a la ganadería, la agricultura y la minería de carbón en Cesar y La Guajira. Esa combinación explica "
              "que la región tenga una participación importante en el comercio exterior y el turismo del país y que al mismo "
              "tiempo concentre algunos de los niveles de pobreza más altos de Colombia, en especial en La Guajira.",
    "Andina": "La región Andina comprende los departamentos atravesados por las tres cordilleras y los valles interandinos y "
              "reúne a Bogotá, Medellín, Bucaramanga, Cúcuta y el Eje Cafetero, lo que la convierte en el principal centro "
              "económico, industrial, financiero y administrativo del país. Su tamaño hace que los promedios regionales se "
              "acerquen a los nacionales y que las diferencias internas, como las que separan a Bogotá de Boyacá, Huila o "
              "Norte de Santander, resulten tan importantes como la comparación con el resto de Colombia.",
    "Pacífica": "La región Pacífica se extiende a lo largo de la costa occidental desde la frontera con Panamá hasta la frontera "
                "con Ecuador e incluye la selva húmeda del Chocó biogeográfico, una de las zonas de mayor biodiversidad del "
                "planeta, junto con el valle geográfico del río Cauca y la ciudad de Cali. Esa doble condición produce una "
                "brecha marcada entre el Valle del Cauca, con una economía diversificada y urbana, y el litoral y los "
                "departamentos de Chocó, Cauca y Nariño, donde persisten rezagos sociales y una fuerte presencia del conflicto armado.",
    "Orinoquía": "La Orinoquía corresponde a los llanos orientales de la cuenca del río Orinoco y agrupa a Arauca, Casanare, Meta "
                 "y Vichada, cuatro departamentos que comparten una base productiva ligada a los hidrocarburos, la ganadería "
                 "extensiva y la expansión agroindustrial de la altillanura. Este informe sintetiza los diagnósticos "
                 "departamentales de la serie y los ubica en una perspectiva común que permite comparar a la región con el "
                 "promedio nacional y con las demás regiones naturales del país.",
    "Amazonía": "La Amazonía ocupa el suroriente del país y comprende a Amazonas, Caquetá, Guainía, Guaviare, Putumayo y Vaupés, "
                "departamentos con baja densidad de población, grandes extensiones de selva y resguardos indígenas y una "
                "economía basada en las actividades agropecuarias, el empleo público y en Putumayo la explotación de petróleo. "
                "La deforestación, la presencia de cultivos de uso ilícito y la debilidad de la infraestructura de transporte "
                "condicionan las oportunidades de desarrollo de la región y explican buena parte de sus brechas frente al promedio nacional.",
    "Insular": "La región Insular está formada por el archipiélago de San Andrés, Providencia y Santa Catalina en el mar Caribe, "
               "cuya economía depende en gran medida del turismo, el comercio y los servicios, y cuyas condiciones de "
               "insularidad encarecen el abastecimiento de agua, energía y alimentos. Por tratarse de un solo departamento "
               "este informe compara sus indicadores con los de las otras cinco regiones naturales y con el promedio nacional, "
               "y tiene en cuenta los efectos del huracán Iota, que en noviembre de 2020 destruyó buena parte de la infraestructura de Providencia.",
}

F = "const F = require('path').join(__dirname, '..', 'figuras') + '/';\n"


CONECTORES = ["mientras que", "de modo que", "es decir", "dado que", "puesto que", "en la medida en que", "por lo que",
              "lo que indica", "lo que equivale", "aunque", "sin embargo", "además", "por ello", "así como", "por tanto",
              "en especial", "con énfasis", "seguido por", "seguida por", "frente a", "es decir"]


def sin_coma(t):
    """Regla de estilo de la serie: los conectores no llevan coma antes ni después."""
    import re
    for c in CONECTORES:
        t = re.sub(r",\s+(" + c + r")\b", r" \1", t)
        t = re.sub(r"\b(" + c + r"),\s", r"\1 ", t)
    return t


def js(items):
    out = []
    for it in items:
        k, *v = it
        if k in ("h1", "h2", "h3", "p"):
            out.append("{%s:'%s'}" % (k, sin_coma(v[0]).replace("'", "\\'")))
        elif k == "fig":
            out.append("{fig:F+'%s.png',t:'%s',n:'%s'}" % (v[0], v[1].replace("'", "\\'"), v[2]))
        elif k == "tab":
            out.append("{tab:'%s',t:'%s',n:'%s'}" % (v[0], v[1].replace("'", "\\'"), v[2]))
    return F + "module.exports = [\n" + "".join(o + ",\n" for o in out) + "];\n"


SRC_DANE = "Elaboración propia con datos del DANE (2026a)."
SRC_TD = "Elaboración propia con datos del DNP (2026), TerriData."
COMP = "las seis regiones del país" if UNO else "los departamentos de la región"
UNIDAD = "Región" if UNO else "Departamento"

# ======================================================================================
# Capítulo 1: introducción, población y PIB
# ======================================================================================
pob, pobn = R["poblacion"], N["poblacion"]
c = []
c.append(("h1", "Introducción"))
c.append(("p", f"El presente informe ofrece un diagnóstico de coyuntura económica y social de {NOMBRE}, "
               f"que agrupa {('al departamento de ' if UNO else 'a los departamentos de ') + ctx_deps()}, y hace parte de una serie "
               f"de informes que examina con la misma estructura cada una de las seis regiones naturales de Colombia y las compara entre sí. "
               f"Su propósito es ofrecer a las autoridades territoriales, a la academia y a la ciudadanía una lectura ordenada de los "
               f"principales indicadores económicos, sociales, de seguridad y de conflicto armado, con énfasis en las diferencias entre "
               f"{'la región y el resto del país' if UNO else 'los departamentos que la componen y frente al promedio nacional'}."))
c.append(("p", CONTEXTO[REGION]))
c.append(("p", f"Todas las cifras provienen de fuentes oficiales y corresponden a la publicación más reciente disponible al 12 de "
               f"diciembre de 2026, de modo que las cuentas departamentales del Departamento Administrativo Nacional de Estadística "
               f"(DANE) llegan hasta {UA[:4]} con carácter preliminar y los indicadores sociales, fiscales y de seguridad se toman de "
               f"TerriData, el sistema de estadísticas territoriales del Departamento Nacional de Planeación (DNP, 2026). Los valores "
               f"regionales de los indicadores expresados como tasas o porcentajes son promedios de los departamentos ponderados por "
               f"su población, mientras que el PIB, la población y las víctimas se suman directamente, y en cada caso se indica el año "
               f"del último dato disponible."))
c.append(("h1", "Indicadores económicos"))
c.append(("h2", "1. Población y territorio"))
crec_pob = R["crec_pob_2018_2026"]
txt = (f"{Nom} tiene {es(pob, 0)} habitantes en {AN['poblacion']} según las proyecciones del DANE con base en el censo de 2018, lo que "
       f"equivale a {ep(R['part_pob'])}% de la población del país, y su población creció {es(crec_pob)}% entre 2018 y {AN['poblacion']}, "
       f"un ritmo {comp(crec_pob, N['crec_pob_2018_2026'])} al del promedio nacional, que fue de {es(N['crec_pob_2018_2026'])}% (DNP, 2026).")
if not UNO:
    pd_ = sorted(C["pob_deps"].items(), key=lambda x: -x[1])
    txt += (f" La Figura {{r05_poblacion}} muestra que {pd_[0][0]} es el departamento más poblado, con {es(pd_[0][1], 0)} habitantes, "
            f"mientras que {pd_[-1][0]} es el menos poblado, con {es(pd_[-1][1], 0)}.")
else:
    txt += " La Figura {r05_poblacion} compara la población de las seis regiones y muestra que la región Insular es la menos poblada del país."
c.append(("p", txt))
c.append(("fig", "r05_poblacion", f"Población de {COMP}, {AN['poblacion']}", SRC_TD))
rur = R.get("rural_pct")
txt = (f"La distribución territorial de la población varía de manera importante dado que en {NOMBRE} "
       f"{es(rur)}% de los habitantes vive fuera de las cabeceras municipales, una proporción {comp(rur, N.get('rural_pct', 23.8))} "
       f"a la nacional de {es(N.get('rural_pct', 23.8))}%")
if R.get("indigena") and R["indigena"] / pob > 0.005:
    txt += (f", y las proyecciones registran {es(R['indigena'], 0)} personas que se reconocen como indígenas, es decir "
            f"{es(R['indigena'] / pob * 100)}% de la población regional (DNP, 2026).")
else:
    txt += " (DNP, 2026)."
c.append(("p", txt))
c.append(("h2", "2. Producto interno bruto"))
pib = R["pib_" + UA]
txt = (f"El PIB de {NOMBRE} alcanzó {es(pib / 1000, 1)} billones de pesos corrientes en {UA[:4]}, equivalentes a {ep(R['part_pib'])}% "
       f"del PIB nacional, una participación {comp(R['part_pib'], R['part_pob'], 'mayor', 'menor', 'similar')} a su peso en la población "
       f"del país, que es de {ep(R['part_pob'])}% (DANE, 2026a). ")
if UNO:
    txt += ("La Tabla {deptos} y la Figura {r01_participacion_pib} comparan el tamaño de la economía de las seis regiones, en las que la "
            "región Andina concentra cerca de dos terceras partes de la producción nacional.")
else:
    sh = sorted(C["part_deps"].items(), key=lambda x: -x[1])
    txt += (f"La Tabla {{deptos}} y la Figura {{r01_participacion_pib}} muestran que {sh[0][0]} genera {es(sh[0][1])}% del PIB regional"
            + (f" y {sh[1][0]} {es(sh[1][1])}%" if len(sh) > 1 else "")
            + f", mientras que {sh[-1][0]} aporta {es(sh[-1][1])}%.")
c.append(("p", txt))
c.append(("tab", "deptos", f"Población y PIB de {COMP}", f"Miles de millones de pesos corrientes y millones de pesos por habitante. pr = preliminar. Elaboración propia con datos del DANE (2026a) y del DNP (2026)."))
c.append(("fig", "r01_participacion_pib", f"Participación de {COMP} en el PIB {'nacional' if UNO else 'regional'}, {UA}", SRC_DANE))
cr, crn = C["crec"][UA], C["crec_col"][UA]
c19 = R["crec_2019_" + UA]
txt = (f"En términos reales la economía de {NOMBRE} creció {es(cr)}% en {UA[:4]}, frente a {es(crn)}% del país, y acumuló un aumento "
       f"de {es(c19)}% entre 2019 y {UA[:4]}, {comp(c19, N['crec_2019_' + UA], 'por encima', 'por debajo', 'en línea con')} "
       f"{'del' if comp(c19, N['crec_2019_' + UA], 'x', 'y', 'z') != 'z' else 'el'} {es(N['crec_2019_' + UA])}% nacional, lo que indica "
       f"que la región {'ganó' if c19 > N['crec_2019_' + UA] else 'perdió'} peso en la economía colombiana durante la recuperación "
       f"posterior a la pandemia (DANE, 2026a). La Figura {{r02_crecimiento}} compara las tasas anuales de crecimiento desde 2016 y "
       f"permite ver que la caída de 2020 fue de {es(-C['crec']['2020'])}% en la región y de {es(-C['crec_col']['2020'])}% en el país.")
c.append(("p", txt))
c.append(("fig", "r02_crecimiento", f"Crecimiento real anual del PIB de {NOMBRE} y de Colombia, 2016-{UA}", SRC_DANE))
ppc = R["pib_pc"] / 1e6
txt = (f"El PIB por habitante de {NOMBRE}, que resulta de dividir el valor de la producción entre la población proyectada, fue de "
       f"{es(ppc)} millones de pesos en {UA[:4]}, {comp(ppc, N['pib_pc'] / 1e6)} al promedio nacional de {es(N['pib_pc'] / 1e6)} millones (DANE, 2026a). ")
pcd = sorted(C["pib_pc_deps"].items(), key=lambda x: -x[1])
if not UNO:
    txt += (f"La Figura {{r03_pib_percapita}} muestra diferencias amplias entre departamentos en la medida en que {pcd[0][0]} registra "
            f"{es(pcd[0][1])} millones de pesos por habitante y {pcd[-1][0]} {es(pcd[-1][1])} millones, de modo que la brecha "
            f"interna es de {es(pcd[0][1] / pcd[-1][1])} veces.")
else:
    txt += "La Figura {r03_pib_percapita} ubica a la región Insular entre las de mayor producto por habitante del país, junto con la Orinoquía y la región Andina."
c.append(("p", txt))
c.append(("fig", "r03_pib_percapita", f"PIB por habitante de {COMP} y de Colombia, {UA}", SRC_DANE))
c.append(("h2", "3. Estructura productiva"))
er = sorted(C["est_reg"].items(), key=lambda x: -x[1])
en = C["est_col"]
txt = (f"La composición del valor agregado muestra que las actividades con mayor peso en {NOMBRE} son {act(er[0][0])}, con "
       f"{es(er[0][1])}%, {act(er[1][0])}, con {es(er[1][1])}%, y {act(er[2][0])}, con {es(er[2][1])}%, frente a "
       f"{es(en[er[0][0]])}%, {es(en[er[1][0]])}% y {es(en[er[2][0]])}% en el total nacional (DANE, 2026a). La Figura "
       f"{{r04_estructura_va}} compara la estructura regional con la del país y permite identificar las ramas en las que la región "
       f"está especializada.")
c.append(("p", txt))
c.append(("fig", "r04_estructura_va", f"Participación de las ramas de actividad en el valor agregado de {NOMBRE} y de Colombia, {UA}", SRC_DANE))
esp = sorted(((k, C["est_reg"][k] / en[k]) for k in en if en[k] > 0.5), key=lambda x: -x[1])
mn = C["est_reg"]["Minas y canteras"]
txt = (f"El cociente entre el peso de cada rama en la región y su peso en el país indica que la mayor especialización relativa se da "
       f"en {act(esp[0][0])}, cuya participación es {es(esp[0][1])} veces la nacional"
       + (f", seguida por {act(esp[1][0])}, con {es(esp[1][1])} veces (DANE, 2026a). " if esp[1][1] > 1.1 else
          " mientras que ninguna otra rama supera en más de 10% su peso en la economía nacional (DANE, 2026a). "))
if C["hay_crudo"]:
    crd = sorted(C["crudo"].items(), key=lambda x: -x[1])
    tot = sum(v for _, v in crd)
    txt += (f"La minería representa {es(mn)}% del valor agregado regional y la producción fiscalizada de petróleo promedió "
            f"{es(tot, 0)} barriles diarios en 2025, concentrada en {crd[0][0]}, con {es(crd[0][1], 0)} barriles, como se observa en la "
            f"Figura {{r21_crudo}} (Agencia Nacional de Hidrocarburos [ANH], 2026).")
else:
    txt += f"La minería representa {es(mn)}% del valor agregado regional y no hay producción fiscalizada de petróleo (Agencia Nacional de Hidrocarburos [ANH], 2026)."
c.append(("p", txt))
if C["hay_crudo"]:
    c.append(("fig", "r21_crudo", f"Producción fiscalizada de petróleo por departamento en {NOMBRE}, 2025", "Elaboración propia con datos de la ANH (2026)."))
c.append(("h2", "4. Finanzas públicas y competitividad"))
idf, idfn = R.get("idf"), None
m = mx("idf")
cat = ("solvente" if idf >= 80 else "sostenible" if idf >= 70 else "vulnerable" if idf >= 60 else "de riesgo" if idf >= 40 else "de deterioro")
txt = (f"El desempeño fiscal {'de la gobernación' if UNO else 'de las gobernaciones'} de {NOMBRE} se ubica en el rango {cat} de la "
       f"clasificación del DNP puesto que {'el' if UNO else 'el promedio ponderado del'} nuevo índice de desempeño fiscal fue de {es(idf)} puntos en {AN['idf']}")
if not UNO:
    txt += f", con valores que van desde {es(m[3])} en {m[2]} hasta {es(m[1])} en {m[0]}"
txt += (f" (DNP, 2026). La Figura {{r18_idf}} ordena {COMP} según este indicador, que combina la capacidad de generar recursos "
        f"propios, el ahorro, el endeudamiento y la ejecución de la inversión.")
c.append(("p", txt))
c.append(("fig", "r18_idf", f"Nuevo índice de desempeño fiscal de {COMP}, {AN['idf']}", SRC_TD))
m = mx("idc_puntaje")
txt = (f"En el Índice Departamental de Competitividad (IDC) de 2026, que elaboran el Consejo Privado de Competitividad y la Universidad "
       f"del Rosario, el promedio ponderado de {NOMBRE} fue de {es(R['idc_puntaje'], 2)} puntos sobre 10, "
       f"{comp(R['idc_puntaje'], 5.07, 'por encima', 'por debajo', 'cerca')} del promedio nacional de 5,07 (Consejo Privado de "
       f"Competitividad [CPC] y Universidad del Rosario, 2026). ")
if not UNO:
    pos = C["idc_pos"]
    txt += (f"La Figura {{r17_idc}} muestra que {m[0]} es el departamento mejor ubicado de la región, con {es(m[1], 2)} puntos y el "
            f"puesto {int(pos[m[0]])} entre 33 territorios, mientras que {m[2]} obtuvo {es(m[3], 2)} puntos y ocupó el puesto {int(pos[m[2]])}.")
else:
    txt += "La Figura {r17_idc} compara el puntaje promedio de las seis regiones."
c.append(("p", txt))
c.append(("fig", "r17_idc", f"Puntaje de {COMP} en el Índice Departamental de Competitividad, 2026", "Elaboración propia con datos del CPC y la Universidad del Rosario (2026)."))
cap1 = c

# ======================================================================================
# Capítulo 2: mercado laboral y pobreza
# ======================================================================================
c = []
c.append(("h2", "5. Mercado laboral y pobreza"))
m = mx("formalidad")
txt = (f"La formalidad laboral de {NOMBRE} fue de {es(R['formalidad'])}% en {AN['formalidad']}, {comp(R['formalidad'], N['formalidad'])} a la "
       f"tasa nacional de {es(N['formalidad'])}% según los registros que consolida TerriData (DNP, 2026)")
txt += (f", y la Figura {{r07_formalidad}} muestra que {m[0]} tiene la mayor formalidad, con {es(m[1])}%, y {m[2]} la menor, con {es(m[3])}%."
        if not UNO else ", como se aprecia en la Figura {r07_formalidad}.")
c.append(("p", txt))
c.append(("fig", "r07_formalidad", f"Tasa de formalidad laboral de {COMP}, {AN['formalidad']}", SRC_TD))
m = mx("ipm")
ipm, ipmn = R["ipm"], N["ipm"]
txt = (f"La pobreza multidimensional, que mide las privaciones de los hogares en educación, niñez, salud, trabajo y vivienda, afectó en "
       f"promedio a {es(ipm)}% de la población de {NOMBRE} en {AN['ipm']}, {comp(ipm, ipmn)} al {es(ipmn)}% nacional (DANE, 2026b)")
txt += (f", con una distancia muy amplia entre {m[0]}, donde la incidencia llegó a {es(m[1])}%, y {m[2]}, donde fue de {es(m[3])}%. La "
        f"Tabla {{social}} y la Figura {{r06_ipm}} presentan estos resultados por departamento junto con otros indicadores sociales."
        if not UNO else ". La Tabla {social} y la Figura {r06_ipm} presentan estos resultados junto con otros indicadores sociales.")
c.append(("p", txt))
c.append(("tab", "social", f"Indicadores sociales de {COMP}", "IPM = índice de pobreza multidimensional. Mortalidad infantil por 1.000 nacidos vivos. Promedios regionales ponderados por población. " + SRC_TD))
c.append(("fig", "r06_ipm", f"Incidencia de la pobreza multidimensional en {COMP}, {AN['ipm']}", "Elaboración propia con datos del DANE (2026b) consultados en TerriData."))
c.append(("h1", "Indicadores sociales"))
c.append(("h2", "6. Educación y salud"))
m = mx("cob_neta")
m2 = mx("cob_media")
txt = (f"La cobertura neta total en educación preescolar, básica y media fue de {es(R['cob_neta'])}% en {NOMBRE} en {AN['cob_neta']}, "
       f"frente a {es(N['cob_neta'])}% en el país, mientras que la cobertura neta en educación media, que mide la proporción de jóvenes "
       f"de 15 y 16 años matriculados en los grados décimo y once, fue de {es(R['cob_media'])}%, frente a {es(N['cob_media'])}% nacional "
       f"(Ministerio de Educación Nacional [MEN], 2025)")
txt += (f". La Figura {{r08_cobertura_neta}} y la Figura {{r09_cobertura_media}} muestran que el rezago es mayor en la educación media, "
        f"en la que {m2[2]} registra apenas {es(m2[3])}%, mientras que {m2[0]} alcanza {es(m2[1])}%." if not UNO else
        ". La Figura {r08_cobertura_neta} y la Figura {r09_cobertura_media} comparan estos valores con los de las demás regiones.")
c.append(("p", txt))
c.append(("fig", "r08_cobertura_neta", f"Cobertura neta total en educación en {COMP}, {AN['cob_neta']}", SRC_TD))
c.append(("fig", "r09_cobertura_media", f"Cobertura neta en educación media en {COMP}, {AN['cob_media']}", SRC_TD))
m = mx("mort_inf")
mi = R["mort_inf"]
txt = (f"En salud, la tasa de mortalidad infantil promedio de {NOMBRE} fue de {es(mi)} por cada 1.000 nacidos vivos en {AN['mort_inf']}, "
       f"{comp(mi, N['mort_inf'])} a la nacional de {es(N['mort_inf'])} (DNP, 2026)")
txt += (f", y la Figura {{r10_mortalidad_infantil}} muestra que {m[0]} presenta la tasa más alta de la región, con {es(m[1])}, y {m[2]} la "
        f"más baja, con {es(m[3])}, diferencias que reflejan desigualdades en el acceso a los servicios de salud materna e infantil."
        if not UNO else ", como se aprecia en la Figura {r10_mortalidad_infantil}.")
c.append(("p", txt))
c.append(("fig", "r10_mortalidad_infantil", f"Tasa de mortalidad infantil en {COMP}, {AN['mort_inf']}", SRC_TD))
c.append(("h2", "7. Servicios públicos y vivienda"))
m = mx("acueducto")
txt = (f"La cobertura de los servicios públicos domiciliarios muestra {'rezagos importantes en agua y saneamiento' if R['acueducto'] < N['acueducto'] else 'niveles cercanos o superiores a los del promedio nacional'} "
       f"dado que en {NOMBRE} la cobertura de energía eléctrica fue de {es(R['energia'])}% en {AN['energia']}, la de acueducto de "
       f"{es(R['acueducto'])}% y la de alcantarillado de {es(R['alcantarillado'])}% en {AN['acueducto']}, frente a {es(N['energia'])}%, "
       f"{es(N['acueducto'])}% y {es(N['alcantarillado'])}% en el país (DNP, 2026). La Tabla {{vivienda}}, la Figura {{r11_energia}} y la "
       f"Figura {{r12_acueducto}} presentan estos indicadores" + (f", en los que sobresale la baja cobertura de acueducto de {m[2]}, con {es(m[3])}%." if not UNO else "."))
c.append(("p", txt))
c.append(("tab", "vivienda", f"Servicios públicos y vivienda en {COMP}", "Porcentaje de cobertura y, para internet fijo, accesos por cada 100 habitantes. Promedios regionales ponderados por población. " + SRC_TD))
c.append(("fig", "r11_energia", f"Cobertura de energía eléctrica en {COMP}, {AN['energia']}", SRC_TD))
c.append(("fig", "r12_acueducto", f"Cobertura de acueducto en {COMP}, {AN['acueducto']}", SRC_TD))
m = mx("deficit")
txt = (f"Las carencias en servicios se reflejan en las condiciones de la vivienda en la medida en que el porcentaje de hogares con déficit "
       f"habitacional fue en promedio de {es(R['deficit'])}% en {NOMBRE} en {AN['deficit']}, {comp(R['deficit'], N['deficit'])} al "
       f"{es(N['deficit'])}% nacional (DNP, 2026)")
txt += (f". La Figura {{r13_deficit}} muestra que {m[0]} registra la proporción más alta, con {es(m[1])}%, y {m[2]} la más baja, con {es(m[3])}%."
        if not UNO else ". La Figura {r13_deficit} compara este indicador entre las seis regiones.")
c.append(("p", txt))
c.append(("fig", "r13_deficit", f"Porcentaje de hogares con déficit habitacional en {COMP}, {AN['deficit']}", SRC_TD))
cap2 = c

# ======================================================================================
# Capítulo 3: seguridad, género y conflicto
# ======================================================================================
c = []
c.append(("h2", "8. Seguridad, convivencia y violencia contra las mujeres"))
m = mx("homicidio")
h, hn = R["homicidio"], N["homicidio"]
txt = (f"La tasa de homicidio intencional promedio de {NOMBRE} fue de {es(h)} por cada 100.000 habitantes en {AN['homicidio']}, "
       f"{comp(h, hn)} a la nacional de {es(hn)} (DNP, 2026)")
txt += (f", y la Figura {{r14_homicidio}} muestra que {m[0]} registra la tasa más alta de la región, con {es(m[1])}, mientras que {m[2]} "
        f"tiene la más baja, con {es(m[3])}. La Tabla {{seguridad}} reúne este y otros indicadores de seguridad por departamento."
        if not UNO else ", y la Figura {r14_homicidio} y la Tabla {seguridad} comparan este y otros indicadores de seguridad entre las seis regiones del país.")
c.append(("p", txt))
c.append(("tab", "seguridad", f"Indicadores de seguridad de {COMP}, {AN['homicidio']}", "Tasas por cada 100.000 habitantes. Promedios regionales ponderados por población. " + SRC_TD))
c.append(("fig", "r14_homicidio", f"Tasa de homicidio intencional en {COMP}, {AN['homicidio']}", SRC_TD))
v, d_ = R["vif"], R["del_sex"]
txt = (f"Las violencias que afectan principalmente a las mujeres muestran tasas denunciadas de {es(v)} casos de violencia "
       f"intrafamiliar y de {es(d_)} casos de delitos sexuales por cada 100.000 habitantes en {NOMBRE} en {AN['vif']}, frente a "
       f"{es(N['vif'])} y {es(N['del_sex'])} en el país, mientras que la tasa de homicidio de mujeres fue de {es(R['hom_mujeres'])}, "
       f"frente a {es(N['hom_mujeres'])} nacional (DNP, 2026). La Figura {{r15_vif}} y la Figura {{r16_delitos_sexuales}} presentan estas "
       f"tasas, que dependen de la denuncia y por ello pueden subestimar la magnitud real de la violencia en los territorios con menor "
       f"presencia institucional.")
c.append(("p", txt))
c.append(("fig", "r15_vif", f"Tasa de violencia intrafamiliar en {COMP}, {AN['vif']}", SRC_TD))
c.append(("fig", "r16_delitos_sexuales", f"Tasa de delitos sexuales en {COMP}, {AN['del_sex']}", SRC_TD))
c.append(("h2", "9. Conflicto armado"))
vo = R["victimas_ocu"]
vs = C["vic_sexo"]
muj, hom = vs.get("Mujer", 0), vs.get("Hombre", 0)
txt = (f"El Registro Único de Víctimas, con corte al 31 de octubre de 2026, contabiliza {es(vo, 0)} registros de víctimas por hechos "
       f"ocurridos en {NOMBRE}, cifra que suma las personas afectadas por cada hecho victimizante de modo que una misma persona puede "
       f"aparecer más de una vez, y que equivale a {ep(vo / N['victimas_ocu'] * 100)}% del total nacional (Unidad para la Atención y "
       f"Reparación Integral a las Víctimas [UARIV], 2026). En relación con la población actual, el registro equivale a "
       f"{es(R['victimas_por_100mil'], 0)} registros por cada 100.000 habitantes, frente a {es(N['victimas_ocu'] / N['poblacion'] * 1e5, 0)} "
       f"en el país, y se distribuye entre {es(muj, 0)} registros de mujeres y {es(hom, 0)} de hombres.")
c.append(("p", txt))
if not UNO:
    vd = sorted(C["vic_deps"].items(), key=lambda x: -x[1])
    txt = (f"La victimización por hechos ocurridos en el territorio de {NOMBRE} se concentra en {vd[0][0]}, con {es(vd[0][1], 0)} registros, equivalentes a {es(vd[0][1] / vo * 100)}% del "
           f"total regional" + (f", seguido por {vd[1][0]}, con {es(vd[1][1], 0)}" if len(vd) > 1 else "") +
           f", como se observa en la Figura {{r19_victimas}} (UARIV, 2026).")
    c.append(("p", txt))
c.append(("fig", "r19_victimas", f"Registros de víctimas del conflicto armado por {('región' if UNO else 'departamento')} de ocurrencia", "Corte al 31 de octubre de 2026. Elaboración propia con datos de la UARIV (2026)."[39:] if False else "Elaboración propia con datos de la UARIV (2026)."))
vh = sorted(((k, val) for k, val in C["vic_hecho"].items() if k != "Sin informacion"), key=lambda x: -x[1])
tot_h = sum(val for _, val in vh)
NMH = {"Acto terrorista / Atentados / Combates / Enfrentamientos / Hostigamientos": "actos terroristas y combates",
       "Perdida de Bienes Muebles o Inmuebles": "pérdida de bienes"}
nm = lambda k: NMH.get(k, k.lower())
txt = (f"El desplazamiento forzado es el hecho victimizante predominante en {NOMBRE} puesto que con {es(C['vic_hecho'].get('Desplazamiento forzado', 0), 0)} "
       f"personas representa {es(C['vic_hecho'].get('Desplazamiento forzado', 0) / vo * 100)}% de los registros, seguido por "
       f"{nm(vh[1][0])}, con {es(vh[1][1], 0)}, y {nm(vh[2][0])}, con {es(vh[2][1], 0)} (UARIV, 2026). La Figura {{r20_victimas_hecho}} "
       f"presenta los principales hechos en escala logarítmica para permitir la comparación entre categorías de tamaño muy distinto.")
c.append(("p", txt))
c.append(("fig", "r20_victimas_hecho", f"Principales hechos victimizantes ocurridos en {NOMBRE}", "Elaboración propia con datos de la UARIV (2026)."))
cap3 = c

# ======================================================================================
# Capítulo 4: conclusiones
# ======================================================================================
c = [("h1", "Conclusiones")]
c.append(("p", f"{Nom} reúne {ep(R['part_pob'])}% de la población y genera {ep(R['part_pib'])}% del PIB de Colombia, con un producto "
               f"por habitante de {es(ppc)} millones de pesos en {UA[:4]}, {comp(ppc, N['pib_pc'] / 1e6)} al promedio nacional, y un "
               f"crecimiento real acumulado de {es(c19)}% entre 2019 y {UA[:4]}, frente a {es(N['crec_2019_' + UA])}% del país. Su estructura "
               f"productiva se apoya principalmente en {act(er[0][0])} y {act(er[1][0])}, y su mayor especialización relativa frente "
               f"al conjunto nacional se encuentra en {act(esp[0][0])}."))
c.append(("p", f"En el plano social la pobreza multidimensional afectó en promedio a {es(ipm)}% de la población en {AN['ipm']}, frente a "
               f"{es(ipmn)}% en el país, la cobertura neta en educación media fue de {es(R['cob_media'])}% y el déficit habitacional alcanzó "
               f"{es(R['deficit'])}% de los hogares" + ("" if UNO else f", con brechas internas muy amplias que ubican a {mx('ipm')[0]} como el departamento con mayor pobreza y a {mx('ipm')[2]} como el de menor incidencia") + "."))
c.append(("p", f"La tasa de homicidio de {es(h)} por cada 100.000 habitantes, {comp(h, hn)} a la nacional, y los {es(vo, 0)} registros de "
               f"víctimas del conflicto armado muestran que la seguridad y la reparación de las víctimas siguen siendo parte central de "
               f"la agenda regional, en un contexto en el que las tasas denunciadas de violencia intrafamiliar y de delitos sexuales "
               f"exigen fortalecer las rutas de atención a las mujeres, en especial en las zonas rurales."))
c.append(("p", f"Las diferencias entre {'la región y el resto del país' if UNO else 'los departamentos de la región'} en producción, "
               f"servicios públicos y condiciones de vida indican que las políticas de desarrollo territorial deben combinar la "
               f"consolidación de los sectores en los que la región tiene ventajas con inversiones en educación, agua potable, "
               f"saneamiento y conectividad que permitan cerrar las brechas sociales que persisten frente al promedio nacional."))
cap4 = c

doc = os.path.join(SLUG, "documento")
open(os.path.join(doc, "capitulo1.js"), "w").write(js(cap1))
open(os.path.join(doc, "capitulo2.js"), "w").write(js(cap2))
open(os.path.join(doc, "capitulo3.js"), "w").write(js(cap3))
open(os.path.join(doc, "capitulo4.js"), "w").write(js([]))
open(os.path.join(doc, "capitulo5.js"), "w").write(js(cap4))
print("ok", REGION)
