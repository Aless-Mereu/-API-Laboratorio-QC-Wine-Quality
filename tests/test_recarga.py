from app.api.dependencies import get_fuente
from tests.datos_prueba import FuenteCaida, muestra


def test_recargar_reemplaza_los_datos_con_los_de_la_fuente(client, auth):
    # la fuente falsa del conftest devuelve 2 muestras
    r = client.post("/v1/admin/recargar", headers=auth)
    assert r.status_code == 200
    assert r.json() == {"muestras": 2}
    assert client.get("/health").json()["muestras"] == 2
    assert client.get("/v1/muestras/3").status_code == 404


def test_recargar_reinicia_el_contador_de_ids(client, auth):
    client.post("/v1/admin/recargar", headers=auth)
    r = client.post("/v1/muestras", json=muestra(), headers=auth)
    assert r.json()["id"] == 3


def test_fuente_caida_da_503_con_retry_after(app, client, auth):
    app.dependency_overrides[get_fuente] = FuenteCaida
    r = client.post("/v1/admin/recargar", headers=auth)
    assert r.status_code == 503
    assert r.headers["Retry-After"] == "60"
    assert r.json() == {"detail": "La fuente de datos (UCI) no está disponible"}


def test_fuente_caida_no_modifica_los_datos(app, client, auth):
    client.delete("/v1/muestras/1", headers=auth)
    app.dependency_overrides[get_fuente] = FuenteCaida
    client.post("/v1/admin/recargar", headers=auth)
    assert client.get("/health").json()["muestras"] == 4
    assert client.get("/v1/muestras/1").status_code == 404
