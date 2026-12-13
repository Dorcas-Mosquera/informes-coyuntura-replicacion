"""
Busca en el PDF la página donde aparece cada título, tabla y figura, para escribir el índice.

Uso, desde la carpeta documento:  python paginas_indice.py informe.pdf
Lee indices_tpl.json (lo crea construir_documento.js) y escribe paginas_tpl.json.
Requiere las utilidades pdfinfo y pdftotext (paquete poppler).
"""
import json, re, subprocess, sys

pdf = sys.argv[1]
n = int(
    re.search(
        r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout
    ).group(1)
)
pages = [
    subprocess.run(
        ["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"], capture_output=True, text=True
    ).stdout
    for i in range(1, n + 1)
]
norm = lambda s: re.sub(r"\s+", " ", s).strip()
lines = [[norm(l) for l in p.splitlines() if norm(l)] for p in pages]
# inicio del cuerpo: primera página sin líneas de índice (puntos guía) que tenga "Introducción"
start = next(i for i, ls in enumerate(lines) if "Introducción" in ls and not any("...." in l for l in ls))
idx = json.load(open("indices_tpl.json"))
out = {}
cur = start


def find(pred, frm):
    for i in range(frm, n):
        if any(pred(l) for l in lines[i]):
            return i
    return None


for e in idx["toc"]:
    t = norm(e["text"])
    key = t[:45]
    i = find(lambda l: l.startswith(key) or (len(t) > 45 and key in l), cur)
    if i is None:
        print("NO", t)
        continue
    out[e["key"]] = i + 1
    cur = i
for grp in ("lot", "lof"):
    cur = start
    for e in idx[grp]:
        k = e["key"]
        i = find(lambda l: l == k or l.startswith(k + "."), cur)
        if i is None:
            print("NO", k)
            continue
        out[k] = i + 1
        cur = i
json.dump(out, open("paginas_tpl.json", "w"))
print("inicio cuerpo pág.", start + 1, "| entradas", len(out), "| última figura", out.get("Figura 90"))
