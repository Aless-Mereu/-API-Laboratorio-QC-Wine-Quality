"""Lógica de negocio de las muestras. No conoce HTTP ni cómo se almacenan los datos:
habla con el repositorio (interfaz) y lanza excepciones de dominio."""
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
        """Devuelve la muestra o lanza MuestraNoEncontrada (-> 404)."""
        muestra = self._repo.obtener(muestra_id)
        if muestra is None:
            raise MuestraNoEncontrada(muestra_id)
        return muestra

    def contar(self) -> int:
        return self._repo.contar()

    def crear(self, muestra: Muestra) -> MuestraOut:
        return self._repo.crear(muestra)

    def reemplazar(self, muestra_id: int, muestra: Muestra) -> MuestraOut:
        """PUT: sustituye la muestra entera. Lanza MuestraNoEncontrada si no existe."""
        actualizada = self._repo.reemplazar(muestra_id, muestra)
        if actualizada is None:
            raise MuestraNoEncontrada(muestra_id)
        return actualizada

    def actualizar(self, muestra_id: int, cambios: MuestraParcial) -> MuestraOut:
        """PATCH: aplica solo los campos enviados.
        Pasos: 1) obtener la actual (404 si no existe), 2) mezclarla con los cambios,
        3) volver a validar la muestra COMPLETA, 4) guardarla."""
        actual = self.obtener(muestra_id)
        # exclude={"id"}: Muestra no tiene id. exclude_unset=True: solo los campos que
        # el cliente envió (sin él, los None por defecto borrarían los valores actuales).
        # El operador | de diccionarios hace que los cambios pisen a los valores actuales.
        combinada = actual.model_dump(exclude={"id"}) | cambios.model_dump(exclude_unset=True)
        try:
            # Se revalida porque la combinación puede romper una regla entre campos
            # (p. ej. subir so2_libre por encima de so2_total, que ya estaba guardado).
            muestra = Muestra.model_validate(combinada)
        except ValidationError as exc:
            # Se convierte a nuestra excepción para que main.py la devuelva como 422.
            raise DatosInvalidos(exc.errors(include_url=False, include_context=False)) from exc
        return self.reemplazar(muestra_id, muestra)

    def borrar(self, muestra_id: int) -> None:
        if not self._repo.borrar(muestra_id):
            raise MuestraNoEncontrada(muestra_id)
