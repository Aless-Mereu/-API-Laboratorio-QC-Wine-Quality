# main.py — API de muestras de un laboratorio de control de calidad (dataset Wine Quality)
# Arranque: uvicorn main:app --reload      Docs: http://127.0.0.1:8000/docs
import json
from enum import Enum
from pathlib import Path

from fastapi import FastAPI
from pydantic import BaseModel, Field

app = FastAPI(
    title="API Laboratorio QC · Wine Quality",
    version="0.1",
    description="Registro de análisis fisicoquímicos de muestras de vino (UCI Wine Quality, CC BY 4.0).",
)


# ---------- Contratos ----------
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


# ---------- Datos: se cargan y validan al arrancar ----------
_fichero = Path(__file__).with_name("muestras.json")
MUESTRAS: dict[int, dict] = {}
for fila in json.loads(_fichero.read_text(encoding="utf-8")):
    MUESTRAS[fila["id"]] = MuestraOut(**fila).model_dump(mode="json")


# ---------- Rutas ----------
@app.get("/health")
def health():
    return {"status": "ok", "muestras": len(MUESTRAS)}