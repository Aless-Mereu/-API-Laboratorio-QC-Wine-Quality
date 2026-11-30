from functools import lru_cache

from fastapi import Depends

from app.config import RUTA_DATOS
from app.repositories.base import RepositorioMuestras
from app.repositories.memoria import RepositorioMuestrasMemoria
from app.services.muestras import ServicioMuestras


@lru_cache
def get_repositorio() -> RepositorioMuestras:
    return RepositorioMuestrasMemoria.desde_json(RUTA_DATOS)


def get_servicio(repo: RepositorioMuestras = Depends(get_repositorio)) -> ServicioMuestras:
    return ServicioMuestras(repo)