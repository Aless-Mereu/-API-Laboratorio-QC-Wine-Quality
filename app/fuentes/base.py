from abc import ABC, abstractmethod

from app.schemas.muestra import Muestra


class FuenteMuestras(ABC):
    @abstractmethod
    def descargar(self) -> list[Muestra]: ...
