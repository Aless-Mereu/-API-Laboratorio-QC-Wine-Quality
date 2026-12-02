"""Tests de las operaciones que modifican datos: API key, POST, PUT, PATCH y DELETE.

Los datos de partida son las 5 muestras de datos_prueba.py (ids 1 a 5).
"""
import pytest

from app import config
from tests.datos_prueba import muestra

# Todas las rutas protegidas por API key, como (método, url, cuerpo).
# Se reutilizan en los tests parametrizados: cada fila genera un test distinto.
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
    # Fallo de configuración del servidor (no del cliente): por eso 500 y no 401.
    monkeypatch.setattr(config, "API_KEY", None)
    r = client.post("/v1/muestras", json=muestra(), headers=auth)
    assert r.status_code == 500


def test_lectura_no_requiere_api_key(client):
    assert client.get("/v1/muestras").status_code == 200


# ---------- POST ----------
def test_crear_muestra(client, auth):
    r = client.post("/v1/muestras", json=muestra(calidad=7), headers=auth)
    assert r.status_code == 201
    assert r.json()["id"] == 6  # había 5, la siguiente es la 6
    assert r.json()["calidad"] == 7
    # Comprueba que de verdad quedó guardada, no solo que la respuesta lo diga.
    assert client.get("/v1/muestras/6").status_code == 200
    assert client.get("/health").json()["muestras"] == 6


# Cada diccionario es un cambio que invalida la muestra por una regla distinta.
@pytest.mark.parametrize("cambios", [
    {"ph": 15},            # por encima del máximo
    {"ph": -1},            # por debajo del mínimo
    {"calidad": 11},       # la nota máxima es 10
    {"acidez_fija": -0.1},  # una concentración no puede ser negativa
    {"densidad": 0},       # la densidad debe ser estrictamente mayor que 0
    {"tipo": "rosado"},    # valor fuera del Enum (solo tinto/blanco)
])
def test_crear_con_valores_fuera_de_rango_da_422(client, auth, cambios):
    r = client.post("/v1/muestras", json=muestra(**cambios), headers=auth)
    assert r.status_code == 422


def test_crear_sin_un_campo_obligatorio_da_422(client, auth):
    incompleta = {k: v for k, v in muestra().items() if k != "ph"}  # muestra sin "ph"
    r = client.post("/v1/muestras", json=incompleta, headers=auth)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "ph"]  # el error señala el campo que falta


def test_crear_con_so2_libre_mayor_que_total_da_422(client, auth):
    r = client.post("/v1/muestras", json=muestra(so2_libre=50, so2_total=34), headers=auth)
    assert r.status_code == 422
    assert "so2_libre no puede superar a so2_total" in r.json()["detail"][0]["msg"]


# ---------- PUT ----------
def test_reemplazar_muestra(client, auth):
    r = client.put("/v1/muestras/1", json=muestra(tipo="blanco", calidad=9), headers=auth)
    assert r.status_code == 200
    # El id se conserva y el resto de campos son los nuevos.
    assert r.json() == {"id": 1, **muestra(tipo="blanco", calidad=9)}


def test_reemplazar_con_cuerpo_incompleto_da_422(client, auth):
    # PUT exige la muestra completa; para cambiar un solo campo está PATCH.
    assert client.put("/v1/muestras/1", json={"calidad": 3}, headers=auth).status_code == 422


def test_reemplazar_inexistente_da_404(client, auth):
    assert client.put("/v1/muestras/999", json=muestra(), headers=auth).status_code == 404


# ---------- PATCH ----------
def test_actualizar_solo_cambia_los_campos_enviados(client, auth):
    antes = client.get("/v1/muestras/1").json()
    r = client.patch("/v1/muestras/1", json={"calidad": 9}, headers=auth)
    assert r.status_code == 200
    # `antes | {...}` = la muestra anterior con solo la calidad cambiada.
    assert r.json() == antes | {"calidad": 9}


def test_actualizar_con_valor_fuera_de_rango_da_422(client, auth):
    assert client.patch("/v1/muestras/1", json={"ph": -1}, headers=auth).status_code == 422


def test_actualizar_valida_la_muestra_combinada(client, auth):
    # so2_libre=40 es válido por sí solo, pero supera al so2_total=34 que ya tenía la muestra
    r = client.patch("/v1/muestras/1", json={"so2_libre": 40}, headers=auth)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body"]  # error de la muestra entera, no de un campo
    # Al ser rechazado, la muestra no cambió.
    assert client.get("/v1/muestras/1").json()["so2_libre"] == 11.0


def test_actualizar_con_null_da_422(client, auth):
    # Enviar null explícito no equivale a "no enviar": ph no admite null.
    r = client.patch("/v1/muestras/1", json={"ph": None}, headers=auth)
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "ph"]


def test_actualizar_inexistente_da_404(client, auth):
    assert client.patch("/v1/muestras/999", json={"calidad": 9}, headers=auth).status_code == 404


# ---------- DELETE ----------
def test_borrar_muestra(client, auth):
    r = client.delete("/v1/muestras/1", headers=auth)
    assert r.status_code == 204
    assert r.content == b""  # 204 no lleva cuerpo
    assert client.get("/v1/muestras/1").status_code == 404
    # Borrar algo ya borrado también es 404.
    assert client.delete("/v1/muestras/1", headers=auth).status_code == 404


def test_los_ids_borrados_no_se_reutilizan(client, auth):
    client.delete("/v1/muestras/5", headers=auth)  # se borra la última (id 5)
    r = client.post("/v1/muestras", json=muestra(), headers=auth)
    assert r.json()["id"] == 6  # la nueva es la 6, no la 5 que quedó libre
