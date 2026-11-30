# API Laboratorio QC · Wine Quality — Documentación del desarrollo

Registro, hito a hito, de qué hace cada parte del proyecto y por qué está hecha así.
(El `README.md` explicará cómo ejecutarlo; este documento explica el código.)

**Dataset:** [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) — Cortez et al. (2009), UCI Machine Learning Repository, licencia CC BY 4.0.
6.497 muestras de vino verde portugués (1.599 tintos y 4.898 blancos) con 11 análisis fisicoquímicos de laboratorio y una nota de calidad sensorial (0–10).

**Enfoque:** la API se plantea como el registro de muestras de un laboratorio de control de calidad (como un LIMS): consultar análisis, registrar muestras nuevas, corregir resultados y dar de baja.

| Hito | Qué debe funcionar | Estado |
|---|---|---|
| 1 | Datos cargados + esqueleto FastAPI arrancando en local | ✅ |
| 2 | Endpoints `/v1/…` con filtro, paginación y 404 | ✅ |
| — | Reestructuración en capas (SOLID) | 🚧 en curso |
| 3 | CRUD (crear, PUT, PATCH, borrar) con validación | ⏳ |
| 4 | `/health` (+ despliegue opcional) | ✅ (adelantado en el hito 1) |
| Extra | API key, 503 + logging, test con pytest, Dockerfile | ⏳ |

---

## Arquitectura

### Estructura de carpetas

```
Proyecto final Apis/
├── app/                      # el paquete de la aplicación
│   ├── main.py               # crea la app y conecta las piezas
│   ├── config.py             # configuración (rutas, título, variables de entorno)
│   ├── exceptions.py         # errores de dominio (no saben nada de HTTP)
│   ├── schemas/
│   │   └── muestra.py        # contratos Pydantic: entrada, salida y filtros
│   ├── repositories/
│   │   ├── base.py           # interfaz abstracta: QUÉ operaciones de datos hay
│   │   └── memoria.py        # implementación: CÓMO (en memoria, desde JSON)
│   ├── services/
│   │   └── muestras.py       # lógica de negocio
│   └── api/
│       ├── dependencies.py   # inyección de dependencias (quién usa qué)
│       ├── health.py         # GET /health
│       └── v1/
│           └── muestras.py   # rutas /v1/muestras
├── scripts/
│   └── descargar_datos.py    # ETL: UCI → data/muestras.json
├── data/
│   └── muestras.json         # datos descargados
├── tests/                    # (extra) pytest
├── requirements.txt
└── DOCUMENTACION.md
```

### Las capas y cómo viaja una petición

```
Petición HTTP
   │
   ▼
api/v1/muestras.py   ── capa HTTP: lee parámetros, valida con schemas, devuelve JSON
   │  Depends(get_servicio)
   ▼
services/muestras.py ── capa de negocio: reglas («si no existe → error»), orquesta
   │  usa la interfaz RepositorioMuestras
   ▼
repositories/        ── capa de datos: guardar, buscar, filtrar
   │
   ▼
data/muestras.json
```

Cada capa solo conoce la de debajo, y solo a través de su interfaz. Las rutas nunca tocan los datos directamente, y el servicio no sabe si los datos están en un JSON, en SQLite o en PostgreSQL.

### Principios SOLID aplicados

| Principio | Dónde se ve |
|---|---|
| **S** — Responsabilidad única | Cada módulo tiene un solo motivo para cambiar: `schemas` cambia si cambia el contrato, `repositories` si cambia el almacenamiento, `services` si cambia una regla de negocio y `api` si cambia una ruta o un código HTTP. |
| **O** — Abierto/cerrado | Para guardar en una base de datos se **añade** `repositories/sqlite.py` que herede de `RepositorioMuestras`, sin **modificar** el servicio ni las rutas. Igual con los errores: cualquier nueva excepción que herede de `RecursoNoEncontrado` sale como 404 sin tocar `main.py`. |
| **L** — Sustitución de Liskov | Cualquier subclase de `RepositorioMuestras` (en memoria, SQLite, un *fake* para tests…) sirve al servicio sin que este note la diferencia: todas cumplen el mismo contrato de métodos y tipos. |
| **I** — Segregación de interfaces | La interfaz del repositorio solo declara lo que el servicio usa (`obtener`, `listar`, `contar`). Las operaciones de escritura se añadirán en el hito 3, cuando hagan falta, y no antes. |
| **D** — Inversión de dependencias | `ServicioMuestras` recibe el repositorio en su constructor y depende de la **abstracción** (`RepositorioMuestras`), no de la clase concreta. Quién crea qué se decide en un único sitio: `api/dependencies.py`. En los tests se podrá sustituir con `app.dependency_overrides`. |

### Qué hace cada módulo

- **`app/config.py`:**
  - Centraliza la configuración: la ruta del JSON, el título y la versión.
  - `RUTA_DATOS` se puede cambiar con una variable de entorno sin tocar código (útil en Render o en tests).
  - `RAIZ_PROYECTO` se calcula a partir del propio archivo, así que funciona se ejecute desde donde se ejecute.
- **`app/schemas/muestra.py`:**
  - Los contratos `TipoVino`, `Muestra`, `MuestraOut` y `ListaMuestrasOut` (explicados en los hitos 1 y 2).
  - `FiltrosMuestras` (nuevo):
    - Agrupa en un modelo los siete filtros que antes eran parámetros sueltos.
    - Su `@model_validator(mode="after")` sustituye a la antigua `comprobar_rango()`: tras validar cada campo por separado, comprueba que ningún `_min` supere a su `_max`.
    - Como es validación de Pydantic, el error sale en el formato estándar de 422 de FastAPI, igual que el resto.
- **`app/repositories/base.py`:**
  - Clase abstracta (`ABC`). Los métodos con `@abstractmethod` obligan a cualquier implementación a definirlos.
  - Si a una subclase le falta uno, Python no deja instanciarla.
- **`app/repositories/memoria.py`:**
  - Guarda las muestras en un `dict[int, MuestraOut]`: objetos Pydantic tipados en vez de diccionarios sueltos.
  - `desde_json()` es un constructor alternativo (`@classmethod`) que lee el fichero y valida cada fila.
  - `_cumple()` concentra en una sola expresión todas las condiciones de filtro; un filtro a `None` no restringe nada.
- **`app/exceptions.py`:**
  - Errores **de dominio**: `MuestraNoEncontrada` hereda de `RecursoNoEncontrado`.
  - El servicio lanza `MuestraNoEncontrada` sin saber que existe HTTP. Es `main.py` quien la traduce a un 404.
  - Así el servicio se podría reutilizar desde un script o una CLI.
- **`app/services/muestras.py`:**
  - `ServicioMuestras` aplica las reglas de negocio: si el repositorio devuelve `None`, lanza el error de dominio. También monta la respuesta paginada.
  - Ahora es fino, pero aquí irán las reglas del hito 3 (por ejemplo, que el SO₂ libre no supere al total) y las estadísticas.
- **`app/api/dependencies.py`:**
  - `get_repositorio()` crea el repositorio. Con `@lru_cache` se crea **una sola vez** y se reutiliza en todas las peticiones (si no, se releería el JSON en cada una).
  - `get_servicio()` recibe el repositorio por `Depends` y construye el servicio. FastAPI resuelve la cadena solo.
- **`app/api/v1/muestras.py`:**
  - `APIRouter(prefix="/v1/muestras", tags=["muestras"])` agrupa las rutas. El `prefix` evita repetir `/v1/muestras` en cada ruta y `tags` las agrupa en `/docs`.
  - `filtros: Annotated[FiltrosMuestras, Query()]` le indica a FastAPI que rellene el modelo con los parámetros de la URL. En `/docs` siguen apareciendo como siete campos sueltos.
  - Las funciones de ruta solo hacen tres cosas: recibir, delegar en el servicio y devolver.
  - `responses={404: ...}` documenta en `/docs` que esa ruta puede devolver 404.
- **`app/api/health.py`:** el `/health` en su propio router. Pregunta al servicio, no a los datos.
- **`app/main.py`:**
  - **Factoría `crear_app()`:** construye y configura la aplicación. En los tests se puede crear una app limpia.
  - **`lifespan`:** se ejecuta al arrancar. Llama a `get_repositorio()` para que los datos se carguen y validen en el arranque y no en la primera petición, de modo que si el JSON está mal, falla enseguida.
  - **`exception_handler(RecursoNoEncontrado)`:** el único sitio donde los errores de dominio se convierten en HTTP 404.
- **`scripts/descargar_datos.py`:**
  - El mismo ETL del hito 1. Ahora importa `RUTA_DATOS` de `app.config`, así que el script y la API leen y escriben el mismo fichero sin repetir la ruta.
  - Crea `data/` si no existe.
  - Se ejecuta como módulo (`python -m scripts.descargar_datos`) desde la raíz, para que `import app...` funcione.

---

## Hito 1 · Datos cargados + esqueleto FastAPI

> Tras la reestructuración, este código vive en `scripts/descargar_datos.py`, `app/schemas/muestra.py` y `app/repositories/memoria.py`.

### Obtener los datos (requisito 1)

- **Descarga:** descarga los dos CSV de UCI (`winequality-red.csv` y `winequality-white.csv`) con `requests`, con un `timeout` de 30 s y `raise_for_status()` para que un error HTTP no pase desapercibido.
- **Lectura:**
  - Los CSV de UCI usan `;` como separador, de ahí `delimiter=";"`.
  - No hace falta pandas: `csv.DictReader` convierte cada fila en un diccionario `{columna: valor}`.
- **Nombres de columna:** el diccionario `COLUMNAS` traduce los nombres originales (`"fixed acidity"`, con espacios y en inglés) a `snake_case` en español (`acidez_fija`). Así sirven como campos de Pydantic y como parámetros de URL.
- **Conversión de tipos:** el módulo `csv` devuelve todo como texto. Se pasa a `float`, salvo `calidad`, que es `int`.
- **Campo `tipo`:** se añade (`"tinto"` / `"blanco"`) para unir los dos ficheros en una sola tabla sin perder de dónde viene cada muestra.
- **Campo `id`:** se asigna *después* de unir ambos ficheros (1…6497), para que sea único en toda la colección.

### Contratos y carga

- **`TipoVino(str, Enum)`:**
  - Solo admite `"tinto"` o `"blanco"`. Cualquier otro valor da 422 automáticamente.
  - En `/docs` aparece como desplegable.
  - Hereda de `str` para que se serialice como texto en el JSON.
- **`Muestra` — contrato de entrada:**
  - Cada `Field` pone límites con sentido químico: concentraciones `ge=0`, `ph` entre 0 y 14, `densidad > 0`, `alcohol` entre 0 y 100 % vol y `calidad` entre 0 y 10.
  - Las `description` llevan las unidades y se muestran en `/docs`.
- **`MuestraOut(Muestra)` — contrato de salida:**
  - Hereda todos los campos y añade `id`.
  - El cliente nunca envía el `id`; lo asigna el servidor.
- **Carga validada:** cada fila del JSON pasa por `MuestraOut(**fila)`, de modo que los datos se validan con el mismo contrato que la API. Si el JSON trae algo corrupto, falla al arrancar.
- **Indexado por `id`:** las muestras se guardan en un diccionario por `id`. Buscar es directo y borrar no renumera las demás.
- **`GET /health`:**
  - Responde `{"status": "ok", "muestras": N}`. Es lo que vigilaría una plataforma como Render.
  - El contador permite comprobar que los datos se cargaron.

---

## Hito 2 · Listado con filtros, paginación y detalle con 404

> Tras la reestructuración: rutas en `app/api/v1/muestras.py`, filtros en `FiltrosMuestras`, filtrado en el repositorio y 404 vía `MuestraNoEncontrada`.

### Endpoints

| Método | Ruta | Qué hace | Respuestas |
|---|---|---|---|
| GET | `/v1/muestras` | Lista muestras con filtros y paginación | 200, 422 |
| GET | `/v1/muestras/{muestra_id}` | Detalle de una muestra | 200, 404, 422 |

### Qué hace

- **Prefijo `/v1/`:** versiona la API. Si algún día cambia el contrato, se publica `/v2/` sin romper a quien ya usa `/v1/`.
- **`ListaMuestrasOut` — `response_model` del listado:**
  - Devuelve `total` (cuántas muestras cumplen los filtros, *antes* de paginar), el `limite` y el `desplazamiento` aplicados, y los `resultados` de esa página.
  - Con `total` el cliente sabe cuántas páginas hay.
- **Filtros (todos opcionales, se combinan con Y lógico):**
  - `tipo`: `tinto` / `blanco`.
  - `calidad_min` / `calidad_max`: 0–10.
  - `ph_min` / `ph_max`: 0–14.
  - `alcohol_min` / `alcohol_max`: 0–100.
  - Llevan los mismos límites que el contrato `Muestra`, así que un `ph_min=20` da 422 antes de llegar a la lógica.
- **Rangos coherentes:** un `_min` mayor que su `_max` (por ejemplo, `ph_min=4&ph_max=3`) da 422. Pydantic valida cada parámetro por separado, así que esta comprobación cruzada se añade a mano (ahora con `@model_validator`).
- **Paginación:**
  - `limite` (por defecto 20, máximo 100) y `desplazamiento` (por defecto 0).
  - `limite` no es opcional: con 6.497 muestras, devolverlo todo serían más de 2 MB por petición.
  - El corte es `datos[desplazamiento : desplazamiento + limite]`. Si el desplazamiento se pasa del final, devuelve una lista vacía, no un error.
- **Detalle:** `muestra_id: int` hace que FastAPI devuelva 422 si llega texto (`/v1/muestras/abc`) y 404 si el número no existe.

### Pruebas realizadas (antes y después de reestructurar: mismos resultados)

| Petición | Resultado |
|---|---|
| `/v1/muestras` | 200 · total 6497 · devuelve 20 |
| `/v1/muestras?tipo=tinto&calidad_min=8` | 200 · total 18 |
| `/v1/muestras?tipo=blanco&ph_max=3&alcohol_min=12&limite=3&desplazamiento=3` | 200 · total 82 · devuelve 3 |
| `/v1/muestras?desplazamiento=6490` | 200 · devuelve las 7 últimas |
| `/v1/muestras/1` | 200 · primera muestra (tinto) |
| `/v1/muestras/99999` | 404 · `Muestra 99999 no encontrada` |
| `/v1/muestras/abc` | 422 · el id no es un entero |
| `/v1/muestras?tipo=rosado` | 422 · tipo debe ser `tinto` o `blanco` |
| `/v1/muestras?ph_min=4&ph_max=3` | 422 · `ph_min no puede ser mayor que ph_max` |
| `/v1/muestras?limite=500` | 422 · el límite máximo es 100 |
