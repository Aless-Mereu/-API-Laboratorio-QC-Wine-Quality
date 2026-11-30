# main.py — API de muestras de un laboratorio de control de calidad (dataset Wine Quality)
# Arranque: uvicorn main:app --reload      Docs: http://127.0.0.1:8000/docs
import json
from enum import Enum
from pathlib import Path
from fastapi import FastAPI, HTTPException, Query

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
    
    
class ListaMuestrasOut(BaseModel):
    total: int
    limite: int
    desplazamiento: int
    resultados: list[MuestraOut]


# ---------- Datos: se cargan y validan al arrancar ----------
_fichero = Path(__file__).with_name("muestras.json")
MUESTRAS: dict[int, dict] = {}
for fila in json.loads(_fichero.read_text(encoding="utf-8")):
    MUESTRAS[fila["id"]] = MuestraOut(**fila).model_dump(mode="json")


def buscar(muestra_id: int) -> dict:
    if muestra_id not in MUESTRAS:
        raise HTTPException(status_code=404, detail=f"Muestra {muestra_id} no encontrada")
    return MUESTRAS[muestra_id]


def comprobar_rango(nombre: str, minimo: float | None, maximo: float | None):
    if minimo is not None and maximo is not None and minimo > maximo:
        raise HTTPException(status_code=422, detail=f"{nombre}_min no puede ser mayor que {nombre}_max")
    
    
# ---------- Rutas ----------
@app.get("/health")
def health():
    return {"status": "ok", "muestras": len(MUESTRAS)}


@app.get("/v1/muestras", response_model=ListaMuestrasOut)
def listar(
    tipo: TipoVino | None = None,
    calidad_min: int | None = Query(default=None, ge=0, le=10),
    calidad_max: int | None = Query(default=None, ge=0, le=10),
    ph_min: float | None = Query(default=None, ge=0, le=14),
    ph_max: float | None = Query(default=None, ge=0, le=14),
    alcohol_min: float | None = Query(default=None, ge=0, le=100),
    alcohol_max: float | None = Query(default=None, ge=0, le=100),
    limite: int = Query(default=20, ge=1, le=100),
    desplazamiento: int = Query(default=0, ge=0),
):
    comprobar_rango("calidad", calidad_min, calidad_max)
    comprobar_rango("ph", ph_min, ph_max)
    comprobar_rango("alcohol", alcohol_min, alcohol_max)

    datos = list(MUESTRAS.values())
    if tipo is not None:
        datos = [m for m in datos if m["tipo"] == tipo.value]
    if calidad_min is not None:
        datos = [m for m in datos if m["calidad"] >= calidad_min]
    if calidad_max is not None:
        datos = [m for m in datos if m["calidad"] <= calidad_max]
    if ph_min is not None:
        datos = [m for m in datos if m["ph"] >= ph_min]
    if ph_max is not None:
        datos = [m for m in datos if m["ph"] <= ph_max]
    if alcohol_min is not None:
        datos = [m for m in datos if m["alcohol"] >= alcohol_min]
    if alcohol_max is not None:
        datos = [m for m in datos if m["alcohol"] <= alcohol_max]

    return {
        "total": len(datos),
        "limite": limite,
        "desplazamiento": desplazamiento,
        "resultados": datos[desplazamiento:desplazamiento + limite],
    }


@app.get("/v1/muestras/{muestra_id}", response_model=MuestraOut)
def detalle(muestra_id: int):
    return buscar(muestra_id)