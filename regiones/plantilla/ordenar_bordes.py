"""Ordena los bordes de párrafo (w:pBdr) como exige el esquema de Word: top, left, bottom, right."""
import re
import sys
import zipfile

ruta = sys.argv[1]
z = zipfile.ZipFile(ruta)
partes = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
z.close()
xml = partes["word/document.xml"].decode("utf8")
ORDEN = ["top", "left", "bottom", "right", "between", "bar"]


def ordenar(m):
    hijos = re.findall(r"<w:(\w+) [^>]*/>", m.group(1))
    elems = dict(zip(hijos, re.findall(r"<w:\w+ [^>]*/>", m.group(1))))
    return "<w:pBdr>" + "".join(elems[k] for k in ORDEN if k in elems) + "</w:pBdr>"


partes["word/document.xml"] = re.sub(r"<w:pBdr>(.*?)</w:pBdr>", ordenar, xml).encode("utf8")
with zipfile.ZipFile(ruta, "w", zipfile.ZIP_DEFLATED) as z:
    for n, b in partes.items():
        z.writestr(n, b)
