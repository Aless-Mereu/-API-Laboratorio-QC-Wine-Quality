"""Contratos de datos (modelos Pydantic): qué entra y qué sale de la API.

Pydantic valida automáticamente; si algo no cumple, FastAPI responde 422.
"""
from enum import Enum

from pydantic import BaseModel, Field, model_validator


class TipoVino(str, Enum):
    """Valores permitidos para el tipo. Cualquier otro texto da 422."""
    tinto = "tinto"
    blanco = "blanco"


class Muestra(BaseModel):
    """Análisis fisicoquímico de una muestra, SIN id (es lo que envía el cliente).
    En Field: ge = mayor o igual, gt = mayor estricto, le = menor o igual.
    Los límites son físicos (un pH va de 0 a 14, una concentración no es negativa)."""
    tipo: TipoVino
    acidez_fija: float = Field(ge=0, description="g/L ácido tartárico")
    acidez_volatil: float = Field(ge=0, description="g/L ácido acético")
    acido_citrico: float = Field(ge=0, description="g/L")
    azucar_residual: float = Field(ge=0, description="g/L")
    cloruros: float = Field(ge=0, description="g/L cloruro sódico")
    so2_libre: float = Field(ge=0, description="mg/L")
    so2_total: float = Field(ge=0, description="mg/L")
    densidad: float = Field(gt=0, description="g/cm³")  # gt: una densidad de 0 no existe
    ph: float = Field(ge=0, le=14)
    sulfatos: float = Field(ge=0, description="g/L sulfato potásico")
    alcohol: float = Field(ge=0, le=100, description="% vol")
    calidad: int = Field(ge=0, le=10, description="nota sensorial 0-10")

    @model_validator(mode="after")
    def so2_coherente(self):
        """Regla entre campos: el SO₂ libre es una parte del total, nunca puede superarlo.
        mode="after": se ejecuta cuando ya se validó cada campo por separado."""
        if self.so2_libre > self.so2_total:
            raise ValueError("so2_libre no puede superar a so2_total")
        return self


class MuestraParcial(BaseModel):
    """Cuerpo del PATCH: los mismos campos y límites que Muestra, pero todos opcionales.
    Se distingue "no enviado" de "enviado" con model_dump(exclude_unset=True).
    No lleva la regla del SO₂: se comprueba sobre la muestra ya combinada
    (ver ServicioMuestras.actualizar), porque aquí solo viene una parte de los datos."""
    tipo: TipoVino | None = None
    acidez_fija: float | None = Field(default=None, ge=0)
    acidez_volatil: float | None = Field(default=None, ge=0)
    acido_citrico: float | None = Field(default=None, ge=0)
    azucar_residual: float | None = Field(default=None, ge=0)
    cloruros: float | None = Field(default=None, ge=0)
    so2_libre: float | None = Field(default=None, ge=0)
    so2_total: float | None = Field(default=None, ge=0)
    densidad: float | None = Field(default=None, gt=0)
    ph: float | None = Field(default=None, ge=0, le=14)
    sulfatos: float | None = Field(default=None, ge=0)
    alcohol: float | None = Field(default=None, ge=0, le=100)
    calidad: int | None = Field(default=None, ge=0, le=10)


class MuestraOut(Muestra):
    """Muestra tal y como la devuelve la API: los campos de Muestra más el id asignado."""
    id: int


class ListaMuestrasOut(BaseModel):
    """Página de resultados del listado."""
    total: int            # muestras que cumplen los filtros (sin contar la paginación)
    limite: int           # tamaño de página pedido
    desplazamiento: int   # cuántas muestras se saltaron (offset)
    resultados: list[MuestraOut]


class FiltrosMuestras(BaseModel):
    """Filtros opcionales del listado (parámetros de la URL). Los rangos _min/_max
    son inclusivos; los filtros activos se combinan con Y lógico."""
    tipo: TipoVino | None = None
    calidad_min: int | None = Field(default=None, ge=0, le=10)
    calidad_max: int | None = Field(default=None, ge=0, le=10)
    ph_min: float | None = Field(default=None, ge=0, le=14)
    ph_max: float | None = Field(default=None, ge=0, le=14)
    alcohol_min: float | None = Field(default=None, ge=0, le=100)
    alcohol_max: float | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def rangos_coherentes(self):
        """Rechaza (422) un rango imposible, como calidad_min=9 con calidad_max=3."""
        for campo in ("calidad", "ph", "alcohol"):
            # getattr lee calidad_min/calidad_max, ph_min/ph_max... según la vuelta.
            minimo = getattr(self, f"{campo}_min")
            maximo = getattr(self, f"{campo}_max")
            if minimo is not None and maximo is not None and minimo > maximo:
                raise ValueError(f"{campo}_min no puede ser mayor que {campo}_max")
        return self
