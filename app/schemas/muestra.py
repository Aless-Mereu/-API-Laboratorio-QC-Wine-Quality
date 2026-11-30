from enum import Enum

from pydantic import BaseModel, Field, model_validator


class TipoVino(str, Enum):
    tinto = "tinto"
    blanco = "blanco"


class Muestra(BaseModel):
    tipo: TipoVino
    acidez_fija: float = Field(ge=0, description="g/L ácido tartárico")
    acidez_volatil: float = Field(ge=0, description="g/L ácido acético")
    acido_citrico: float = Field(ge=0, description="g/L")
    azucar_residual: float = Field(ge=0, description="g/L")
    cloruros: float = Field(ge=0, description="g/L cloruro sódico")
    so2_libre: float = Field(ge=0, description="mg/L")
    so2_total: float = Field(ge=0, description="mg/L")
    densidad: float = Field(gt=0, description="g/cm³")
    ph: float = Field(ge=0, le=14)
    sulfatos: float = Field(ge=0, description="g/L sulfato potásico")
    alcohol: float = Field(ge=0, le=100, description="% vol")
    calidad: int = Field(ge=0, le=10, description="nota sensorial 0-10")


class MuestraOut(Muestra):
    id: int


class ListaMuestrasOut(BaseModel):
    total: int
    limite: int
    desplazamiento: int
    resultados: list[MuestraOut]


class FiltrosMuestras(BaseModel):
    tipo: TipoVino | None = None
    calidad_min: int | None = Field(default=None, ge=0, le=10)
    calidad_max: int | None = Field(default=None, ge=0, le=10)
    ph_min: float | None = Field(default=None, ge=0, le=14)
    ph_max: float | None = Field(default=None, ge=0, le=14)
    alcohol_min: float | None = Field(default=None, ge=0, le=100)
    alcohol_max: float | None = Field(default=None, ge=0, le=100)

    @model_validator(mode="after")
    def rangos_coherentes(self):
        for campo in ("calidad", "ph", "alcohol"):
            minimo = getattr(self, f"{campo}_min")
            maximo = getattr(self, f"{campo}_max")
            if minimo is not None and maximo is not None and minimo > maximo:
                raise ValueError(f"{campo}_min no puede ser mayor que {campo}_max")
        return self