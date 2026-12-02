import pytest

from app import config
from tests.datos_prueba import muestra

ESCRITURAS = [
    ("post", "/v1/muestras", muestra()),
    ("put", "/v1/muestras/1", muestra()),
    ("patch", "/v1/muestras/1", {"calidad": 9}),
    ("delete", "/v1/muestras/1", None),
    ("post", "/v1/admin/recargar", None),
]


# ---------- Seguridad ----------
@pytest.mark.parametrize("metodo, url, cuerpo", ESCRITURAS)
def test_escritura_sin_api_key_da_401(client, metodo, url, cuerpo):
    r = client.request(metodo, url, json=cuerpo)
    assert r.status_code == 401
    assert r.json() == {"detail": "API key ausente o inválida"}


@pytest.mark.parametrize("metodo, url, cuerpo", ESCRITURAS)
def test_escritura_con_api_key_incorrecta_da_401(client, metodo, url, cuerpo):
    r = client.request(metodo, url, json=cuerpo, headers={"X-API-Key": "incorrecta"})
    assert r.status_code == 401


def test_servidor_sin_api_key_configurada_da_500(client, auth, monkeypatch):
    monkeypatch.setattr(config, "API_KEY", None)
    r = client.post("/v1/muestras", json=muestra(), headers=auth)
    assert r.status_code == 500


def test_lectura_no_requiere_api_key(client):
    assert client.get("/v1/muestras").status_code == 200


# ---------- POST ----------
def test_crear_muestra(client, auth):
    r = client.post("/v1/muestras", json=muestra(calidad=7), headers=auth)
    assert r.status_code == 201
    assert r.json()["id"] == 6
    assert r.json()["calidad"] == 7
    assert client.get("/v1/muestras/6").status_code == 200
    assert client.get("/health").json()["muestras"] == 6


@pytest.mark.parametrize("cambios", [
    {"ph": 15},
    {"ph": -1},
    {"calidad": 11},
    {"acidez_fija": -0.1},
    {"densidad": 0},
    {"tipo": "rosado"},
])
def test_crear_con_valores_fuera_de_rango_da_422(client, auth, cambios):
    r = client.post("/v1/muestras", json=muestra(**cambios), headers=auth)
    assert r.status_code == 422


def test_crear_sin_un_campo_obligatorio_da_422(client, auth):
    incompleta = {k: v for k, v in muestra().items() if k != "ph"}
    r = client.post("/v1/muestras", json=incompleta, headers=auth)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "ph"]


def test_crear_con_so2_libre_mayor_que_total_da_422(client, auth):
    r = client.post("/v1/muestras", json=muestra(so2_libre=50, so2_total=34), headers=auth)
    assert r.status_code == 422
    assert "so2_libre no puede superar a so2_total" in r.json()["detail"][0]["msg"]


# ---------- PUT ----------
def test_reemplazar_muestra(client, auth):
    r = client.put("/v1/muestras/1", json=muestra(tipo="blanco", calidad=9), headers=auth)
    assert r.status_code == 200
    assert r.json() == {"id": 1, **muestra(tipo="blanco", calidad=9)}


def test_reemplazar_con_cuerpo_incompleto_da_422(client, auth):
    assert client.put("/v1/muestras/1", json={"calidad": 3}, headers=auth).status_code == 422


def test_reemplazar_inexistente_da_404(client, auth):
    assert client.put("/v1/muestras/999", json=muestra(), headers=auth).status_code == 404


# ---------- PATCH ----------
def test_actualizar_solo_cambia_los_campos_enviados(client, auth):
    antes = client.get("/v1/muestras/1").json()
    r = client.patch("/v1/muestras/1", json={"calidad": 9}, headers=auth)
    assert r.status_code == 200
    assert r.json() == antes | {"calidad": 9}


def test_actualizar_con_valor_fuera_de_rango_da_422(client, auth):
    assert client.patch("/v1/muestras/1", json={"ph": -1}, headers=auth).status_code == 422


def test_actualizar_valida_la_muestra_combinada(client, auth):
    # so2_libre=40 es válido por sí solo, pero supera al so2_total=34 que ya tenía la muestra
    r = client.patch("/v1/muestras/1", json={"so2_libre": 40}, headers=auth)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body"]
    assert client.get("/v1/muestras/1").json()["so2_libre"] == 11.0


def test_actualizar_con_null_da_422(client, auth):
    r = client.patch("/v1/muestras/1", json={"ph": None}, headers=auth)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "ph"]


def test_actualizar_inexistente_da_404(client, auth):
    assert client.patch("/v1/muestras/999", json={"calidad": 9}, headers=auth).status_code == 404


# ---------- DELETE ----------
def test_borrar_muestra(client, auth):
    r = client.delete("/v1/muestras/1", headers=auth)
    assert r.status_code == 204
    assert r.content == b""
    assert client.get("/v1/muestras/1").status_code == 404
    assert client.delete("/v1/muestras/1", headers=auth).status_code == 404


def test_los_ids_borrados_no_se_reutilizan(client, auth):
    client.delete("/v1/muestras/5", headers=auth)
    r = client.post("/v1/muestras", json=muestra(), headers=auth)
    assert r.json()["id"] == 6
