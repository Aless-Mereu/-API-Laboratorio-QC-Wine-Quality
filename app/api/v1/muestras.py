from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_servicio
from app.api.seguridad import verificar_api_key
from app.schemas.muestra import FiltrosMuestras, ListaMuestrasOut, Muestra, MuestraOut, MuestraParcial
from app.services.muestras import ServicioMuestras

router = APIRouter(prefix="/v1/muestras", tags=["muestras"])
NO_ENCONTRADA = {404: {"description": "Muestra no encontrada"}}
SIN_PERMISO = {401: {"description": "API key ausente o inválida"}}
PROTEGIDA = [Depends(verificar_api_key)]


@router.get("", response_model=ListaMuestrasOut)
def listar(
    filtros: Annotated[FiltrosMuestras, Query()],
    limite: int = Query(default=20, ge=1, le=100),
    desplazamiento: int = Query(default=0, ge=0),
    servicio: ServicioMuestras = Depends(get_servicio),
):
    return servicio.listar(filtros, limite, desplazamiento)


@router.get("/{muestra_id}", response_model=MuestraOut,
            responses=NO_ENCONTRADA)
def detalle(muestra_id: int, servicio: ServicioMuestras = Depends(get_servicio)):
    return servicio.obtener(muestra_id)

@router.post("", response_model=MuestraOut, status_code=201,
             dependencies=PROTEGIDA, responses=SIN_PERMISO)
def crear(muestra: Muestra, servicio: ServicioMuestras = Depends(get_servicio)):
    return servicio.crear(muestra)


@router.put("/{muestra_id}", response_model=MuestraOut,
            dependencies=PROTEGIDA, responses=NO_ENCONTRADA | SIN_PERMISO)
def reemplazar(muestra_id: int, muestra: Muestra,
               servicio: ServicioMuestras = Depends(get_servicio)):
    return servicio.reemplazar(muestra_id, muestra)


@router.patch("/{muestra_id}", response_model=MuestraOut,
              dependencies=PROTEGIDA, responses=NO_ENCONTRADA | SIN_PERMISO)
def actualizar(muestra_id: int, cambios: MuestraParcial,
               servicio: ServicioMuestras = Depends(get_servicio)):
    return servicio.actualizar(muestra_id, cambios)


@router.delete("/{muestra_id}", status_code=204,
               dependencies=PROTEGIDA, responses=NO_ENCONTRADA | SIN_PERMISO)
def borrar(muestra_id: int, servicio: ServicioMuestras = Depends(get_servicio)):
    servicio.borrar(muestra_id)