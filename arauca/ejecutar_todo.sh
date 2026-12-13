#!/usr/bin/env bash
# Ejecuta de principio a fin el informe del departamento: datos, figuras, tablas, Word y PDF.
# Uso, desde la carpeta del departamento:  bash ejecutar_todo.sh
# Requisitos: Python 3.10 o superior con las librerías de requisitos.txt, Node.js con el paquete docx,
# LibreOffice (comando soffice) y poppler (pdfinfo y pdftotext).
set -e
cd "$(dirname "$0")"

echo "1. Procesamiento de datos y figuras"
for script in 0*.py; do
  echo "   - $script"
  python "$script" > /dev/null
done

echo "2. Documento Word y PDF"
cd documento
EXPORTAR='pdf:writer_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"},"ReduceImageResolution":{"type":"boolean","value":"false"},"ExportBookmarks":{"type":"boolean","value":"true"}}'
node construir_documento.js informe.docx
# Tres pasadas: en cada una se exporta el PDF, se leen las páginas de títulos, tablas y figuras
# y se vuelve a generar el Word con esos números en el índice.
for pasada in 1 2 3; do
  soffice --headless --convert-to "$EXPORTAR" informe.docx > /dev/null 2>&1
  python paginas_indice.py informe.pdf
  node construir_documento.js informe.docx paginas_tpl.json
done
soffice --headless --convert-to "$EXPORTAR" informe.docx > /dev/null 2>&1
echo "Listo: documento/informe.docx y documento/informe.pdf"
