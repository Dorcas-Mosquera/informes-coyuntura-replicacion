"""
Paso 0. Prepara el extracto de TerriData que usan los demás scripts.

TerriData (DNP) publica todos los indicadores territoriales en un archivo de
texto separado por barras verticales (|). Aquí se toma el extracto de la
Orinoquía, se conservan solo las filas del departamento y del total nacional,
y se convierte el valor numérico, que viene con punto de miles y coma
decimal (por ejemplo 4.364.124,00), a número.

Entrada: terridata_orinoquia.txt (carpeta Data/02_DNP/terridata).
Salida:  .cache/td.pkl, una tabla con las columnas originales más
         valor (número), anio (entero) y terr (nombre de la entidad).
"""

import os

import pandas as pd

from estilo import CODIGO_TERRIDATA
from rutas import archivo

tabla = pd.read_csv(archivo("terridata_orinoquia.txt"), sep="|", dtype=str)

# Solo el departamento y Colombia (código de entidad 01001)
td = tabla[tabla["Código Entidad"].isin([CODIGO_TERRIDATA, "01001"])].copy()

# Conversión del formato numérico colombiano: se quita el punto de miles y la coma pasa a punto
td["valor"] = pd.to_numeric(
    td["Dato Numérico"].str.replace(".", "", regex=False).str.replace(",", ".", regex=False),
    errors="coerce",
)
td["anio"] = td["Año"].astype(int)
td["terr"] = td["Entidad"]

os.makedirs(".cache", exist_ok=True)
td.to_pickle(".cache/td.pkl")
print("Filas guardadas en .cache/td.pkl:", len(td))
