class RecursoNoEncontrado(Exception):
    """Base de los errores 'no existe'; la capa HTTP la traduce a 404."""


class MuestraNoEncontrada(RecursoNoEncontrado):
    def __init__(self, muestra_id: int):
        super().__init__(f"Muestra {muestra_id} no encontrada")