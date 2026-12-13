# Informe de coyuntura económica del Meta 2023-2026: scripts de replicación

Informe publicado: https://doi.org/10.5281/zenodo.25137478

Esta carpeta reproduce el informe del Meta: procesa las bases de datos, calcula las tablas, dibuja
las figuras y genera el documento en Word y PDF con formato APA.

## Estructura

| Archivo | Qué hace |
|---|---|
| rutas.py | Ubica la carpeta Data y busca cada archivo por su nombre. |
| estilo.py | Paleta de colores, tamaño de las figuras, formato de números en español y funciones de TerriData. |
| procesamiento_meta.py | Todo el procesamiento de datos, tablas y figuras, dividido en 64 secciones con título. |
| tablas_apa.py | Convierte las tablas CSV al formato del documento (lo ejecuta la última sección). |
| datos_transcritos/ | Cifras del perfil departamental del MinCIT (comercio exterior, turismo y empresas) transcritas a CSV. |
| documento/capitulo1.js a capitulo5.js | Texto del informe, capítulo por capítulo. |
| documento/construir_documento.js | Genera el Word en formato APA con índices, figuras y tablas. |
| documento/paginas_indice.py | Lee el PDF y encuentra la página de cada título, tabla y figura. |
| ejecutar_todo.sh | Ejecuta todo en orden y produce documento/informe.docx e informe.pdf. |

## Cómo ejecutarlo

    pip install -r requisitos.txt
    npm install
    bash ejecutar_todo.sh

El procesamiento tarda entre tres y cinco minutos y necesita unos 4 GB de memoria.

## Cómo está organizado el procesamiento

El informe del Meta fue el primero de la serie y su análisis se construyó por etapas, de modo que
`procesamiento_meta.py` conserva el orden real en que se hicieron los cálculos. Por eso algunas
secciones rehacen figuras de secciones anteriores con correcciones de formato. La versión final de
cada figura es la última que se escribe, y el documento usa las carpetas `figuras2/` y `figuras3/`.
Las secciones de inspección, que solo imprimían información para revisar los archivos, se dejaron
porque explican cómo se identificaron las hojas y filas de cada anexo.

Tres secciones del análisis original se interrumpieron con un error y su trabajo se rehízo en
secciones posteriores. En el script se conserva la parte que sí se ejecutó y se indica con un
comentario dónde termina.

## Datos que utiliza

| Archivo | Fuente | Carpeta en Data |
|---|---|---|
| anex-PIBDep-TotalDep-2025pr.xlsx, anex-PIBDep-departamento-2025pr.xlsx, anex-PIBDep-Activecono-2025pr.xlsx | DANE, cuentas departamentales | 01_DANE/cuentas_departamentales_pib |
| anex-IPC-nov2026.xlsx, anex-IPC-CiudadesAnuales-nov2026.xlsx | DANE, índice de precios al consumidor | 01_DANE/ipc_precios |
| anex-GEIHDepartamentos-2025.xls | DANE, GEIH por departamentos | 01_DANE/mercado_laboral_geih |
| anex-PMDepartamental-2025.xlsx | DANE, pobreza monetaria departamental | 01_DANE/pobreza |
| nacimientos_dane_2024.xlsx, nacimientos_dane_2025.xlsx | DANE, estadísticas vitales | 01_DANE/estadisticas_vitales_nacimientos |
| MGN_ADM_MPIO_GRAFICO.shp (y archivos que lo acompañan) | DANE, marco geoestadístico | 01_DANE/cartografia_mgn |
| td_seleccion.txt, terridata_meta_colombia.txt | DNP, TerriData | 02_DNP/terridata/extracto_meta |
| HistoricoOEC_Con_SGR_Para_Municipios_Periodo_2000_2025.xlsx | DNP, operaciones efectivas de caja | 02_DNP/finanzas_territoriales |
| Produccion_Fiscalizada_Crudo_2019.xlsx a 2026 | ANH | 04_ANH_hidrocarburos/produccion_crudo |
| Reporte_Delito_Violencia_Intrafamiliar_Polic_a_Nacional.csv, Reporte__Delitos_sexuales_Polic_a_Nacional.csv | Policía Nacional | 06_Conflicto_violencia_y_seguridad/policia_violencia_genero |
| victimas_meta_agregado_9qih-4vkc.csv | Unidad para las Víctimas, Registro Único de Víctimas | 06_Conflicto_violencia_y_seguridad/uariv_victimas |
| MEN_ESTADISTICAS_EN_EDUCACION_EN_PREESCOLAR__B_SICA_Y_MEDIA_POR_DEPARTAMENTO.csv | Ministerio de Educación | 07_Salud_y_educacion/men_educacion |
| indice-departamental-de-competitividad-2026.pdf | Consejo Privado de Competitividad y Universidad del Rosario | 08_Comercio_y_competitividad/indice_competitividad |

## Notas para quien replique el análisis

- **Datos del MinCIT.** Las cifras de comercio exterior, turismo y tejido empresarial se transcribieron
  del perfil departamental del Meta de noviembre de 2026 a los CSV de `datos_transcritos/`.
- **Competitividad.** Las posiciones del Meta en los pilares del IDC 2026 se transcribieron de la ficha
  departamental del PDF.
- **Compatibilidad.** El análisis original se hizo con pandas 2. Para que funcione también con pandas 3
  se cambió la conversión de columnas a texto (`.map(str)` en lugar de `.astype(str)`), sin efecto en
  los resultados.

## Comprobación

El informe se regeneró desde cero con este código y las bases originales. El texto del PDF obtenido
es idéntico al del informe publicado en Zenodo, y las 41 tablas y 89 de las 90 figuras coinciden
archivo por archivo. La única diferencia está en la figura del balance fiscal municipal, en la que
el signo menos tipográfico del título del eje se reemplazó por un guion simple.
