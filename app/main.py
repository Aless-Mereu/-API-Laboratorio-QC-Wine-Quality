from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api import health
from app.api.dependencies import get_repositorio
from app.api.v1 import muestras
from app.config import DESCRIPCION_API, TITULO_API, VERSION_API
from app.exceptions import RecursoNoEncontrado


@asynccontextmanager
async def lifespan(app: FastAPI):
    get_repositorio()  # carga y valida los datos al arrancar, no en la primera petición
    yield


def crear_app() -> FastAPI:
    app = FastAPI(title=TITULO_API, version=VERSION_API,
                  description=DESCRIPCION_API, lifespan=lifespan)

    app.include_router(health.router)
    app.include_router(muestras.router)

    @app.exception_handler(RecursoNoEncontrado)
    async def no_encontrado(request: Request, exc: RecursoNoEncontrado):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    return app


app = crear_app()