import csv
import io
import logging

import requests

from app.exceptions import FuenteNoDisponible
from app.fuentes.base import FuenteMuestras
from app.schemas.muestra import Muestra, TipoVino

logger = logging.getLogger(__name__)

FICHEROS = {TipoVino.tinto: "red", TipoVino.blanco: "white"}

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


class FuenteUCI(FuenteMuestras):
    def __init__(self, url_base: str, timeout: float):
        self._url_base = url_base
        self._timeout = timeout

    def descargar(self) -> list[Muestra]:
        muestras = []
        for tipo, nombre_uci in FICHEROS.items():
            muestras.extend(self._descargar_fichero(tipo, nombre_uci))
        logger.info("UCI: %d muestras descargadas", len(muestras))
        return muestras

    def _descargar_fichero(self, tipo: TipoVino, nombre_uci: str) -> list[Muestra]:
        url = self._url_base.format(nombre_uci)
        try:
            r = requests.get(url, timeout=self._timeout)
            r.raise_for_status()
            lector = csv.DictReader(io.StringIO(r.text), delimiter=";")
            return [self._convertir(tipo, fila) for fila in lector]
        except requests.RequestException as exc:
            logger.error("Fuente UCI no disponible (%s): %s", url, exc)
            raise FuenteNoDisponible("La fuente de datos (UCI) no está disponible") from exc
        except (KeyError, ValueError) as exc:
            logger.error("Fuente UCI devolvió datos inesperados (%s): %s", url, exc)
            raise FuenteNoDisponible("La fuente de datos (UCI) devolvió un formato inesperado") from exc

    @staticmethod
    def _convertir(tipo: TipoVino, fila: dict) -> Muestra:
        datos = {nuevo: fila[original] for original, nuevo in COLUMNAS.items()}
        return Muestra(tipo=tipo, **datos)
