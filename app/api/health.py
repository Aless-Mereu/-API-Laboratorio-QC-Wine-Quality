from fastapi import APIRouter, Depends

from app.api.dependencies import get_servicio
from app.services.muestras import ServicioMuestras

router = APIRouter(tags=["salud"])


@router.get("/health")
def health(servicio: ServicioMuestras = Depends(get_servicio)):
    return {"status": "ok", "muestras": servicio.contar()}