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
    monkeypatch.setattr(config, "API_KEY", API_KEY_TEST)
    aplicacion = crear_app()
    aplicacion.dependency_overrides[get_repositorio] = lambda: repositorio
    aplicacion.dependency_overrides[get_fuente] = lambda: FuenteFalsa(DATOS_PRUEBA[:2])
    return aplicacion


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth() -> dict:
    return {"X-API-Key": API_KEY_TEST}
