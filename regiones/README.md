# Informes regionales de coyuntura económica 2023-2026

Scripts que producen los seis informes de las regiones naturales de Colombia (Caribe, Andina, Pacífica, Orinoquía, Amazonía e Insular) y el informe comparativo entre regiones.

## Requisitos

Los mismos de los informes departamentales: `pip install -r requisitos.txt` y `npm install` dentro de esta carpeta, además de LibreOffice (`soffice`) y poppler (`pdfinfo` y `pdftotext`).

## Orden de ejecución

1. `python 01_panel_departamental.py` arma el panel de los 33 territorios y los agregados regionales (carpeta `tablas/` y `datos_regiones.json`).
2. `python 02_informe_region.py <Región>` dibuja las figuras y las tablas de una región.
3. `python 03_texto_region.py <Región>` redacta los capítulos a partir de las cifras.
4. `python 04_portada_region.py <Región> <DOI>` escribe la portada, el resumen, la cita y las referencias.
5. `bash 05_construir.sh <carpeta>` genera el Word y el PDF con la plantilla del portafolio (carpeta `plantilla/`).
6. `python 06_comparativo.py` y `python 07_portada_comparativo.py <DOI>` hacen lo mismo para el informe comparativo; luego `bash 05_construir.sh comparativo`.

`node check_reglas.js ./<carpeta>/documento` revisa las reglas de redacción de la serie. La variable `DATOS_INFORMES` indica la carpeta Data; `VALIDADOR` la ruta del validador de Word (opcional).

Las regiones con un solo departamento (Insular) se comparan con las demás regiones. Los valores regionales de tasas y porcentajes son promedios ponderados por población.
