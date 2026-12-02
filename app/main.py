"""Punto de entrada de la API: crea la aplicación FastAPI y registra rutas y manejadores de errores.

Arranque en local:  python -m uvicorn app.main:app --reload
"""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import health
from app.api.dependencies import get_repositorio
from app.api.v1 import admin, muestras
from app.config import DESCRIPCION_API, TITULO_API, VERSION_API
from app.exceptions import DatosInvalidos, FuenteNoDisponible, RecursoNoEncontrado

# Formato de todos los logs de la aplicación (incluidos los de la fuente caída).
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Código que se ejecuta una vez al arrancar (antes del yield) y al apagar (después)."""
    get_repositorio()  # carga y valida los datos al arrancar, no en la primera petición
    yield


def crear_app() -> FastAPI:
    """Construye la aplicación. Es una función (y no solo una variable global) para que
    los tests puedan crear una instancia nueva y aislada cada vez."""
    app = FastAPI(title=TITULO_API, version=VERSION_API,
                  description=DESCRIPCION_API, lifespan=lifespan)

    app.include_router(health.router)
    app.include_router(muestras.router)
    app.include_router(admin.router)

    # Traducción excepción de dominio -> respuesta HTTP.
    @app.exception_handler(RecursoNoEncontrado)
    async def no_encontrado(request: Request, exc: RecursoNoEncontrado):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(DatosInvalidos)
    async def datos_invalidos(request: Request, exc: DatosInvalidos):
        # Se antepone "body" a la ubicación del error para que tenga el mismo formato
        # que los 422 que genera FastAPI al validar el cuerpo de la petición.
        errores = [{**e, "loc": ["body", *e["loc"]]} for e in exc.errores]
        return JSONResponse(status_code=422, content={"detail": errores})

    @app.exception_handler(FuenteNoDisponible)
    async def fuente_no_disponible(request: Request, exc: FuenteNoDisponible):
        # Retry-After indica al cliente que puede reintentar pasados 60 segundos.
        return JSONResponse(status_code=503, content={"detail": str(exc)},
                            headers={"Retry-After": "60"})

    return app


# Instancia que usa uvicorn ("app.main:app").
app = crear_app()
