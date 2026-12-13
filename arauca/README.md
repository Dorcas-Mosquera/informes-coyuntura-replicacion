# Informe de coyuntura económica de Arauca 2023-2026: scripts de replicación

Informe publicado: https://doi.org/10.5281/zenodo.25139555

Esta carpeta reproduce el informe completo: procesa las bases de datos, calcula las cifras que se
citan en el texto, dibuja las figuras, arma las tablas y genera el documento en Word y PDF con la
plantilla del portafolio.

## Estructura

| Archivo | Qué hace |
|---|---|
| rutas.py | Ubica la carpeta Data y busca cada archivo por su nombre. |
| estilo.py | Paleta de colores, tamaño de las figuras, formato de números en español y funciones para graficar series de TerriData. Define el departamento (Arauca) y su código en TerriData (81000). |
| 00_preparar_terridata.py | Extrae de TerriData las filas de Arauca y de Colombia. |
| 01_pib.py | PIB, crecimiento, participación nacional, PIB per cápita, valor agregado por rama y demografía. |
| 02_petroleo_agro_municipios.py | Producción de crudo y gas, valor agregado municipal, cultivos e inventario bovino. |
| 03_precios_finanzas_competitividad.py | Inflación, finanzas de la Gobernación y de los municipios y competitividad. |
| 04_empleo_pobreza_educacion.py | Mercado laboral, pobreza multidimensional y educación. |
| 05_salud_servicios_seguridad_genero_conflicto.py | Salud, servicios públicos y vivienda, seguridad, violencia contra las mujeres y conflicto armado. |
| 06_comercio_empresas_turismo.py | Comercio exterior, tejido empresarial y turismo a partir del perfil del MinCIT. |
| 07_victimas_por_anio.py | Figura de víctimas por año de ocurrencia y eventos con minas antipersonal. |
| 08_tablas_apa.py | Convierte las tablas CSV al formato del documento. |
| documento/capitulo1.js a capitulo5.js | Texto del informe, capítulo por capítulo. Las figuras y tablas se citan con su nombre de archivo y el generador les asigna el número. |
| documento/datos_portada.json | Título, autora, resumen, abstract, citación sugerida, DOI y referencias. |
| documento/construir_documento.js | Genera el Word con la plantilla (portada, índices, encabezados, figuras y tablas). |
| documento/paginas_indice.py | Lee el PDF y encuentra la página de cada título, tabla y figura para el índice. |
| ejecutar_todo.sh | Ejecuta todos los pasos en orden y produce documento/informe.docx e informe.pdf. |

Cada script de Python empieza con una explicación de lo que hace, qué archivos lee y qué produce.

## Cómo ejecutarlo

    pip install -r requisitos.txt
    npm install
    bash ejecutar_todo.sh

Para ejecutar los pasos uno por uno, desde esta carpeta y en orden:

    python 00_preparar_terridata.py
    python 01_pib.py
    ...
    cd documento
    node construir_documento.js informe.docx

Los resultados intermedios quedan en `figuras/` (PNG a 300 dpi), `tablas/` (CSV) y `facts.json`, que
guarda las cifras que se citan en el texto. El paso 0 crea `.cache/td.pkl`, una copia reducida de
TerriData que usan los demás pasos.

## Datos que utiliza

| Archivo | Fuente | Carpeta en Data |
|---|---|---|
| anex-PIBDep-TotalDep-2025pr.xlsx, anex-PIBDep-departamento-2025pr.xlsx, anex-PIBDep-Activecono-2025pr.xlsx | DANE, cuentas departamentales | 01_DANE/cuentas_departamentales_pib |
| anex-PIBDep-ValorAgreMuni-2011-2024p.xlsx | DANE, valor agregado municipal | 01_DANE/cuentas_departamentales_pib |
| anex-IPC-nov2026.xlsx, anex-IPC-CiudadesAnuales-nov2026.xlsx | DANE, índice de precios al consumidor | 01_DANE/ipc_precios |
| anex-GEIHRegiones-Isem2026.xls | DANE, GEIH por regiones | 01_DANE/mercado_laboral_geih |
| anex-PMultidimensional-Departamental-2025.xlsx | DANE, pobreza multidimensional departamental | 01_DANE/pobreza |
| nacimientos_dane_2024.xlsx, nacimientos_dane_2025.xlsx | DANE, estadísticas vitales | 01_DANE/estadisticas_vitales_nacimientos |
| MGN_ADM_MPIO_GRAFICO.shp (y archivos que lo acompañan) | DANE, marco geoestadístico | 01_DANE/cartografia_mgn |
| terridata_orinoquia.txt | DNP, TerriData | 02_DNP/terridata/extracto_orinoquia |
| HistoricoOEC_Con_SGR_Para_Municipios_Periodo_2000_2025.xlsx | DNP, operaciones efectivas de caja | 02_DNP/finanzas_territoriales |
| Produccion_Fiscalizada_Crudo_2019.xlsx a 2026 | ANH | 04_ANH_hidrocarburos/produccion_crudo |
| Produccion_Fiscalizada_Gas_Consolidada_20261125.csv | ANH | 04_ANH_hidrocarburos/produccion_gas |
| Evaluaciones_Agropecuarias_Municipales (EVA) 2019-2025, BasePecuaria20192025.xlsx | MADR y UPRA | 05_Agropecuario_y_tierras/evaluaciones_agropecuarias_eva |
| Reporte_Delito_Violencia_Intrafamiliar_Polic_a_Nacional.csv, Reporte__Delitos_sexuales_Polic_a_Nacional.csv | Policía Nacional | 06_Conflicto_violencia_y_seguridad/policia_violencia_genero |
| MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR__B_SICA_Y_MEDIA_POR_DEPARTAMENTO.csv | Ministerio de Educación | 07_Salud_y_educacion/men_educacion |
| indice-departamental-de-competitividad-2026.pdf | Consejo Privado de Competitividad y Universidad del Rosario | 08_Comercio_y_competitividad/indice_competitividad |
| victimas_arauca.csv | Unidad para las Víctimas, Registro Único de Víctimas | 06_Conflicto_violencia_y_seguridad/uariv_victimas |
| mincit_perfil_arauca_nov2026.pdf (consulta) | MinCIT, perfil departamental | 08_Comercio_y_competitividad/mincit_perfiles |

## Notas para quien replique el análisis

- **Comercio exterior, empresas y turismo.** Las cifras del MinCIT se transcribieron del perfil
  departamental de Arauca de noviembre de 2026 y están escritas en el paso 6, en miles de dólares.
  Las estadísticas de exportación por departamento no le asignan a Arauca ventas de petróleo.
- **Competitividad.** Los puntajes y posiciones del departamento en los pilares del Índice Departamental
  de Competitividad 2026 se transcribieron de la ficha departamental del PDF y están escritos en el
  paso 3.
- **Pobreza multidimensional nacional.** La serie nacional del IPM de 2018 a 2025 se escribió a mano
  con las cifras publicadas por el DANE, porque TerriData repite el valor de 2019.
- **Población.** TerriData publica para 2018 y 2019 dos series de población: una con base en el censo
  de 2005 y otra con base en el censo de 2018. Para reproducir las cifras del informe, el paso 1 toma
  la misma fila que se usó al escribirlo, que en esos dos años corresponde a la base del censo de 2005.
  En un análisis nuevo conviene usar solo la dimensión "Descripción general" de TerriData.
- **Municipios PDET.** Arauquita, Fortul, Saravena y Tame (códigos 81065, 81300, 81736 y 81794) se
  resaltan en el mapa y en las barras de víctimas del paso 5.
- **Escalas de las figuras.** Algunas series de TerriData superan el límite de eje previsto (por ejemplo,
  la tasa de homicidio de 2022); `estilo.py` amplía el eje automáticamente en esos casos.

## Comprobación

El informe se regeneró desde cero con este código y las bases originales. El texto del PDF obtenido
es idéntico al del informe publicado, y las figuras y tablas coinciden archivo por archivo.
