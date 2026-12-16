"""Fuente 3: API pública de inflación de Colombia.

Consulta la API del Banco Mundial (indicador FP.CPI.TOTL.ZG). Si no hay conexión,
usa el respaldo local con las cifras oficiales del DANE (variación anual del IPC, diciembre a diciembre).
"""
import json
from pathlib import Path
import urllib.request

URL = "https://api.worldbank.org/v2/country/COL/indicator/FP.CPI.TOTL.ZG?format=json&date=2023:2024"
RESPALDO = Path(__file__).resolve().parents[1] / "fuentes" / "api_inflacion_respaldo.json"

def obtener_inflacion(timeout=10):
    try:
        with urllib.request.urlopen(URL, timeout=timeout) as r:
            datos = json.load(r)[1]
        filas = [{"anio": int(d["date"]), "inflacion_pct": round(d["value"], 2), "fuente": "API Banco Mundial (FP.CPI.TOTL.ZG, promedio anual)"}
                 for d in datos if d["value"] is not None]
        if filas:
            return sorted(filas, key=lambda f: f["anio"])
    except Exception as e:
        print(f"  API no disponible ({type(e).__name__}); se usa el respaldo local")
    return json.load(open(RESPALDO, encoding="utf-8"))["datos"]

if __name__ == "__main__":
    print(obtener_inflacion())
