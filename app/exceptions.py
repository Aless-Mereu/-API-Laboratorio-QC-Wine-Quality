"""Excepciones de dominio.

Las capas internas (servicios, fuentes) no conocen HTTP: lanzan estas excepciones
y app/main.py las traduce al código de estado correspondiente (404, 422, 503).
"""


class RecursoNoEncontrado(Exception):
    """Base de los errores 'no existe'; la capa HTTP la traduce a 404."""


class MuestraNoEncontrada(RecursoNoEncontrado):
    """No existe ninguna muestra con ese id (por ejemplo, ya fue borrada)."""

    def __init__(self, muestra_id: int):
        super().__init__(f"Muestra {muestra_id} no encontrada")


class DatosInvalidos(Exception):
    """Los datos no cumplen el contrato; la capa HTTP la traduce a 422."""

    def __init__(self, errores: list[dict]):
        super().__init__("Datos inválidos")
        # Lista de errores en el mismo formato que usa Pydantic (loc, msg, type...).
        self.errores = errores


class FuenteNoDisponible(Exception):
    """La fuente externa no responde o devuelve datos inesperados; la capa HTTP la traduce a 503."""
