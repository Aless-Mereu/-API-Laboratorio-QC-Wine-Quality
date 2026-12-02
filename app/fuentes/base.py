"""Contrato de una fuente externa de muestras."""
from abc import ABC, abstractmethod

from app.schemas.muestra import Muestra


class FuenteMuestras(ABC):
    """Interfaz que cumple cualquier origen de datos (UCI, un fake de tests...).
    El servicio de recarga depende de esta clase, no de UCI en concreto."""

    @abstractmethod
    def descargar(self) -> list[Muestra]:
        """Devuelve todas las muestras ya validadas (sin id: lo asigna el repositorio).
        Debe lanzar FuenteNoDisponible si no puede obtenerlas."""
        ...
