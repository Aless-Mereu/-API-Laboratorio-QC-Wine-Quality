"""Fixtures compartidas por todos los tests (pytest las inyecta por nombre de parámetro).

Ningún test usa los 6.497 datos reales ni internet: cada uno trabaja con 5 muestras
de prueba en memoria y una fuente externa falsa.
"""
import pytest
from fastapi.testclient import TestClient

from app import config
from app.api.dependencies import get_fuente, get_repositorio
from app.main import crear_app
from app.repositories.memoria import RepositorioMuestrasMemoria
from app.schemas.muestra import MuestraOut
from tests.datos_prueba import API_KEY_TEST, DATOS_PRUEBA, FuenteFalsa


@pytest.fixture
def repositorio() -> RepositorioMuestrasMemoria:
    """Repositorio nuevo en cada test: lo que un test cambia no afecta a los demás."""
    return RepositorioMuestrasMemoria(
        MuestraOut(id=i, **m) for i, m in enumerate(DATOS_PRUEBA, start=1)
    )


@pytest.fixture
def app(repositorio, monkeypatch):
    """Aplicación FastAPI aislada, con las dependencias reales sustituidas por las de prueba."""
    # monkeypatch deshace el cambio al terminar el test.
    monkeypatch.setattr(config, "API_KEY", API_KEY_TEST)
    aplicacion = crear_app()
    # dependency_overrides: donde la API pediría el repositorio/fuente reales,
    # recibe estos. El repositorio de prueba en vez del JSON de 6.497 muestras...
    aplicacion.dependency_overrides[get_repositorio] = lambda: repositorio
    # ...y una fuente falsa que devuelve 2 muestras en vez de descargar de UCI.
    aplicacion.dependency_overrides[get_fuente] = lambda: FuenteFalsa(DATOS_PRUEBA[:2])
    return aplicacion


@pytest.fixture
def client(app):
    """Cliente HTTP que llama a la aplicación en memoria (sin abrir ningún puerto).
    El `with` ejecuta el arranque y el apagado de la app (lifespan)."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth() -> dict:
    """Cabecera con la API key correcta, para pasar como headers=auth en las escrituras."""
    return {"X-API-Key": API_KEY_TEST}
