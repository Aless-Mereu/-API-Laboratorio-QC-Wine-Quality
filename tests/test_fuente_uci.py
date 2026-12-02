import logging

import pytest
import requests

from app.exceptions import FuenteNoDisponible
from app.fuentes import uci
from app.fuentes.uci import FuenteUCI
from app.schemas.muestra import TipoVino

CABECERA = ('"fixed acidity";"volatile acidity";"citric acid";"residual sugar";"chlorides";'
            '"free sulfur dioxide";"total sulfur dioxide";"density";"pH";"sulphates";"alcohol";"quality"')
CSV_VALIDO = CABECERA + "\n7.4;0.7;0;1.9;0.076;11;34;0.9978;3.51;0.56;9.4;5\n"


class RespuestaFalsa:
    def __init__(self, texto: str, estado: int = 200):
        self.text = texto
        self.status_code = estado

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} Error")


@pytest.fixture
def fuente() -> FuenteUCI:
    return FuenteUCI("https://ejemplo.test/{}.csv", timeout=1)


def simular_get(monkeypatch, respuesta=None, excepcion=None):
    def get_falso(url, timeout):
        if excepcion:
            raise excepcion
        return respuesta
    monkeypatch.setattr(uci.requests, "get", get_falso)


def test_descarga_y_convierte_las_filas(fuente, monkeypatch):
    simular_get(monkeypatch, RespuestaFalsa(CSV_VALIDO))
    muestras = fuente.descargar()
    assert len(muestras) == 2  # una fila del CSV de tintos y otra del de blancos
    assert [m.tipo for m in muestras] == [TipoVino.tinto, TipoVino.blanco]
    assert muestras[0].acidez_fija == 7.4
    assert muestras[0].calidad == 5


def test_error_de_conexion_da_fuente_no_disponible_y_se_registra(fuente, monkeypatch, caplog):
    simular_get(monkeypatch, excepcion=requests.ConnectionError("sin red"))
    with caplog.at_level(logging.ERROR, logger="app.fuentes.uci"):
        with pytest.raises(FuenteNoDisponible):
            fuente.descargar()
    assert "Fuente UCI no disponible" in caplog.text
    assert "sin red" in caplog.text


def test_timeout_da_fuente_no_disponible(fuente, monkeypatch):
    simular_get(monkeypatch, excepcion=requests.Timeout("tardó demasiado"))
    with pytest.raises(FuenteNoDisponible):
        fuente.descargar()


def test_respuesta_http_de_error_da_fuente_no_disponible(fuente, monkeypatch):
    simular_get(monkeypatch, RespuestaFalsa("Not Found", estado=404))
    with pytest.raises(FuenteNoDisponible):
        fuente.descargar()


def test_formato_inesperado_da_fuente_no_disponible_y_se_registra(fuente, monkeypatch, caplog):
    simular_get(monkeypatch, RespuestaFalsa("<html>Mantenimiento</html>\n<p>vuelva luego</p>"))
    with caplog.at_level(logging.ERROR, logger="app.fuentes.uci"):
        with pytest.raises(FuenteNoDisponible):
            fuente.descargar()
    assert "Fuente UCI devolvió datos inesperados" in caplog.text


def test_valores_invalidos_en_la_fuente_dan_fuente_no_disponible(fuente, monkeypatch):
    simular_get(monkeypatch, RespuestaFalsa(CABECERA + "\n7.4;0.7;0;1.9;0.076;11;34;0.9978;15;0.56;9.4;5\n"))
    with pytest.raises(FuenteNoDisponible):
        fuente.descargar()
