"""Rutas de /v1/muestras. Solo traducen HTTP <-> servicio; la lógica está en app/services."""
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import get_servicio
from app.api.seguridad import verificar_api_key
from app.schemas.muestra import FiltrosMuestras, ListaMuestrasOut, Muestra, MuestraOut, MuestraParcial
from app.services.muestras import ServicioMuestras

router = APIRouter(prefix="/v1/muestras", tags=["muestras"])

# Descripciones de respuestas de error que se añaden a la documentación de /docs
# (no cambian el comportamiento, solo lo documentan).
NO_ENCONTRADA = {404: {"description": "Muestra no encontrada"}}
SIN_PERMISO = {401: {"description": "API key ausente o inválida"}}
# Se pasa a "dependencies=" de las rutas que modifican datos: exige la API key.
PROTEGIDA = [Depends(verificar_api_key)]


@router.get("", response_model=ListaMuestrasOut)
def listar(
    # Annotated[..., Query()] hace que los campos del modelo FiltrosMuestras se lean
    # como parámetros de la URL (?tipo=...&calidad_min=...) en lugar de como cuerpo.
    filtros: Annotated[FiltrosMuestras, Query()],
    # Paginación. limite tiene tope en 100 para no devolver miles de filas de golpe.
    limite: int = Query(default=20, ge=1, le=100),
    desplazamiento: int = Query(default=0, ge=0),  # cuántas muestras se saltan (offset)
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
    """Alta de una muestra. El id lo asigna el servidor; el cliente no lo envía."""
    return servicio.crear(muestra)


@router.put("/{muestra_id}", response_model=MuestraOut,
            dependencies=PROTEGIDA, responses=NO_ENCONTRADA | SIN_PERMISO)
def reemplazar(muestra_id: int, muestra: Muestra,
               servicio: ServicioMuestras = Depends(get_servicio)):
    """Sustitución COMPLETA: exige todos los campos (si falta alguno, 422)."""
    return servicio.reemplazar(muestra_id, muestra)


@router.patch("/{muestra_id}", response_model=MuestraOut,
              dependencies=PROTEGIDA, responses=NO_ENCONTRADA | SIN_PERMISO)
def actualizar(muestra_id: int, cambios: MuestraParcial,
               servicio: ServicioMuestras = Depends(get_servicio)):
    """Corrección PARCIAL: solo se envían los campos a cambiar; el resto se conserva."""
    return servicio.actualizar(muestra_id, cambios)


@router.delete("/{muestra_id}", status_code=204,
               dependencies=PROTEGIDA, responses=NO_ENCONTRADA | SIN_PERMISO)
def borrar(muestra_id: int, servicio: ServicioMuestras = Depends(get_servicio)):
    """Baja de una muestra. Responde 204 sin cuerpo."""
    servicio.borrar(muestra_id)
