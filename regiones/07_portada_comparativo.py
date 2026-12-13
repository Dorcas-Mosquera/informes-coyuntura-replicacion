"""
Informes regionales de coyuntura económica 2023-2026.
Paso 7. Datos de portada del informe comparativo de las seis regiones.

Uso:  python 07_portada_comparativo.py 10.5281/zenodo.NNNNNNNN
Salida: comparativo/documento/datos_portada.json
"""
import json
import sys

DOI = sys.argv[1]
C = json.load(open("comparativo/cifras.json"))
R, N = C["reg"], C["col"]
UA = "2025pr"


def es(v, d=1):
    return f"{v:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def en(v, d=1):
    return f"{v:,.{d}f}"


p = json.load(open("orinoquia/documento/datos_portada.json"))
titulo = "Coyuntura económica de las regiones de Colombia 2023-2026"
p.update({
    "doi": "https://doi.org/" + DOI,
    "titulo": titulo,
    "subtitulo": "Análisis comparativo de las seis regiones naturales",
    "corto": "COYUNTURA ECONÓMICA DE LAS REGIONES DE COLOMBIA",
    "resumen": (
        "Este informe compara la situación económica y social de las seis regiones naturales de Colombia, la Caribe, la Andina, la "
        "Pacífica, la Orinoquía, la Amazonía y la Insular, con base en fuentes oficiales del DANE, el DNP, el Ministerio de Educación, "
        "el Consejo Privado de Competitividad y la Unidad para las Víctimas, y cierra una serie de informes de coyuntura regional. "
        f"Los resultados muestran que la región Andina genera {es(R['Andina']['part_pib'])}% del PIB nacional con "
        f"{es(R['Andina']['part_pob'])}% de la población, mientras que la región Caribe y la región Pacífica aportan una proporción de la "
        f"producción menor que su peso demográfico y la Orinoquía registra el mayor PIB por habitante, de {es(R['Orinoquía']['pib_pc'] / 1e6)} "
        f"millones de pesos en 2025, junto con el menor crecimiento acumulado entre 2019 y 2025, de {es(R['Orinoquía']['crec_2019_' + UA])}%. "
        f"La pobreza multidimensional va desde {es(R['Insular']['ipm'])}% en la región Insular hasta {es(R['Amazonía']['ipm'])}% en la "
        f"Amazonía, la cobertura de alcantarillado desde {es(R['Insular']['alcantarillado'])}% en la región Insular hasta "
        f"{es(R['Andina']['alcantarillado'])}% en la región Andina y los registros de víctimas del conflicto armado por cada 100.000 "
        f"habitantes alcanzan {es(R['Amazonía']['victimas_por_100mil'], 0)} en la Amazonía frente a {es(N['victimas_por_100mil'], 0)} en el país. "
        "El informe concluye que las brechas en infraestructura básica, pobreza y violencia requieren políticas de desarrollo con enfoque "
        "territorial que reconozcan las diferencias entre regiones."),
    "palabras": "coyuntura económica, regiones naturales, Colombia, desigualdad regional, pobreza multidimensional, brechas sociales, conflicto armado",
    "abstract": (
        "This report compares the economic and social situation of the six natural regions of Colombia, the Caribbean, Andean, Pacific, "
        "Orinoquia, Amazon and Insular regions, based on official sources from DANE, DNP, the Ministry of Education, the Private "
        "Competitiveness Council and the Victims Unit, and closes a series of regional economic outlook reports. "
        f"The Andean region generates {en(R['Andina']['part_pib'])}% of national GDP with {en(R['Andina']['part_pob'])}% of the population, "
        f"while the Caribbean and Pacific regions contribute a smaller share of output than of population and the Orinoquia has the highest "
        f"GDP per capita, {en(R['Orinoquía']['pib_pc'] / 1e6)} million pesos in 2025, together with the lowest cumulative growth between 2019 "
        f"and 2025, {en(R['Orinoquía']['crec_2019_' + UA])}%. "
        f"Multidimensional poverty ranges from {en(R['Insular']['ipm'])}% in the Insular region to {en(R['Amazonía']['ipm'])}% in the Amazon, "
        f"sewerage coverage from {en(R['Insular']['alcantarillado'])}% to {en(R['Andina']['alcantarillado'])}%, and armed conflict victim "
        f"records per 100,000 inhabitants reach {en(R['Amazonía']['victimas_por_100mil'], 0)} in the Amazon compared with "
        f"{en(N['victimas_por_100mil'], 0)} nationally. The report concludes that gaps in basic infrastructure, poverty and violence call "
        "for place-based development policies that recognize regional differences."),
    "keywords": "economic outlook, natural regions, Colombia, regional inequality, multidimensional poverty, social gaps, armed conflict",
    "cita": f"Caicedo Mosquera, D. S. (2026). {titulo}: análisis comparativo de las seis regiones naturales (Versión 1.0). Informe de "
            f"coyuntura económica. Semillero de Estructura Productiva (SIEP), Universidad de los Llanos. Zenodo. https://doi.org/{DOI}",
})
p["referencias"] = [r for r in p["referencias"] if "Hidrocarburos" not in r]
json.dump(p, open("comparativo/documento/datos_portada.json", "w"), ensure_ascii=False, indent=1)
print(titulo)
