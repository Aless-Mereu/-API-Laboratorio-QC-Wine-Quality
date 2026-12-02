from functools import lru_cache

from fastapi import Depends

from app.config import RUTA_DATOS, TIMEOUT_FUENTE, URL_FUENTE
from app.fuentes.base import FuenteMuestras
from app.fuentes.uci import FuenteUCI
from app.repositories.base import RepositorioMuestras
from app.repositories.memoria import RepositorioMuestrasMemoria
from app.services.muestras import ServicioMuestras
from app.services.recarga import ServicioRecarga


@lru_cache
def get_repositorio() -> RepositorioMuestras:
    return RepositorioMuestrasMemoria.desde_json(RUTA_DATOS)


def get_fuente() -> FuenteMuestras:
    return FuenteUCI(URL_FUENTE, TIMEOUT_FUENTE)


def get_servicio(repo: RepositorioMuestras = Depends(get_repositorio)) -> ServicioMuestras:
    return ServicioMuestras(repo)


def get_servicio_recarga(repo: RepositorioMuestras = Depends(get_repositorio),
                         fuente: FuenteMuestras = Depends(get_fuente)) -> ServicioRecarga:
    return ServicioRecarga(repo, fuente)
