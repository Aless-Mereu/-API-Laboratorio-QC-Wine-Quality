# descargar_datos.py — Hito 1: descarga el dataset Wine Quality (UCI) y lo guarda en muestras.json
# Fuente: Cortez et al. (2009), UCI Machine Learning Repository, licencia CC BY 4.0
import csv
import io
import json
import logging
from pathlib import Path

import requests

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("descarga")

URL_BASE = "https://archive.ics.uci.edu/ml/machine-learning-databases/wine-quality/winequality-{}.csv"
FICHEROS = {"tinto": "red", "blanco": "white"}

COLUMNAS = {
    "fixed acidity": "acidez_fija",
    "volatile acidity": "acidez_volatil",
    "citric acid": "acido_citrico",
    "residual sugar": "azucar_residual",
    "chlorides": "cloruros",
    "free sulfur dioxide": "so2_libre",
    "total sulfur dioxide": "so2_total",
    "density": "densidad",
    "pH": "ph",
    "sulphates": "sulfatos",
    "alcohol": "alcohol",
    "quality": "calidad",
}


def descargar(tipo: str, nombre_uci: str) -> list[dict]:
    r = requests.get(URL_BASE.format(nombre_uci), timeout=30)
    r.raise_for_status()
    lector = csv.DictReader(io.StringIO(r.text), delimiter=";")
    muestras = []
    for fila in lector:
        muestra = {"tipo": tipo}
        for original, nuevo in COLUMNAS.items():
            valor = fila[original]
            muestra[nuevo] = int(valor) if nuevo == "calidad" else float(valor)
        muestras.append(muestra)
    logger.info(f"{tipo}: {len(muestras)} muestras descargadas")
    return muestras


def main():
    muestras = []
    for tipo, nombre_uci in FICHEROS.items():
        muestras.extend(descargar(tipo, nombre_uci))

    for i, muestra in enumerate(muestras, start=1):
        muestra["id"] = i

    destino = Path(__file__).with_name("muestras.json")
    destino.write_text(json.dumps(muestras, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"{len(muestras)} muestras guardadas en {destino.name}")


if __name__ == "__main__":
    main()