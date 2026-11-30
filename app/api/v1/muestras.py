from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_servicio
from app.schemas.muestra import FiltrosMuestras, ListaMuestrasOut, MuestraOut
from app.services.muestras import ServicioMuestras

router = APIRouter(prefix="/v1/muestras", tags=["muestras"])


@router.get("", response_model=ListaMuestrasOut)
def listar(
    filtros: Annotated[FiltrosMuestras, Query()],
    limite: int = Query(default=20, ge=1, le=100),
    desplazamiento: int = Query(default=0, ge=0),
    servicio: ServicioMuestras = Depends(get_servicio),
):
    return servicio.listar(filtros, limite, desplazamiento)


@router.get("/{muestra_id}", response_model=MuestraOut,
            responses={404: {"description": "Muestra no encontrada"}})
def detalle(muestra_id: int, servicio: ServicioMuestras = Depends(get_servicio)):
    return servicio.obtener(muestra_id)