from abc import ABC, abstractmethod

from app.schemas.muestra import FiltrosMuestras, Muestra, MuestraOut

class RepositorioMuestras(ABC):
    @abstractmethod
    def obtener(self, muestra_id: int) -> MuestraOut | None: ...

    @abstractmethod
    def listar(self, filtros: FiltrosMuestras, limite: int,
               desplazamiento: int) -> tuple[int, list[MuestraOut]]: ...

    @abstractmethod
    def contar(self) -> int: ...
    
    @abstractmethod
    def crear(self, muestra: Muestra) -> MuestraOut: ...

    @abstractmethod
    def reemplazar(self, muestra_id: int, muestra: Muestra) -> MuestraOut | None: ...

    @abstractmethod
    def borrar(self, muestra_id: int) -> bool: ...

    @abstractmethod
    def reemplazar_todas(self, muestras: list[Muestra]) -> int: ...