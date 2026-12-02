class RecursoNoEncontrado(Exception):
    """Base de los errores 'no existe'; la capa HTTP la traduce a 404."""


class MuestraNoEncontrada(RecursoNoEncontrado):
    def __init__(self, muestra_id: int):
        super().__init__(f"Muestra {muestra_id} no encontrada")
       
        
class DatosInvalidos(Exception):
    """Los datos no cumplen el contrato; la capa HTTP la traduce a 422."""

    def __init__(self, errores: list[dict]):
        super().__init__("Datos inválidos")
        self.errores = errores


class FuenteNoDisponible(Exception):
    """La fuente externa no responde o devuelve datos inesperados; la capa HTTP la traduce a 503."""