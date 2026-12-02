"""Inyección de dependencias: aquí se decide qué implementación concreta usa cada capa.

Las rutas piden un servicio con Depends(...); FastAPI llama a estas funciones y
las encadena. Para cambiar de implementación (otra base de datos, otra fuente)
solo hay que tocar este fichero. Los tests lo aprovechan sustituyendo estas
funciones con app.dependency_overrides.
"""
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
    # lru_cache hace que se cree una sola vez y se reutilice: es el "almacén" único
    # de la API. Sin la caché, cada petición cargaría el JSON de nuevo y perdería
    # los cambios hechos con POST/PUT/PATCH/DELETE.
    return RepositorioMuestrasMemoria.desde_json(RUTA_DATOS)


def get_fuente() -> FuenteMuestras:
    """Fuente externa de datos (UCI). No se cachea: no guarda estado."""
    return FuenteUCI(URL_FUENTE, TIMEOUT_FUENTE)


def get_servicio(repo: RepositorioMuestras = Depends(get_repositorio)) -> ServicioMuestras:
    return ServicioMuestras(repo)


def get_servicio_recarga(repo: RepositorioMuestras = Depends(get_repositorio),
                         fuente: FuenteMuestras = Depends(get_fuente)) -> ServicioRecarga:
    return ServicioRecarga(repo, fuente)
