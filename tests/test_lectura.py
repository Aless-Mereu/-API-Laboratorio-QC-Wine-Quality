import pytest


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "muestras": 5}


def test_listado_sin_filtros_devuelve_todo_paginado(client):
    r = client.get("/v1/muestras")
    assert r.status_code == 200
    cuerpo = r.json()
    assert cuerpo["total"] == 5
    assert cuerpo["limite"] == 20
    assert cuerpo["desplazamiento"] == 0
    assert [m["id"] for m in cuerpo["resultados"]] == [1, 2, 3, 4, 5]


@pytest.mark.parametrize("consulta, ids_esperados", [
    ("tipo=tinto", [1, 2]),
    ("tipo=blanco&calidad_min=6", [3, 4]),
    ("calidad_max=5", [1, 5]),
    ("ph_min=3.2&ph_max=3.5", [1, 2, 4]),
    ("alcohol_min=12", [2, 4]),
    ("tipo=blanco&calidad_min=8&alcohol_max=12", []),
])
def test_filtros(client, consulta, ids_esperados):
    r = client.get(f"/v1/muestras?{consulta}")
    assert r.status_code == 200
    assert [m["id"] for m in r.json()["resultados"]] == ids_esperados
    assert r.json()["total"] == len(ids_esperados)


def test_paginacion(client):
    r = client.get("/v1/muestras?limite=2&desplazamiento=2")
    cuerpo = r.json()
    assert cuerpo["total"] == 5
    assert [m["id"] for m in cuerpo["resultados"]] == [3, 4]


def test_paginacion_fuera_de_rango_devuelve_lista_vacia(client):
    r = client.get("/v1/muestras?desplazamiento=100")
    assert r.status_code == 200
    assert r.json()["resultados"] == []


@pytest.mark.parametrize("consulta", [
    "tipo=rosado",
    "limite=0",
    "limite=101",
    "desplazamiento=-1",
    "ph_min=15",
    "calidad_min=11",
])
def test_parametros_invalidos_dan_422(client, consulta):
    assert client.get(f"/v1/muestras?{consulta}").status_code == 422


@pytest.mark.parametrize("campo, minimo, maximo", [
    ("calidad", 8, 5), ("ph", 4, 3), ("alcohol", 13, 10),
])
def test_rango_minimo_mayor_que_maximo_da_422(client, campo, minimo, maximo):
    r = client.get(f"/v1/muestras?{campo}_min={minimo}&{campo}_max={maximo}")
    assert r.status_code == 422
    assert f"{campo}_min no puede ser mayor que {campo}_max" in r.json()["detail"][0]["msg"]


def test_detalle(client):
    r = client.get("/v1/muestras/2")
    assert r.status_code == 200
    assert r.json()["id"] == 2
    assert r.json()["calidad"] == 8


def test_detalle_inexistente_da_404(client):
    r = client.get("/v1/muestras/999")
    assert r.status_code == 404
    assert r.json() == {"detail": "Muestra 999 no encontrada"}


def test_detalle_con_id_no_numerico_da_422(client):
    assert client.get("/v1/muestras/abc").status_code == 422
