import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import health
from app.api.dependencies import get_repositorio
from app.api.v1 import admin, muestras
from app.config import DESCRIPCION_API, TITULO_API, VERSION_API
from app.exceptions import DatosInvalidos, FuenteNoDisponible, RecursoNoEncontrado

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_repositorio()  # carga y valida los datos al arrancar, no en la primera petición
    yield


def crear_app() -> FastAPI:
    app = FastAPI(title=TITULO_API, version=VERSION_API,
                  description=DESCRIPCION_API, lifespan=lifespan)

    app.include_router(health.router)
    app.include_router(muestras.router)
    app.include_router(admin.router)

    @app.exception_handler(RecursoNoEncontrado)
    async def no_encontrado(request: Request, exc: RecursoNoEncontrado):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(DatosInvalidos)
    async def datos_invalidos(request: Request, exc: DatosInvalidos):
        errores = [{**e, "loc": ["body", *e["loc"]]} for e in exc.errores]
        return JSONResponse(status_code=422, content={"detail": errores})

    @app.exception_handler(FuenteNoDisponible)
    async def fuente_no_disponible(request: Request, exc: FuenteNoDisponible):
        return JSONResponse(status_code=503, content={"detail": str(exc)},
                            headers={"Retry-After": "60"})

    return app


app = crear_app()
