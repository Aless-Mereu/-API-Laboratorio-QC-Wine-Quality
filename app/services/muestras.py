from app.exceptions import MuestraNoEncontrada
from app.repositories.base import RepositorioMuestras
from app.schemas.muestra import FiltrosMuestras, ListaMuestrasOut, MuestraOut


class ServicioMuestras:
    def __init__(self, repositorio: RepositorioMuestras):
        self._repo = repositorio

    def listar(self, filtros: FiltrosMuestras, limite: int, desplazamiento: int) -> ListaMuestrasOut:
        total, resultados = self._repo.listar(filtros, limite, desplazamiento)
        return ListaMuestrasOut(total=total, limite=limite,
                                desplazamiento=desplazamiento, resultados=resultados)

    def obtener(self, muestra_id: int) -> MuestraOut:
        muestra = self._repo.obtener(muestra_id)
        if muestra is None:
            raise MuestraNoEncontrada(muestra_id)
        return muestra

    def contar(self) -> int:
        return self._repo.contar()