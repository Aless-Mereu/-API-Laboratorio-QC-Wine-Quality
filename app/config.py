import os
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent

RUTA_DATOS = Path(os.environ.get("RUTA_DATOS", RAIZ_PROYECTO / "data" / "muestras.json"))

TITULO_API = "API Laboratorio QC · Wine Quality"
VERSION_API = "0.3"
DESCRIPCION_API = "Registro de análisis fisicoquímicos de muestras de vino (UCI Wine Quality, CC BY 4.0)."

API_KEY = os.environ.get("API_KEY")

URL_FUENTE = os.environ.get(
    "URL_FUENTE",
    "https://archive.ics.uci.edu/ml/machine-learning-databases/wine-quality/winequality-{}.csv",
)
TIMEOUT_FUENTE = float(os.environ.get("TIMEOUT_FUENTE", "30"))
