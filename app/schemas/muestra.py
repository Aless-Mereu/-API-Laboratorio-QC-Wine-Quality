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
    
        
    @model_validator(mode="after")
    def so2_coherente(self):
        if self.so2_libre > self.so2_total:
            raise ValueError("so2_libre no puede superar a so2_total")
        return self
    
class MuestraParcial(BaseModel):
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