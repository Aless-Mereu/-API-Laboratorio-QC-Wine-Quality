import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from app import config

cabecera_api_key = APIKeyHeader(name="X-API-Key", auto_error=False)


def verificar_api_key(clave: str | None = Security(cabecera_api_key)) -> None:
    if config.API_KEY is None:
        raise HTTPException(status_code=500, detail="El servidor no tiene configurada la API key")
    if clave is None or not secrets.compare_digest(clave, config.API_KEY):
        raise HTTPException(status_code=401, detail="API key ausente o inválida")
