"""Tests de las operaciones de solo lectura: /health, listado con filtros y paginación, y detalle.

Datos de partida (ver datos_prueba.py):
  id  tipo    calidad  ph   alcohol
  1   tinto   5        3.5  9.4
  2   tinto   8        3.2  12.5
  3   blanco  6        3.0  11.0
  4   blanco  8        3.3  13.0
  5   blanco  3        3.9  8.5
"""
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
    assert cuerpo["limite"] == 20          # valor por defecto de la paginación
    assert cuerpo["desplazamiento"] == 0
    assert [m["id"] for m in cuerpo["resultados"]] == [1, 2, 3, 4, 5]


# Cada fila: (parámetros de la URL, ids que deben salir). Los rangos son inclusivos.
@pytest.mark.parametrize("consulta, ids_esperados", [
    ("tipo=tinto", [1, 2]),
    ("tipo=blanco&calidad_min=6", [3, 4]),            # filtros combinados con Y lógico
    ("calidad_max=5", [1, 5]),
    ("ph_min=3.2&ph_max=3.5", [1, 2, 4]),             # 3.2 y 3.5 entran: los límites son inclusivos
    ("alcohol_min=12", [2, 4]),
    ("tipo=blanco&calidad_min=8&alcohol_max=12", []),  # ninguna cumple: lista vacía, no error
])
def test_filtros(client, consulta, ids_esperados):
    r = client.get(f"/v1/muestras?{consulta}")
    assert r.status_code == 200
    assert [m["id"] for m in r.json()["resultados"]] == ids_esperados
    # total cuenta las que cumplen el filtro, no todas las del almacén.
    assert r.json()["total"] == len(ids_esperados)


def test_paginacion(client):
    r = client.get("/v1/muestras?limite=2&desplazamiento=2")  # saltar 2, tomar 2
    cuerpo = r.json()
    assert cuerpo["total"] == 5  # el total es anterior a paginar
    assert [m["id"] for m in cuerpo["resultados"]] == [3, 4]


def test_paginacion_fuera_de_rango_devuelve_lista_vacia(client):
    # Pedir una página más allá del final no es un error: simplemente no hay resultados.
    r = client.get("/v1/muestras?desplazamiento=100")
    assert r.status_code == 200
    assert r.json()["resultados"] == []


@pytest.mark.parametrize("consulta", [
    "tipo=rosado",       # fuera del Enum
    "limite=0",          # mínimo 1
    "limite=101",        # máximo 100
    "desplazamiento=-1",  # no puede ser negativo
    "ph_min=15",         # fuera del rango físico del pH
    "calidad_min=11",    # la nota máxima es 10
])
def test_parametros_invalidos_dan_422(client, consulta):
    assert client.get(f"/v1/muestras?{consulta}").status_code == 422


@pytest.mark.parametrize("campo, minimo, maximo", [
    ("calidad", 8, 5), ("ph", 4, 3), ("alcohol", 13, 10),  # en los tres, mínimo > máximo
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
    # El id es un int en la ruta: "abc" lo rechaza FastAPI antes de llegar a nuestro código.
    assert client.get("/v1/muestras/abc").status_code == 422
