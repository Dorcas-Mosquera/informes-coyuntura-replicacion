#!/usr/bin/env bash
# Ejecuta de principio a fin el informe del Meta: datos, figuras, tablas, Word y PDF.
# Uso, desde la carpeta meta:  bash ejecutar_todo.sh
# Requisitos: Python 3.10 o superior con las librerías de requisitos.txt, Node.js con el paquete docx,
# LibreOffice (comando soffice) y poppler (pdfinfo y pdftotext).
set -e
cd "$(dirname "$0")"

echo "1. Procesamiento de datos, tablas y figuras (tarda unos minutos)"
python procesamiento_meta.py > registro_procesamiento.txt

echo "2. Documento Word y PDF"
cd documento
EXPORTAR='pdf:writer_pdf_Export:{"UseLosslessCompression":{"type":"boolean","value":"true"},"ReduceImageResolution":{"type":"boolean","value":"false"},"ExportBookmarks":{"type":"boolean","value":"true"}}'
node construir_documento.js
# Tres pasadas para que los números de página de los índices queden estables
for pasada in 1 2 3; do
  soffice --headless --convert-to "$EXPORTAR" informe.docx > /dev/null 2>&1
  python paginas_indice.py informe.pdf
  node construir_documento.js paginas.json
done
soffice --headless --convert-to "$EXPORTAR" informe.docx > /dev/null 2>&1
echo "Listo: documento/informe.docx y documento/informe.pdf"
