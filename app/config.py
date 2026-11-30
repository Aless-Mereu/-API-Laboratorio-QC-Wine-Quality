import os
from pathlib import Path

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent

RUTA_DATOS = Path(os.environ.get("RUTA_DATOS", RAIZ_PROYECTO / "data" / "muestras.json"))

TITULO_API = "API Laboratorio QC · Wine Quality"
VERSION_API = "0.2"
DESCRIPCION_API = "Registro de análisis fisicoquímicos de muestras de vino (UCI Wine Quality, CC BY 4.0)."