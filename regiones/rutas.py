"""
Ubicación de las bases de datos usadas por los scripts del informe.

Los scripts no escriben rutas completas de los archivos. En su lugar buscan
cada archivo por su nombre dentro de la carpeta Data, de modo que siguen
funcionando aunque las subcarpetas se reorganicen.

La carpeta Data se define así, en este orden de prioridad:
1. La variable de entorno DATOS_INFORMES, si existe.
   Ejemplo en macOS o Linux:  export DATOS_INFORMES="/ruta/a/sara/Data"
2. Si no existe la variable, la carpeta sara/Data, que se encuentra cuatro
   niveles por encima de la carpeta de este script
   (sara/portafolio/investigaciones/scripts-replicacion/<departamento>).
"""

import os
from pathlib import Path

CARPETA_SCRIPT = Path(__file__).resolve().parent
if os.environ.get("DATOS_INFORMES"):
    DATOS = Path(os.environ["DATOS_INFORMES"])
else:
    DATOS = CARPETA_SCRIPT.parents[3] / "Data"


def archivo(nombre):
    """Devuelve la ruta del archivo cuyo nombre coincide con `nombre`.

    Se acepta también una ruta parcial (por ejemplo 'dane_pib/archivo.xlsx'):
    en ese caso solo se usa el nombre final del archivo.
    """
    nombre = Path(nombre).name
    encontrados = sorted(p for p in DATOS.rglob(nombre) if "_to_delete" not in p.parts)
    if not encontrados:
        raise FileNotFoundError(
            f"No se encontró '{nombre}' dentro de {DATOS}. "
            "Revise que la carpeta Data esté completa o defina DATOS_INFORMES."
        )
    return str(encontrados[0])


def archivos(patron):
    """Devuelve, ordenadas, todas las rutas que cumplen un patrón como '*Crudo_20*.xlsx'."""
    return [str(p) for p in sorted(DATOS.rglob(patron)) if "_to_delete" not in p.parts]
