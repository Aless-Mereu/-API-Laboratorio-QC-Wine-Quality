"""Datos y dobles de prueba (fakes) compartidos por los tests."""
from app.exceptions import FuenteNoDisponible
from app.fuentes.base import FuenteMuestras
from app.schemas.muestra import Muestra

# Clave que usa la aplicación durante los tests (se inyecta en conftest.py).
API_KEY_TEST = "clave-de-test"

# Muestra que cumple todas las reglas de validación: punto de partida de los tests.
MUESTRA_VALIDA = {
    "tipo": "tinto", "acidez_fija": 7.4, "acidez_volatil": 0.7, "acido_citrico": 0.0,
    "azucar_residual": 1.9, "cloruros": 0.076, "so2_libre": 11.0, "so2_total": 34.0,
    "densidad": 0.9978, "ph": 3.51, "sulfatos": 0.56, "alcohol": 9.4, "calidad": 5,
}


def muestra(**cambios) -> dict:
    """Copia de MUESTRA_VALIDA cambiando solo los campos indicados.
    Ejemplo: muestra(ph=15) da una muestra inválida solo por el pH."""
    return MUESTRA_VALIDA | cambios


# 5 muestras con valores elegidos para que cada filtro tenga un resultado conocido
DATOS_PRUEBA = [
    muestra(tipo="tinto", calidad=5, ph=3.5, alcohol=9.4),    # id 1
    muestra(tipo="tinto", calidad=8, ph=3.2, alcohol=12.5),   # id 2
    muestra(tipo="blanco", calidad=6, ph=3.0, alcohol=11.0),  # id 3
    muestra(tipo="blanco", calidad=8, ph=3.3, alcohol=13.0),  # id 4
    muestra(tipo="blanco", calidad=3, ph=3.9, alcohol=8.5),   # id 5
]


class FuenteFalsa(FuenteMuestras):
    """Fuente que devuelve las muestras que se le pasan, sin tocar internet."""

    def __init__(self, muestras: list[dict]):
        self._muestras = muestras

    def descargar(self) -> list[Muestra]:
        return [Muestra(**m) for m in self._muestras]


class FuenteCaida(FuenteMuestras):
    """Simula que UCI no responde: sirve para probar el 503."""

    def descargar(self) -> list[Muestra]:
        raise FuenteNoDisponible("La fuente de datos (UCI) no está disponible")
