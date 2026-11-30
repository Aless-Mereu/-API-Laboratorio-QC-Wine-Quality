import json
from collections.abc import Iterable
from pathlib import Path

from app.repositories.base import RepositorioMuestras
from app.schemas.muestra import FiltrosMuestras, MuestraOut


class RepositorioMuestrasMemoria(RepositorioMuestras):
    def __init__(self, muestras: Iterable[MuestraOut]):
        self._muestras: dict[int, MuestraOut] = {m.id: m for m in muestras}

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