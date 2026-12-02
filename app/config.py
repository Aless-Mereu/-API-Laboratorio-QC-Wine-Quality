"""Configuración de la aplicación.

Todo lo que cambia entre entornos (local, Docker, tests) se lee de variables de
entorno, con un valor por defecto razonable. Así no hay que tocar código para
desplegar en otro sitio.
"""
import os
from pathlib import Path

# Carpeta raíz del proyecto (dos niveles por encima de este fichero: app/config.py -> raíz).
RAIZ_PROYECTO = Path(__file__).resolve().parent.parent

# JSON con las muestras que se cargan al arrancar. Se puede cambiar con RUTA_DATOS.
RUTA_DATOS = Path(os.environ.get("RUTA_DATOS", RAIZ_PROYECTO / "data" / "muestras.json"))

# Metadatos que FastAPI muestra en /docs.
TITULO_API = "API Laboratorio QC · Wine Quality"
VERSION_API = "0.3"
DESCRIPCION_API = "Registro de análisis fisicoquímicos de muestras de vino (UCI Wine Quality, CC BY 4.0)."

# Clave que deben enviar las operaciones de escritura en la cabecera X-API-Key.
# Si no se define queda en None: la API arranca, pero las escrituras responden 500
# (ver app/api/seguridad.py). Nunca se escribe aquí en claro: se pasa por entorno.
API_KEY = os.environ.get("API_KEY")

# URL de descarga del dataset original. El "{}" se sustituye por "red" o "white",
# porque UCI publica un CSV por tipo de vino (ver app/fuentes/uci.py).
URL_FUENTE = os.environ.get(
    "URL_FUENTE",
    "https://archive.ics.uci.edu/ml/machine-learning-databases/wine-quality/winequality-{}.csv",
)
# Segundos máximos de espera a la fuente externa antes de darla por caída.
TIMEOUT_FUENTE = float(os.environ.get("TIMEOUT_FUENTE", "30"))
