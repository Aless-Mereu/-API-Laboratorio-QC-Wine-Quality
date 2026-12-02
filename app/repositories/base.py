"""Contrato del almacén de muestras."""
from abc import ABC, abstractmethod

from app.schemas.muestra import FiltrosMuestras, Muestra, MuestraOut


class RepositorioMuestras(ABC):
    """Interfaz que debe cumplir cualquier almacén (memoria, base de datos...).
    El servicio depende de esta clase, así que cambiar de almacén no lo afecta.
    Los repositorios no lanzan errores HTTP: devuelven None/False y el servicio decide."""

    @abstractmethod
    def obtener(self, muestra_id: int) -> MuestraOut | None:
        """Devuelve la muestra, o None si no existe."""
        ...

    @abstractmethod
    def listar(self, filtros: FiltrosMuestras, limite: int,
               desplazamiento: int) -> tuple[int, list[MuestraOut]]:
        """Devuelve (total que cumple los filtros, página pedida). El total se calcula
        ANTES de paginar, para que el cliente sepa cuántas páginas hay."""
        ...

    @abstractmethod
    def contar(self) -> int:
        """Nº total de muestras, sin filtros."""
        ...

    @abstractmethod
    def crear(self, muestra: Muestra) -> MuestraOut:
        """Guarda una muestra nueva y le asigna un id."""
        ...

    @abstractmethod
    def reemplazar(self, muestra_id: int, muestra: Muestra) -> MuestraOut | None:
        """Sustituye la muestra entera conservando su id. None si el id no existe."""
        ...

    @abstractmethod
    def borrar(self, muestra_id: int) -> bool:
        """True si existía y se borró; False si no existía."""
        ...

    @abstractmethod
    def reemplazar_todas(self, muestras: list[Muestra]) -> int:
        """Sustituye TODO el contenido (usado por la recarga). Devuelve cuántas quedan."""
        ...
