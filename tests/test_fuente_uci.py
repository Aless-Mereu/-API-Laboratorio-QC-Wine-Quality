"""Tests de FuenteUCI sin internet: se sustituye requests.get por una respuesta falsa
y se comprueba que cada tipo de fallo termina en FuenteNoDisponible (y se registra en el log)."""
import logging

import pytest
import requests

from app.exceptions import FuenteNoDisponible
from app.fuentes import uci
from app.fuentes.uci import FuenteUCI
from app.schemas.muestra import TipoVino

# Cabecera original del CSV de UCI (en inglés, entre comillas, separada por ";").
CABECERA = ('"fixed acidity";"volatile acidity";"citric acid";"residual sugar";"chlorides";'
            '"free sulfur dioxide";"total sulfur dioxide";"density";"pH";"sulphates";"alcohol";"quality"')
# CSV mínimo válido: la cabecera y una sola fila de datos.
CSV_VALIDO = CABECERA + "\n7.4;0.7;0;1.9;0.076;11;34;0.9978;3.51;0.56;9.4;5\n"


class RespuestaFalsa:
    """Imita lo mínimo de requests.Response que usa FuenteUCI: .text y raise_for_status()."""

    def __init__(self, texto: str, estado: int = 200):
        self.text = texto
        self.status_code = estado

    def raise_for_status(self):
        # Igual que requests: los códigos 4xx/5xx lanzan HTTPError.
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Error")


@pytest.fixture
def fuente() -> FuenteUCI:
    # La URL no se llega a usar (requests.get está simulado); solo necesita el "{}".
    return FuenteUCI("https://ejemplo.test/{}.csv", timeout=1)


def simular_get(monkeypatch, respuesta=None, excepcion=None):
    """Sustituye requests.get dentro del módulo uci: devuelve `respuesta`, o lanza `excepcion`."""
    def get_falso(url, timeout):
        if excepcion:
            raise excepcion
        return respuesta
    monkeypatch.setattr(uci.requests, "get", get_falso)


def test_descarga_y_convierte_las_filas(fuente, monkeypatch):
    simular_get(monkeypatch, RespuestaFalsa(CSV_VALIDO))
    muestras = fuente.descargar()
    # El mismo CSV se sirve para "red" y para "white", así que salen 2 muestras.
    assert len(muestras) == 2  # una fila del CSV de tintos y otra del de blancos
    assert [m.tipo for m in muestras] == [TipoVino.tinto, TipoVino.blanco]
    assert muestras[0].acidez_fija == 7.4  # columna "fixed acidity" traducida y convertida a float
    assert muestras[0].calidad == 5


def test_error_de_conexion_da_fuente_no_disponible_y_se_registra(fuente, monkeypatch, caplog):
    simular_get(monkeypatch, excepcion=requests.ConnectionError("sin red"))
    # caplog captura los logs del test; así se comprueba que el error queda registrado.
    with caplog.at_level(logging.ERROR, logger="app.fuentes.uci"):
        with pytest.raises(FuenteNoDisponible):
            fuente.descargar()
    assert "Fuente UCI no disponible" in caplog.text
    assert "sin red" in caplog.text  # el log conserva la causa original


def test_timeout_da_fuente_no_disponible(fuente, monkeypatch):
    simular_get(monkeypatch, excepcion=requests.Timeout("tardó demasiado"))
    with pytest.raises(FuenteNoDisponible):
        fuente.descargar()


def test_respuesta_http_de_error_da_fuente_no_disponible(fuente, monkeypatch):
    simular_get(monkeypatch, RespuestaFalsa("Not Found", estado=404))
    with pytest.raises(FuenteNoDisponible):
        fuente.descargar()


def test_formato_inesperado_da_fuente_no_disponible_y_se_registra(fuente, monkeypatch, caplog):
    # UCI responde 200, pero con una página HTML en vez del CSV: faltan las columnas esperadas.
    simular_get(monkeypatch, RespuestaFalsa("<html>Mantenimiento</html>\n<p>vuelva luego</p>"))
    with caplog.at_level(logging.ERROR, logger="app.fuentes.uci"):
        with pytest.raises(FuenteNoDisponible):
            fuente.descargar()
    assert "Fuente UCI devolvió datos inesperados" in caplog.text


def test_valores_invalidos_en_la_fuente_dan_fuente_no_disponible(fuente, monkeypatch):
    # Misma fila que CSV_VALIDO pero con pH=15 (imposible): no pasa la validación de Muestra.
    simular_get(monkeypatch, RespuestaFalsa(CABECERA + "\n7.4;0.7;0;1.9;0.076;11;34;0.9978;15;0.56;9.4;5\n"))
    with pytest.raises(FuenteNoDisponible):
        fuente.descargar()
