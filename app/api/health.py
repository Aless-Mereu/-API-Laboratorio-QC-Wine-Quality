"""Endpoint de salud, pensado para monitorización (Docker HEALTHCHECK, balanceadores...)."""
from fastapi import APIRouter, Depends

from app.api.dependencies import get_servicio
from app.services.muestras import ServicioMuestras

router = APIRouter(tags=["salud"])


@router.get("/health")
def health(servicio: ServicioMuestras = Depends(get_servicio)):
    """Público (sin API key). Devuelve el nº de muestras cargadas, lo que además
    confirma que los datos se cargaron correctamente al arrancar."""
    return {"status": "ok", "muestras": servicio.contar()}
