import logging

from app.fuentes.base import FuenteMuestras
from app.repositories.base import RepositorioMuestras

logger = logging.getLogger(__name__)


class ServicioRecarga:
    def __init__(self, repositorio: RepositorioMuestras, fuente: FuenteMuestras):
        self._repo = repositorio
        self._fuente = fuente

    def recargar(self) -> int:
        muestras = self._fuente.descargar()  # si falla, el repositorio queda intacto
        total = self._repo.reemplazar_todas(muestras)
        logger.info("Recarga completada: %d muestras", total)
        return total
