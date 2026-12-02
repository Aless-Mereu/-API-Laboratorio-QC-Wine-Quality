# API Laboratorio QC · Wine Quality

API REST construida con **FastAPI** que expone el registro de muestras de un laboratorio de control de calidad: análisis fisicoquímicos de 6.497 vinos con su nota de calidad. Permite consultar con filtros y paginación, registrar muestras nuevas, corregir análisis y dar de baja, con validación de los datos según criterios químicos.

Proyecto final del módulo *APIs y Servicios de Datos* — Máster en Data Engineering, MLOps & Arquitectura Cloud (pontIA).

## Funcionalidades

- 🔎 **Consulta pública:** listado con filtros (tipo, calidad, pH, alcohol) y paginación, y detalle por id.
- ✍️ **CRUD completo:** alta (POST), sustitución (PUT), corrección parcial (PATCH) y baja (DELETE).
- 🧪 **Validación con criterio químico:** rangos físicos (pH entre 0 y 14, concentraciones ≥ 0…) y reglas entre campos (el SO₂ libre no puede superar al total).
- 🔒 **API key** en todas las operaciones de escritura.
- 🌐 **Sincronización con la fuente original (UCI)**, que responde **503** y lo registra en el log si la fuente no está disponible, sin perder los datos actuales.
- ❤️ **`/health`** para monitorización.
- 🏗️ **Arquitectura por capas** (rutas, servicios, repositorios y fuentes) con principios SOLID e inyección de dependencias.
- ✅ **63 tests** con pytest y TestClient: se ejecutan en menos de 1 segundo y sin conexión a internet.
- 🐳 **Imagen Docker** lista para producción: usuario sin privilegios, healthcheck y puerto configurable.

## Cumplimiento del enunciado

| Requisito | Dónde se cumple |
|---|---|
| Obtener datos de una fuente real | Dataset de UCI descargado por HTTP (`scripts/descargar_datos.py` y `app/fuentes/uci.py`) |
| API FastAPI con `/v1/` y `response_model` | Todas las rutas de datos bajo `/v1/` y con `response_model` (`app/api/v1/`) |
| Listado con filtro y paginación | `GET /v1/muestras` con 7 filtros, `limite` y `desplazamiento` |
| Detalle por id con 404 | `GET /v1/muestras/{id}` |
| Creación y actualización completa y parcial, eliminación | POST, PUT, PATCH y DELETE en `/v1/muestras` |
| Validación con Pydantic (422) | `app/schemas/muestra.py` |
| `/health` | `GET /health` |
| README con ejecución en local | Este documento |
| ⭐ Extra: API key | Cabecera `X-API-Key` en las escrituras (`app/api/seguridad.py`) |
| ⭐ Extra: caída de la fuente externa (503 + logging) | `POST /v1/admin/recargar` (`app/fuentes/uci.py` y `app/main.py`) |
| ⭐ Extra: test con pytest + TestClient | 63 tests en `tests/` |
| ⭐ Extra: Dockerfile propio | `Dockerfile` + `.dockerignore` |
| *Opcionales no incluidos* | Modelo `/predict` y despliegue en Render (opcionales según la actualización del 23/11/2026). El funcionamiento se acredita en local con capturas. |

La explicación detallada del código y de cada decisión de diseño está en **[DOCUMENTACION.md](DOCUMENTACION.md)**.

Las capturas que acreditan cada requisito están en [`docs/capturas/`](docs/capturas/). El índice de qué captura corresponde a cada requisito está en la [checklist de **DEMO.md**](DEMO.md#checklist-de-requisitos), junto con el guion paso a paso para reproducirlas.

## Datos

**Wine Quality** — P. Cortez, A. Cerdeira, F. Almeida, T. Matos y J. Reis (2009), [UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/186/wine+quality). Licencia [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

- 6.497 muestras de vino verde portugués: 1.599 tintos y 4.898 blancos.
- 11 análisis de laboratorio por muestra: acidez fija y volátil, ácido cítrico, azúcar residual, cloruros, SO₂ libre y total, densidad, pH, sulfatos y alcohol.
- La nota de calidad sensorial va de 0 a 10.

Los datos se descargan directamente de UCI con `scripts/descargar_datos.py`. El resultado ya está incluido en `data/muestras.json`, así que no hace falta descargarlo para ejecutar la API.

## Requisitos

- Python 3.10 o superior (probado con 3.12), **o bien** Docker (ver [Ejecutar con Docker](#ejecutar-con-docker)).
- FastAPI **0.164 o superior**. Con FastAPI 0.115 el filtrado del listado no funciona.

## Ejecutar en local

Todos los comandos se ejecutan desde la raíz del proyecto.

**1. Crear y activar un entorno virtual**

```powershell
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\activate
```

```bash
# Linux / macOS
python3 -m venv .venv
source .venv/bin/activate
```

**2. Instalar las dependencias**

```bash
pip install -r requirements.txt
```

**3. (Opcional) Volver a descargar los datos desde UCI**

```bash
python -m scripts.descargar_datos
```

Regenera `data/muestras.json`. Se ejecuta como módulo (`-m`) para que el script pueda importar la configuración de `app`.

**4. Definir la API key y arrancar la API**

Las operaciones de escritura exigen una API key, que se pasa como variable de entorno (nunca se escribe en el código):

```powershell
# Windows (PowerShell)
$env:API_KEY = "elige-una-clave-larga"
python -m uvicorn app.main:app --reload
```

```bash
# Linux / macOS
export API_KEY="elige-una-clave-larga"
python -m uvicorn app.main:app --reload
```

Sin `API_KEY`, la API arranca y las lecturas funcionan, pero las escrituras responden 500.

| Variable de entorno | Uso | Por defecto |
|---|---|---|
| `API_KEY` | Clave para las escrituras (cabecera `X-API-Key`) | — |
| `URL_FUENTE` | Plantilla de URL de los CSV de origen (`{}` → `red` / `white`) | UCI |
| `TIMEOUT_FUENTE` | Segundos máximos de espera a la fuente | 30 |
| `RUTA_DATOS` | Fichero JSON que se carga al arrancar | `data/muestras.json` |

**5. Probarla**

- Documentación interactiva (Swagger): http://127.0.0.1:8000/docs
- Documentación alternativa (ReDoc): http://127.0.0.1:8000/redoc
- Comprobación de estado: http://127.0.0.1:8000/health

## Ejecutar con Docker

Sin instalar Python, solo con [Docker](https://www.docker.com/):

```bash
docker build -t lab-qc-api .
docker run -d --name lab-qc -p 8000:8000 -e API_KEY=elige-una-clave-larga lab-qc-api
```

- La API queda en http://127.0.0.1:8000/docs.
- **Ver los logs:** `docker logs -f lab-qc`.
- **Ver el estado del healthcheck:** `docker ps` (columna `STATUS`, debe aparecer `healthy`).
- **Pararla:** `docker rm -f lab-qc`.

Las variables de entorno de la tabla anterior se pasan con `-e`. El contenedor respeta la variable `PORT`, como requieren Render o Railway.

## Tests

```bash
pip install -r requirements-dev.txt
python -m pytest
```

Ejecuta **63 tests** en menos de un segundo y **sin acceder a internet**: la fuente UCI se sustituye por fuentes falsas. Cubren:
- Lecturas: filtros, paginación, 404 y 422.
- Seguridad: 401 y 500.
- El CRUD completo, incluidas la regla del SO₂ y la validación del PATCH sobre la muestra combinada.
- La recarga y el 503, comprobando que los datos no se pierden.
- La fuente UCI: errores de red, timeout, HTML inesperado y el registro en el log.

```
tests\test_escritura.py ...............................     [ 49%]
tests\test_fuente_uci.py ......                             [ 58%]
tests\test_lectura.py ......................                [ 93%]
tests\test_recarga.py ....                                  [100%]
============================= 63 passed in 0.95s =============================
```

## Endpoints

| Método | Ruta | Descripción | API key | Respuestas |
|---|---|---|---|---|
| GET | `/health` | Estado del servicio y número de muestras cargadas | — | 200 |
| GET | `/v1/muestras` | Listado con filtros y paginación | — | 200, 422 |
| GET | `/v1/muestras/{id}` | Detalle de una muestra | — | 200, 404, 422 |
| POST | `/v1/muestras` | Registrar una muestra nueva | 🔒 | 201, 401, 422 |
| PUT | `/v1/muestras/{id}` | Sustituir una muestra completa | 🔒 | 200, 401, 404, 422 |
| PATCH | `/v1/muestras/{id}` | Corregir solo los campos enviados | 🔒 | 200, 401, 404, 422 |
| DELETE | `/v1/muestras/{id}` | Dar de baja una muestra | 🔒 | 204, 401, 404 |
| POST | `/v1/admin/recargar` | Volver a descargar los datos de UCI (descarta los cambios manuales) | 🔒 | 200, 401, 503 |

🔒 = requiere la cabecera `X-API-Key`. En `/docs`, pulsa **Authorize**, introduce la clave y Swagger la enviará en cada petición.

### Filtros y paginación del listado

Todos los parámetros son opcionales y se combinan entre sí.

| Parámetro | Tipo | Rango | Ejemplo |
|---|---|---|---|
| `tipo` | texto | `tinto` / `blanco` | `tipo=tinto` |
| `calidad_min`, `calidad_max` | entero | 0–10 | `calidad_min=7` |
| `ph_min`, `ph_max` | decimal | 0–14 | `ph_max=3.3` |
| `alcohol_min`, `alcohol_max` | decimal | 0–100 | `alcohol_min=12` |
| `limite` | entero | 1–100 (por defecto 20) | `limite=10` |
| `desplazamiento` | entero | ≥ 0 (por defecto 0) | `desplazamiento=20` |

La respuesta incluye `total` (las muestras que cumplen los filtros, antes de paginar), `limite`, `desplazamiento` y `resultados`.

### Ejemplos

Tintos con calidad 8 o superior:

```bash
curl "http://127.0.0.1:8000/v1/muestras?tipo=tinto&calidad_min=8"
```

Registrar una muestra:

```bash
curl -X POST "http://127.0.0.1:8000/v1/muestras" \
  -H "X-API-Key: elige-una-clave-larga" \
  -H "Content-Type: application/json" \
  -d '{"tipo": "tinto", "acidez_fija": 7.4, "acidez_volatil": 0.7, "acido_citrico": 0.0,
       "azucar_residual": 1.9, "cloruros": 0.076, "so2_libre": 11, "so2_total": 34,
       "densidad": 0.9978, "ph": 3.51, "sulfatos": 0.56, "alcohol": 9.4, "calidad": 5}'
```

Corregir solo la calidad de la muestra 1:

```bash
curl -X PATCH "http://127.0.0.1:8000/v1/muestras/1" \
  -H "X-API-Key: elige-una-clave-larga" \
  -H "Content-Type: application/json" \
  -d '{"calidad": 6}'
```

> En PowerShell, `curl` es un alias de `Invoke-WebRequest`. Usa `curl.exe` o, más cómodo, prueba desde `/docs`.

### Validación

Si los datos de entrada son incorrectos, la API responde **422** indicando qué campo falla y por qué:

- Concentraciones ≥ 0, `densidad` > 0, `ph` entre 0 y 14, `alcohol` entre 0 y 100 y `calidad` entre 0 y 10.
- `tipo` solo admite `tinto` o `blanco`.
- **Regla química:** `so2_libre` no puede superar a `so2_total`, porque el SO₂ libre es una fracción del total. En un PATCH se comprueba sobre la muestra combinada (lo que había más lo que llega).
- En los filtros, un `_min` no puede ser mayor que su `_max`.

### Caída de la fuente externa

`POST /v1/admin/recargar` descarga de nuevo los datos de UCI. Si UCI no responde, tarda más de `TIMEOUT_FUENTE` o devuelve algo inesperado:

- La API responde **503 Service Unavailable** con la cabecera `Retry-After: 60`.
- Registra en el log la URL y la causa (`ERROR app.fuentes.uci: Fuente UCI no disponible ...`).
- **Los datos que ya tenía no se modifican**, porque solo se reemplazan cuando la descarga ha terminado bien.

Para provocarlo en una demo, arranca la API apuntando a una URL que no existe:

```powershell
$env:URL_FUENTE = "https://archive.ics.uci.edu/no-existe/{}.csv"
python -m uvicorn app.main:app --reload
```

Ejemplo de 422 para la demo: un `POST` con `"ph": 15`.

## Guía de la demo (desde `/docs`)

Arranca con `$env:API_KEY = "demo-pontia"` y `python -m uvicorn app.main:app --reload`, y abre http://127.0.0.1:8000/docs.

> Para la versión completa con los nombres de las capturas (`01_health.png` … `11d_docker_whoami.png`), consulta **[DEMO.md](DEMO.md)**.

| # | Qué hacer | Resultado esperado |
|---|---|---|
| 1 | `GET /health` | 200 · `{"status": "ok", "muestras": 6497}` |
| 2 | `GET /v1/muestras` con `tipo=tinto` y `calidad_min=8` | 200 · `total: 18` |
| 3 | `GET /v1/muestras/99999` | 404 · `Muestra 99999 no encontrada` |
| 4 | `POST /v1/muestras` sin autorizarse | 401 · `API key ausente o inválida` |
| 5 | **Authorize** 🔒 con `demo-pontia` y repetir el POST con el ejemplo de arriba | 201 · muestra con `id` 6498 |
| 6 | Repetir el POST con `"ph": 15` | **422** · `ph` debe ser ≤ 14 |
| 7 | `PATCH /v1/muestras/6498` con `{"so2_libre": 40}` | 422 · `so2_libre no puede superar a so2_total` (el total es 34) |
| 8 | `DELETE /v1/muestras/6498` | 204 |
| 9 | `POST /v1/admin/recargar` | 200 · `{"muestras": 6497}` |
| 10 | Reiniciar con `$env:URL_FUENTE = "https://archive.ics.uci.edu/no-existe/{}.csv"` y repetir el paso 9 | **503** · `Retry-After: 60` y una línea `ERROR app.fuentes.uci` en la terminal |

## Estructura del proyecto

```
├── app/
│   ├── main.py              # crea la app, registra routers y manejadores de errores
│   ├── config.py            # configuración
│   ├── exceptions.py        # errores de dominio
│   ├── schemas/             # contratos Pydantic
│   ├── fuentes/             # fuente externa de datos (UCI)
│   ├── repositories/        # acceso a datos (interfaz + implementación en memoria)
│   ├── services/            # lógica de negocio (CRUD y recarga)
│   └── api/                 # rutas HTTP, seguridad e inyección de dependencias
├── tests/                   # 63 tests con pytest + TestClient
├── scripts/descargar_datos.py
├── data/muestras.json
├── Dockerfile
├── requirements.txt         # dependencias para ejecutar
└── requirements-dev.txt     # + pytest y httpx2 para los tests
```

Arquitectura por capas (rutas → servicio → repositorio) siguiendo los principios SOLID. El detalle de cada módulo y de las decisiones de diseño está en [DOCUMENTACION.md](DOCUMENTACION.md).

## Limitaciones

- Los datos viven **en memoria**: las altas, modificaciones y bajas se pierden al reiniciar el servidor, que vuelve a cargar `data/muestras.json`. Para persistirlos bastaría con añadir otro repositorio (por ejemplo, SQLite) sin modificar el servicio ni las rutas.
- `POST /v1/admin/recargar` restaura el estado original de la fuente: **descarta** los cambios manuales y renumera los ids del 1 al 6497.
- Hay una única API key compartida, sin usuarios ni roles. Es suficiente para proteger las escrituras de una API de demostración; en producción se usaría OAuth2/JWT.
