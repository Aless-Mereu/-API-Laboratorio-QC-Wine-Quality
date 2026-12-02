"""Caso de uso: resincronizar los datos con la fuente externa."""
import logging

from app.fuentes.base import FuenteMuestras
from app.repositories.base import RepositorioMuestras

logger = logging.getLogger(__name__)


class ServicioRecarga:
    def __init__(self, repositorio: RepositorioMuestras, fuente: FuenteMuestras):
        self._repo = repositorio
        self._fuente = fuente

    def recargar(self) -> int:
        """Descarga y sustituye todas las muestras. Devuelve cuántas quedan cargadas.
        Propaga FuenteNoDisponible si la fuente falla (-> 503)."""
        muestras = self._fuente.descargar()  # si falla, el repositorio queda intacto
        # Solo se llega aquí si la descarga fue completa: nunca se deja el almacén
        # a medias ni vacío por culpa de un fallo de la fuente.
        total = self._repo.reemplazar_todas(muestras)
        logger.info("Recarga completada: %d muestras", total)
        return total
