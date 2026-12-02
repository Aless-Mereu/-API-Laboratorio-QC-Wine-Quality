# Descarga el dataset Wine Quality (UCI, CC BY 4.0) y lo guarda en data/muestras.json
# Uso (desde la raíz del proyecto): python -m scripts.descargar_datos
import json
import logging

from app.config import RUTA_DATOS, TIMEOUT_FUENTE, URL_FUENTE
from app.fuentes.uci import FuenteUCI

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
logger = logging.getLogger("descarga")


def main():
    muestras = FuenteUCI(URL_FUENTE, TIMEOUT_FUENTE).descargar()
    filas = [{"id": i, **m.model_dump(mode="json")} for i, m in enumerate(muestras, start=1)]

    RUTA_DATOS.parent.mkdir(parents=True, exist_ok=True)
    RUTA_DATOS.write_text(json.dumps(filas, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info(f"{len(filas)} muestras guardadas en {RUTA_DATOS}")


if __name__ == "__main__":
    main()
