"""Autenticación por API key para las operaciones de escritura."""
import secrets

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

from app import config

# Declara la cabecera X-API-Key. auto_error=False: si falta, no lanza el error por
# su cuenta (FastAPI devolvería 403) y lo gestiona verificar_api_key con un 401.
# Además hace que /docs muestre el botón "Authorize".
cabecera_api_key = APIKeyHeader(name="X-API-Key", auto_error=False)


def verificar_api_key(clave: str | None = Security(cabecera_api_key)) -> None:
    """Dependencia que se añade a las rutas protegidas. No devuelve nada: si la
    clave no es válida, corta la petición con una excepción HTTP."""
    # Se lee config.API_KEY en cada llamada (no se importa el valor) para que los
    # tests puedan cambiarla con monkeypatch.
    if config.API_KEY is None:
        # Fallo de configuración del servidor, no del cliente: por eso 500 y no 401.
        raise HTTPException(status_code=500, detail="El servidor no tiene configurada la API key")
    # compare_digest compara en tiempo constante: evita deducir la clave midiendo
    # cuánto tarda en rechazarla (ataque de temporización).
    if clave is None or not secrets.compare_digest(clave, config.API_KEY):
        raise HTTPException(status_code=401, detail="API key ausente o inválida")
