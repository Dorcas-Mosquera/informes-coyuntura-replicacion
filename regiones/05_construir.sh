#!/bin/bash
# Paso 5. Construye el Word y el PDF del informe de una región (uso: bash 05_construir.sh caribe)
set -e
cd "$(dirname "$0")/$1/documento"
# Requiere Node.js con el paquete docx (npm install en esta carpeta), LibreOffice (soffice) y poppler.
# Si docx está instalado en otro lugar, defina NODE_PATH antes de ejecutar.
EXP='pdf:writer_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"},"ReduceImageResolution":{"type":"boolean","value":"false"},"ExportBookmarks":{"type":"boolean","value":"true"}}'
cp ../../plantilla/construir_documento.js ../../plantilla/paginas_indice.py .
node construir_documento.js informe.docx >/dev/null
for i in 1 2 3; do
  soffice --headless --convert-to "$EXP" informe.docx >/dev/null 2>&1
  python3 paginas_indice.py informe.pdf >/dev/null
  node construir_documento.js informe.docx paginas_tpl.json >/dev/null
done
soffice --headless --convert-to "$EXP" informe.docx >/dev/null 2>&1
python3 ../../plantilla/ordenar_bordes.py informe.docx
python3 "${VALIDADOR:-validate.py}" informe.docx 2>&1 | head -3
pdfinfo informe.pdf | grep Pages
