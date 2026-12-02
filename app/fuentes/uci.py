"""Fuente de datos real: dataset Wine Quality del repositorio UCI (CC BY 4.0)."""
import csv
import io
import logging

import requests

from app.exceptions import FuenteNoDisponible
from app.fuentes.base import FuenteMuestras
from app.schemas.muestra import Muestra, TipoVino

logger = logging.getLogger(__name__)

# UCI publica un CSV por tipo de vino. Mapea nuestro tipo con el nombre del fichero
# (se sustituye en el "{}" de la URL: winequality-red.csv / winequality-white.csv).
FICHEROS = {TipoVino.tinto: "red", TipoVino.blanco: "white"}

# Traduce las cabeceras originales del CSV (inglés) a los campos de Muestra (español).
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
        self._url_base = url_base  # URL con "{}" donde va "red" o "white"
        self._timeout = timeout    # segundos máximos de espera por fichero

    def descargar(self) -> list[Muestra]:
        """Descarga los dos CSV (tintos y blancos) y los junta en una sola lista."""
        muestras = []
        for tipo, nombre_uci in FICHEROS.items():
            muestras.extend(self._descargar_fichero(tipo, nombre_uci))
        logger.info("UCI: %d muestras descargadas", len(muestras))
        return muestras

    def _descargar_fichero(self, tipo: TipoVino, nombre_uci: str) -> list[Muestra]:
        url = self._url_base.format(nombre_uci)
        try:
            r = requests.get(url, timeout=self._timeout)
            r.raise_for_status()  # convierte un 404/500 de UCI en excepción
            # Los CSV de UCI usan ";" como separador. DictReader da cada fila como
            # un diccionario {cabecera: valor}, todo en texto.
            lector = csv.DictReader(io.StringIO(r.text), delimiter=";")
            return [self._convertir(tipo, fila) for fila in lector]
        except requests.RequestException as exc:
            # Sin conexión, timeout, DNS, error HTTP...: la fuente está caída.
            logger.error("Fuente UCI no disponible (%s): %s", url, exc)
            raise FuenteNoDisponible("La fuente de datos (UCI) no está disponible") from exc
        except (KeyError, ValueError) as exc:
            # KeyError: falta una columna esperada. ValueError: un valor no se puede
            # convertir o no pasa la validación de Muestra. La fuente respondió, pero
            # con un formato distinto al esperado.
            logger.error("Fuente UCI devolvió datos inesperados (%s): %s", url, exc)
            raise FuenteNoDisponible("La fuente de datos (UCI) devolvió un formato inesperado") from exc

    @staticmethod
    def _convertir(tipo: TipoVino, fila: dict) -> Muestra:
        """Convierte una fila del CSV en una Muestra validada. Pydantic transforma
        el texto en float/int al construirla."""
        datos = {nuevo: fila[original] for original, nuevo in COLUMNAS.items()}
        return Muestra(tipo=tipo, **datos)
