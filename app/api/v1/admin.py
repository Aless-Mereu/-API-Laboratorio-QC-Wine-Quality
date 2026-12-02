from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.api.dependencies import get_servicio_recarga
from app.api.seguridad import verificar_api_key
from app.services.recarga import ServicioRecarga

router = APIRouter(prefix="/v1/admin", tags=["administración"],
                   dependencies=[Depends(verificar_api_key)])


class RecargaOut(BaseModel):
    muestras: int


@router.post("/recargar", response_model=RecargaOut,
             responses={401: {"description": "API key ausente o inválida"},
                        503: {"description": "La fuente de datos (UCI) no está disponible"}})
def recargar(servicio: ServicioRecarga = Depends(get_servicio_recarga)):
    return RecargaOut(muestras=servicio.recargar())
