# Scripts de replicación de los informes de coyuntura económica

Esta carpeta contiene el código con el que se produjeron los informes de coyuntura económica
publicados en Zenodo por Dorcas Saray Caicedo Mosquera (Universidad de los Llanos). Las carpetas
meta, casanare, arauca y vichada corresponden cada una a un departamento. La carpeta regiones produce
los seis informes de las regiones naturales de Colombia y el informe comparativo entre regiones. Todas
permiten reproducir, a partir de las bases de datos originales, las cifras, tablas y figuras de cada
informe, además del documento en Word y PDF.

| Carpeta | Informe | DOI |
|---|---|---|
| meta | Coyuntura económica del Meta 2023-2026 | https://doi.org/10.5281/zenodo.25137478 |
| casanare | Coyuntura económica de Casanare 2023-2026 | https://doi.org/10.5281/zenodo.25139076 |
| arauca | Coyuntura económica de Arauca 2023-2026 | https://doi.org/10.5281/zenodo.25139555 |
| vichada | Coyuntura económica de Vichada 2023-2026 | https://doi.org/10.5281/zenodo.25140954 |
| regiones | Coyuntura económica de la Orinoquía 2023-2026 | https://doi.org/10.5281/zenodo.25141262 |
| regiones | Coyuntura económica de la región Caribe 2023-2026 | https://doi.org/10.5281/zenodo.25141256 |
| regiones | Coyuntura económica de la región Andina 2023-2026 | https://doi.org/10.5281/zenodo.25141258 |
| regiones | Coyuntura económica de la región Pacífica 2023-2026 | https://doi.org/10.5281/zenodo.25141260 |
| regiones | Coyuntura económica de la Amazonía 2023-2026 | https://doi.org/10.5281/zenodo.25141264 |
| regiones | Coyuntura económica de la región Insular 2023-2026 | https://doi.org/10.5281/zenodo.25141266 |
| regiones | Coyuntura económica de las regiones de Colombia 2023-2026: comparativo de las seis regiones | https://doi.org/10.5281/zenodo.25141270 |

## Informes regionales

Los informes regionales agregan los datos de los departamentos de cada región. Los valores regionales
de tasas y porcentajes son promedios ponderados por la población de cada departamento mientras que el
PIB, la población y las víctimas se suman directamente. En cada informe regional los departamentos se
comparan entre sí y con el promedio nacional. La región Insular, que tiene un solo departamento, se
compara con las otras cinco regiones. El orden de ejecución está en `regiones/README.md`.

## Requisitos

1. Python 3.10 o superior. Las librerías están en el archivo `requisitos.txt` de cada carpeta y se
   instalan con `pip install -r requisitos.txt`.
2. Node.js 18 o superior y el paquete `docx`, que se instala dentro de cada carpeta con `npm install`.
3. LibreOffice, para convertir el Word a PDF (comando `soffice`).
4. Poppler, para leer el PDF y numerar los índices (comandos `pdfinfo` y `pdftotext`).

## Dónde están los datos

Los scripts buscan cada archivo por su nombre dentro de la carpeta `sara/Data`, que está organizada
por fuente (01_DANE, 02_DNP, 04_ANH_hidrocarburos, etc.). Si la carpeta Data está en otro lugar, se
indica su ubicación antes de ejecutar:

    export DATOS_INFORMES="/ruta/a/Data"        (macOS o Linux)
    set DATOS_INFORMES=C:\ruta\a\Data           (Windows)

## Cómo reproducir un informe

    cd arauca
    pip install -r requisitos.txt
    npm install
    bash ejecutar_todo.sh

Al terminar, el informe queda en `documento/informe.docx` y `documento/informe.pdf`. Los informes
regionales se generan de otra forma, descrita en `regiones/README.md`. Los pasos
también pueden ejecutarse uno por uno, en el orden de su número, como se explica en el README de
cada departamento.

## Comprobación

Antes de publicar las carpetas meta, casanare y arauca se ejecutó cada informe desde cero con las
bases de datos originales. El texto de los tres PDF regenerados es idéntico al de los informes publicados, al igual que las
tablas y las figuras, con una sola excepción explicada en el README del Meta.
