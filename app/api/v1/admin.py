"""Rutas de administración (/v1/admin). Todas exigen API key."""
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.dependencies import get_servicio_recarga
from app.api.seguridad import verificar_api_key
from app.services.recarga import ServicioRecarga

# dependencies a nivel de router: la API key se exige en TODAS las rutas de este grupo.
router = APIRouter(prefix="/v1/admin", tags=["administración"],
                   dependencies=[Depends(verificar_api_key)])


class RecargaOut(BaseModel):
    """Respuesta de la recarga: cuántas muestras hay ahora cargadas."""
    muestras: int


@router.post("/recargar", response_model=RecargaOut,
             responses={401: {"description": "API key ausente o inválida"},
                        503: {"description": "La fuente de datos (UCI) no está disponible"}})
def recargar(servicio: ServicioRecarga = Depends(get_servicio_recarga)):
    """Vuelve a descargar el dataset de UCI y sustituye TODAS las muestras actuales
    (se pierden las altas y cambios hechos desde la API). Si UCI falla, responde 503
    y los datos actuales no se tocan."""
    return RecargaOut(muestras=servicio.recargar())
