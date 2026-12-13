"""
Informes regionales de coyuntura económica 2023-2026.
Paso 4. Datos de portada, resumen, abstract, cita y referencias del informe de una región.

Uso:  python 04_portada_region.py Caribe 10.5281/zenodo.NNNNNNNN
Salida: <region>/documento/datos_portada.json
"""
import json
import os
import sys

REGION, DOI = sys.argv[1], sys.argv[2]
SLUG = {"Caribe": "caribe", "Andina": "andina", "Pacífica": "pacifica", "Orinoquía": "orinoquia",
        "Amazonía": "amazonia", "Insular": "insular"}[REGION]
C = json.load(open(os.path.join(SLUG, "cifras.json")))
R, N, AN, UA = C["reg"], C["col"], C["an"], C["ua"]
NOMBRE = {"Caribe": "la región Caribe", "Andina": "la región Andina", "Pacífica": "la región Pacífica",
          "Orinoquía": "la Orinoquía", "Amazonía": "la Amazonía", "Insular": "la región Insular"}[REGION]
EN = {"Caribe": "the Caribbean region", "Andina": "the Andean region", "Pacífica": "the Pacific region",
      "Orinoquía": "the Orinoquia region", "Amazonía": "the Amazon region", "Insular": "the Insular region"}[REGION]
TIT = {"Caribe": "la región Caribe", "Andina": "la región Andina", "Pacífica": "la región Pacífica", "Orinoquía": "la Orinoquía",
       "Amazonía": "la Amazonía", "Insular": "la región Insular"}[REGION]


def es(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def en(v, d=1):
    return f"{v:,.{d}f}"


def ep(v):
    return es(v, 2) if abs(v) < 1 else es(v)


def comp(a, b):
    return "superior" if a > b else "inferior"


ppc, ppcn = R["pib_pc"] / 1e6, N["pib_pc"] / 1e6
c19, c19n = R["crec_2019_" + UA], N["crec_2019_" + UA]
deps = "el departamento de San Andrés, Providencia y Santa Catalina" if C["uno"] else \
    "los departamentos de " + ", ".join(C["deps"][:-1]) + " y " + C["deps"][-1]
deps_en = "the department of San Andrés, Providencia and Santa Catalina" if C["uno"] else \
    "the departments of " + ", ".join(C["deps"][:-1]) + " and " + C["deps"][-1]
resumen = (
    f"Este informe presenta un diagnóstico de la coyuntura económica y social de {NOMBRE}, que agrupa a {deps}, con base en "
    f"fuentes oficiales del DANE, el DNP, el Ministerio de Educación, el Consejo Privado de Competitividad y la Unidad para las "
    f"Víctimas, y compara sus indicadores con el promedio nacional y entre {'las seis regiones naturales' if C['uno'] else 'los departamentos que la componen'}. "
    f"La región reúne {ep(R['part_pob'])}% de la población del país y genera {ep(R['part_pib'])}% del PIB nacional, con un producto por "
    f"habitante de {es(ppc)} millones de pesos en 2025, {comp(ppc, ppcn)} al promedio de {es(ppcn)} millones, y su economía creció "
    f"{es(c19)}% en términos reales entre 2019 y 2025 frente a {es(c19n)}% del país. "
    f"La pobreza multidimensional afectó en promedio a {es(R['ipm'])}% de la población en {AN['ipm']} frente a {es(N['ipm'])}% nacional, "
    f"la cobertura neta en educación media fue de {es(R['cob_media'])}% y {es(R['deficit'])}% de los hogares presentó déficit habitacional. "
    f"La tasa de homicidio fue de {es(R['homicidio'])} por cada 100.000 habitantes en {AN['homicidio']}, las tasas denunciadas de violencia "
    f"intrafamiliar y de delitos sexuales fueron de {es(R['vif'])} y {es(R['del_sex'])} por cada 100.000 habitantes y el Registro Único "
    f"de Víctimas contabiliza {es(R['victimas_ocu'], 0)} registros por hechos ocurridos en la región. "
    f"El informe concluye que el cierre de las brechas en educación, agua potable, saneamiento y vivienda es la condición principal para "
    f"que el crecimiento económico de la región se traduzca en bienestar para su población.")
abstract = (
    f"This report presents an assessment of the economic and social situation of {EN} of Colombia, which comprises {deps_en}, "
    f"based on official sources from DANE, DNP, the Ministry of Education, the Private Competitiveness Council and the Victims Unit, "
    f"and compares its indicators with the national average and {'across the six natural regions' if C['uno'] else 'across its departments'}. "
    f"The region accounts for {en(R['part_pob'], 2 if R['part_pob'] < 1 else 1)}% of the population and {en(R['part_pib'], 2 if R['part_pib'] < 1 else 1)}% of national GDP, with a GDP per "
    f"capita of {en(ppc)} million pesos in 2025 compared with {en(ppcn)} million nationally, and its economy grew {en(c19)}% in real "
    f"terms between 2019 and 2025 compared with {en(c19n)}% for the country. "
    f"Multidimensional poverty affected {en(R['ipm'])}% of the population in {AN['ipm']} compared with {en(N['ipm'])}% nationally, upper "
    f"secondary net enrolment was {en(R['cob_media'])}% and {en(R['deficit'])}% of households faced a housing deficit. "
    f"The homicide rate was {en(R['homicidio'])} per 100,000 inhabitants in {AN['homicidio']}, reported domestic violence and sexual crime "
    f"rates were {en(R['vif'])} and {en(R['del_sex'])} per 100,000 inhabitants, and the Single Victims Registry lists "
    f"{en(R['victimas_ocu'], 0)} records for events that occurred in the region. "
    f"The report concludes that closing gaps in education, drinking water, sanitation and housing is the main condition for economic "
    f"growth to translate into well-being for the region's population.")
titulo = f"Coyuntura económica de {TIT} 2023-2026"
meta = {
    "serie": "INFORMES DE COYUNTURA ECONÓMICA",
    "tipo": "Informe",
    "linea": "Economía regional, pública y territorial",
    "doi": "https://doi.org/" + DOI,
    "titulo": titulo,
    "subtitulo": "Diagnóstico regional con enfoque de género y conflicto armado",
    "autora": "Dorcas Saray Caicedo Mosquera",
    "afiliacion": "Universidad de los Llanos, Colombia",
    "contacto": "Dorcas Saray Caicedo Mosquera. dscaicedo@unillanos.edu.co. ORCID: https://orcid.org/0000-0001-7061-5973",
    "estado": "Versión 1.0, diciembre de 2026. Publicado en Zenodo",
    "corto": ("COYUNTURA ECONÓMICA DE " + TIT).upper(),
    "resumen": resumen,
    "palabras": f"coyuntura económica, {NOMBRE.replace('la ', '', 1)}, economía regional, pobreza multidimensional, brechas sociales, género, conflicto armado",
    "abstract": abstract,
    "keywords": f"economic outlook, {EN.replace('the ', '', 1)}, regional economics, multidimensional poverty, social gaps, gender, armed conflict",
    "cita": f"Caicedo Mosquera, D. S. (2026). {titulo}: diagnóstico regional con enfoque de género y conflicto armado (Versión 1.0). "
            f"Informe de coyuntura económica. Semillero de Estructura Productiva (SIEP), Universidad de los Llanos. Zenodo. https://doi.org/{DOI}",
    "referencias": [
        "Agencia Nacional de Hidrocarburos. (2026). Producción fiscalizada de petróleo por campo, 2019-2026 [Conjunto de datos]. ANH.",
        "Consejo Privado de Competitividad y Universidad del Rosario. (2026). Índice Departamental de Competitividad 2026. CPC.",
        "Departamento Administrativo Nacional de Estadística. (2026a). Cuentas nacionales departamentales: PIB por departamento y valor agregado por actividad económica, 2005-2025 preliminar [Anexos estadísticos]. DANE.",
        "Departamento Administrativo Nacional de Estadística. (2026b). Pobreza multidimensional departamental, 2025 [Anexos estadísticos]. DANE.",
        "Departamento Nacional de Planeación. (2026). TerriData: sistema de estadísticas territoriales [Base de datos]. DNP.",
        "Ministerio de Educación Nacional. (2025). Estadísticas en educación en preescolar, básica y media por departamento [Conjunto de datos]. Datos Abiertos Colombia.",
        "Unidad para la Atención y Reparación Integral a las Víctimas. (2026). Registro Único de Víctimas: víctimas por departamento y municipio, corte 31 de octubre de 2026 [Conjunto de datos]. Datos Abiertos Colombia.",
    ],
}
json.dump(meta, open(os.path.join(SLUG, "documento", "datos_portada.json"), "w"), ensure_ascii=False, indent=1)
print(titulo)
