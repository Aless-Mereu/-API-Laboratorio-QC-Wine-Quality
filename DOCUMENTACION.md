# API Laboratorio QC · Wine Quality — Documentación del desarrollo

Registro, hito a hito, de qué hace cada parte del proyecto y por qué está hecha así.
(El `README.md` explicará cómo ejecutarlo; este documento explica el código.)

**Dataset:** [Wine Quality](https://archive.ics.uci.edu/dataset/186/wine+quality) — Cortez et al. (2009), UCI Machine Learning Repository, licencia CC BY 4.0.
6.497 muestras de vino verde portugués (1.599 tintos y 4.898 blancos) con 11 análisis fisicoquímicos de laboratorio y una nota de calidad sensorial (0–10).

**Enfoque:** la API se plantea como el registro de muestras de un laboratorio de control de calidad (como un LIMS): consultar análisis, registrar muestras nuevas, corregir resultados y dar de baja.

| Hito | Qué debe funcionar | Estado |
|---|---|---|
| 1 | Datos cargados + esqueleto FastAPI arrancando en local | ✅ |
| 2 | Endpoints `/v1/…` con filtro, paginación y 404 | 🚧 en curso |
| 3 | CRUD (crear, PUT, PATCH, borrar) con validación | ⏳ |
| 4 | `/health` (+ despliegue opcional) | ✅ (adelantado en el hito 1) |
| Extra | API key, 503 + logging, test con pytest, Dockerfile | ⏳ |

---

## Hito 1 · Datos cargados + esqueleto FastAPI

### `descargar_datos.py` — obtener los datos (requisito 1)

- **Descarga:** descarga los dos CSV de UCI (`winequality-red.csv` y `winequality-white.csv`) con `requests`, con un `timeout` de 30 s y `raise_for_status()` para que un error HTTP no pase desapercibido.
- **Lectura:**
  - Los CSV de UCI usan `;` como separador, de ahí `delimiter=";"`.
  - No hace falta pandas: `csv.DictReader` convierte cada fila en un diccionario `{columna: valor}`.
- **Nombres de columna:** el diccionario `COLUMNAS` traduce los nombres originales (`"fixed acidity"`, con espacios y en inglés) a `snake_case` en español (`acidez_fija`). Así sirven como campos de Pydantic y como parámetros de URL.
- **Conversión de tipos:** el módulo `csv` devuelve todo como texto. Se pasa a `float`, salvo `calidad`, que es `int`.
- **Campo `tipo`:** se añade (`"tinto"` / `"blanco"`) para unir los dos ficheros en una sola tabla sin perder de dónde viene cada muestra.
- **Campo `id`:** se asigna *después* de unir ambos ficheros (1…6497), para que sea único en toda la colección.
- **Salida:** guarda el resultado en `muestras.json`, junto al script (`Path(__file__).with_name(...)`), y deja un log de cuántas muestras descargó.

### `main.py` — esqueleto de la API

- **`app = FastAPI(...)`:** el `title`, la `version` y la `description` aparecen en la cabecera de `/docs`. La descripción incluye la atribución del dataset que exige la licencia.
- **`TipoVino(str, Enum)`:**
  - Solo admite `"tinto"` o `"blanco"`. Cualquier otro valor da 422 automáticamente.
  - En `/docs` aparece como desplegable.
  - Hereda de `str` para que se serialice como texto en el JSON.
- **`Muestra` — contrato de entrada:**
  - Cada `Field` pone límites con sentido químico: concentraciones `ge=0` (no hay concentraciones negativas), `ph` entre 0 y 14, `densidad > 0`, `alcohol` entre 0 y 100 % vol y `calidad` entre 0 y 10.
  - Las `description` llevan las unidades y se muestran en `/docs`.
- **`MuestraOut(Muestra)` — contrato de salida:**
  - Hereda todos los campos y añade `id`.
  - El cliente nunca envía el `id`; lo asigna el servidor (patrón del ejercicio 3).
- **Carga al arrancar:**
  - Cada fila de `muestras.json` pasa por `MuestraOut(**fila)`, de modo que los datos se validan con el mismo contrato que la API. Si el JSON trae algo corrupto, la API falla *al arrancar* y no a mitad de una petición.
  - `model_dump(mode="json")` devuelve un diccionario con el Enum ya convertido en texto (`"tinto"`).
- **`MUESTRAS: dict[int, dict]`:**
  - Es un diccionario indexado por `id`, no una lista.
  - Buscar por ID es directo (`MUESTRAS[id]`).
  - Borrar una muestra no renumera las demás: el `id` es estable.
- **`GET /health`:**
  - Responde `{"status": "ok", "muestras": N}`. Es lo que vigilaría una plataforma como Render.
  - El contador permite comprobar de un vistazo que los datos se cargaron.

---

## Hito 2 · Listado con filtros, paginación y detalle con 404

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
  - `tipo`: `tinto` / `blanco`. Usa el mismo Enum, así que un valor inventado da 422.
  - `calidad_min` / `calidad_max`: enteros 0–10.
  - `ph_min` / `ph_max`: 0–14.
  - `alcohol_min` / `alcohol_max`: 0–100.
  - Cada filtro tiene en `Query(...)` los mismos límites que el contrato `Muestra`, para que FastAPI rechace con 422 un `ph_min=20` antes de entrar en la función.
- **`comprobar_rango()`:**
  - Pydantic valida cada parámetro por separado, pero no puede saber que `ph_min=4&ph_max=3` no tiene sentido.
  - Esta función compara los dos extremos y devuelve 422 con un mensaje claro (`"ph_min no puede ser mayor que ph_max"`).
- **Paginación:**
  - `limite` (por defecto 20, máximo 100) y `desplazamiento` (por defecto 0).
  - A diferencia del ejercicio 3, `limite` *no* es opcional: con 6.497 muestras, devolverlo todo de golpe serían más de 2 MB por petición. El máximo de 100 protege al servidor.
  - El corte es `datos[desplazamiento : desplazamiento + limite]`. Si el desplazamiento se pasa del final, devuelve una lista vacía, no un error.
- **`buscar(muestra_id)`:**
  - Función común que devuelve la muestra o lanza `HTTPException(404)`.
  - La reutilizarán también PUT, PATCH y DELETE en el hito 3.
- **Detalle:** `muestra_id: int` en la ruta hace que FastAPI devuelva 422 si llega texto (`/v1/muestras/abc`) y 404 si el número no existe.

### Pruebas realizadas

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
