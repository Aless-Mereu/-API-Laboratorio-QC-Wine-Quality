from abc import ABC, abstractmethod

from app.schemas.muestra import FiltrosMuestras, MuestraOut


class RepositorioMuestras(ABC):
    @abstractmethod
    def obtener(self, muestra_id: int) -> MuestraOut | None: ...

    @abstractmethod
    def listar(self, filtros: FiltrosMuestras, limite: int,
               desplazamiento: int) -> tuple[int, list[MuestraOut]]: ...

    @abstractmethod
    def contar(self) -> int: ...