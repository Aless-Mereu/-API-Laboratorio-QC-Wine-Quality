import json
from collections.abc import Iterable
from pathlib import Path
from itertools import count

from app.repositories.base import RepositorioMuestras
from app.schemas.muestra import FiltrosMuestras, MuestraOut, Muestra

class RepositorioMuestrasMemoria(RepositorioMuestras):
    def __init__(self, muestras: Iterable[MuestraOut]):
        self._muestras: dict[int, MuestraOut] = {m.id: m for m in muestras}
        self._ids = count(max(self._muestras, default=0) + 1)

    @classmethod
    def desde_json(cls, ruta: Path) -> "RepositorioMuestrasMemoria":
        filas = json.loads(ruta.read_text(encoding="utf-8"))
        return cls(MuestraOut(**fila) for fila in filas)

    def obtener(self, muestra_id: int) -> MuestraOut | None:
        return self._muestras.get(muestra_id)

    def listar(self, filtros: FiltrosMuestras, limite: int,
               desplazamiento: int) -> tuple[int, list[MuestraOut]]:
        datos = [m for m in self._muestras.values() if self._cumple(m, filtros)]
        return len(datos), datos[desplazamiento:desplazamiento + limite]

    def contar(self) -> int:
        return len(self._muestras)
    
    def crear(self, muestra: Muestra) -> MuestraOut:
        nueva = MuestraOut(id=next(self._ids), **muestra.model_dump())
        self._muestras[nueva.id] = nueva
        return nueva

    def reemplazar(self, muestra_id: int, muestra: Muestra) -> MuestraOut | None:
        if muestra_id not in self._muestras:
            return None
        actualizada = MuestraOut(id=muestra_id, **muestra.model_dump())
        self._muestras[muestra_id] = actualizada
        return actualizada

    def borrar(self, muestra_id: int) -> bool:
        return self._muestras.pop(muestra_id, None) is not None

    def reemplazar_todas(self, muestras: list[Muestra]) -> int:
        self._muestras = {i: MuestraOut(id=i, **m.model_dump()) for i, m in enumerate(muestras, start=1)}
        self._ids = count(len(self._muestras) + 1)
        return len(self._muestras)

    @staticmethod
    def _cumple(m: MuestraOut, f: FiltrosMuestras) -> bool:
        return (
            (f.tipo is None or m.tipo == f.tipo)
            and (f.calidad_min is None or m.calidad >= f.calidad_min)
            and (f.calidad_max is None or m.calidad <= f.calidad_max)
            and (f.ph_min is None or m.ph >= f.ph_min)
            and (f.ph_max is None or m.ph <= f.ph_max)
            and (f.alcohol_min is None or m.alcohol >= f.alcohol_min)
            and (f.alcohol_max is None or m.alcohol <= f.alcohol_max)
        )