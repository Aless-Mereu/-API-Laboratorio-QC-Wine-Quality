from pydantic import ValidationError

from app.exceptions import DatosInvalidos, MuestraNoEncontrada
from app.repositories.base import RepositorioMuestras
from app.schemas.muestra import FiltrosMuestras, ListaMuestrasOut, Muestra, MuestraOut, MuestraParcial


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
    
    def crear(self, muestra: Muestra) -> MuestraOut:
        return self._repo.crear(muestra)

    def reemplazar(self, muestra_id: int, muestra: Muestra) -> MuestraOut:
        actualizada = self._repo.reemplazar(muestra_id, muestra)
        if actualizada is None:
            raise MuestraNoEncontrada(muestra_id)
        return actualizada

    def actualizar(self, muestra_id: int, cambios: MuestraParcial) -> MuestraOut:
        actual = self.obtener(muestra_id)
        combinada = actual.model_dump(exclude={"id"}) | cambios.model_dump(exclude_unset=True)
        try:
            muestra = Muestra.model_validate(combinada)
        except ValidationError as exc:
            raise DatosInvalidos(exc.errors(include_url=False, include_context=False)) from exc
        return self.reemplazar(muestra_id, muestra)

    def borrar(self, muestra_id: int) -> None:
        if not self._repo.borrar(muestra_id):
            raise MuestraNoEncontrada(muestra_id)