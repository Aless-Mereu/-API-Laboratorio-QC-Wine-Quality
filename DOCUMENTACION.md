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
| — | Reestructuración en capas (SOLID) | ✅ |
| 3 | CRUD (crear, PUT, PATCH, borrar) con validación | ✅ |
| 4 | `/health` (+ despliegue opcional) | ✅ (adelantado en el hito 1) |
| Extra | API key + caída de la fuente externa (503 + logging) | ✅ |
| Extra | Tests con pytest + TestClient (63 tests) | ✅ |
| Extra | Dockerfile | ✅ |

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
│   ├── fuentes/
│   │   ├── base.py           # interfaz: una fuente externa de muestras
│   │   └── uci.py            # implementación: descarga los CSV de UCI
│   ├── repositories/
│   │   ├── base.py           # interfaz abstracta: QUÉ operaciones de datos hay
│   │   └── memoria.py        # implementación: CÓMO (en memoria, desde JSON)
│   ├── services/
│   │   ├── muestras.py       # lógica de negocio del CRUD
│   │   └── recarga.py        # sincronización con la fuente externa
│   └── api/
│       ├── dependencies.py   # inyección de dependencias (quién usa qué)
│       ├── seguridad.py      # verificación de la API key
│       ├── health.py         # GET /health
│       └── v1/
│           ├── muestras.py   # rutas /v1/muestras
│           └── admin.py      # rutas /v1/admin (recarga)
├── scripts/
│   └── descargar_datos.py    # UCI → data/muestras.json (usa app/fuentes/uci.py)
├── data/
│   └── muestras.json         # datos descargados
├── tests/                    # pytest + TestClient
│   ├── conftest.py           # fixtures: app, cliente, repositorio y API key de prueba
│   ├── datos_prueba.py       # 5 muestras conocidas y fuentes falsas
│   ├── test_lectura.py       # /health, listado, filtros, paginación, detalle
│   ├── test_escritura.py     # seguridad, POST, PUT, PATCH, DELETE
│   ├── test_recarga.py       # /v1/admin/recargar y 503
│   └── test_fuente_uci.py    # FuenteUCI sin red (requests simulado)
├── Dockerfile                # imagen de producción
├── .dockerignore             # lo que NO entra en la imagen
├── pytest.ini                # configuración de pytest
├── requirements.txt          # dependencias de ejecución
├── requirements-dev.txt      # + dependencias de desarrollo (pytest, httpx2)
├── README.md                 # cómo ejecutarlo (para el profesor y visitantes)
└── DOCUMENTACION.md          # este documento: cómo y por qué está hecho
```

### Las capas y cómo viaja una petición

```
Petición HTTP
   │
   ▼
api/seguridad.py     ── solo en escrituras y /v1/admin: comprueba X-API-Key (401 / 500)
   │
   ▼
api/v1/*.py          ── capa HTTP: lee parámetros, valida con schemas, devuelve JSON
   │  Depends(get_servicio) / Depends(get_servicio_recarga)
   ▼
services/            ── capa de negocio: reglas («si no existe → error»), orquesta
   │  usa las interfaces RepositorioMuestras y FuenteMuestras
   ├──────────────────────────────┐
   ▼                              ▼
repositories/                  fuentes/
capa de datos:                 fuente externa:
guardar, buscar, filtrar       descargar de UCI por HTTP
   │                              │
   ▼                              ▼
data/muestras.json             archive.ics.uci.edu

Errores de dominio (exceptions.py) ──► main.py los traduce a HTTP:
   RecursoNoEncontrado → 404 · DatosInvalidos → 422 · FuenteNoDisponible → 503
```

Cada capa solo conoce la de debajo, y solo a través de su interfaz. Las rutas nunca tocan los datos directamente, el servicio no sabe si los datos están en un JSON o en una base de datos, y ni el servicio ni el repositorio saben que existe HTTP.

### Principios SOLID aplicados

| Principio | Dónde se ve |
|---|---|
| **S** — Responsabilidad única | Cada módulo tiene un solo motivo para cambiar: `schemas` cambia si cambia el contrato, `repositories` si cambia el almacenamiento, `fuentes` si cambia el origen externo, `services` si cambia una regla de negocio, `seguridad` si cambia la autenticación y `api` si cambia una ruta o un código HTTP. Hay dos servicios separados: `ServicioMuestras` (CRUD) y `ServicioRecarga` (sincronización). |
| **O** — Abierto/cerrado | Para guardar en una base de datos se **añade** `repositories/sqlite.py` que herede de `RepositorioMuestras`, sin **modificar** el servicio ni las rutas. Igual con las fuentes (otra clase que herede de `FuenteMuestras`) y con los errores: cualquier nueva excepción que herede de `RecursoNoEncontrado` sale como 404 sin tocar `main.py`. |
| **L** — Sustitución de Liskov | Cualquier subclase de `RepositorioMuestras` o de `FuenteMuestras` (real, en memoria, un *fake* para tests…) sirve al servicio sin que este note la diferencia: todas cumplen el mismo contrato de métodos y tipos. |
| **I** — Segregación de interfaces | La interfaz del repositorio solo declara lo que el servicio usa. Las operaciones de escritura (`crear`, `reemplazar`, `borrar`) se añadieron en el hito 3, cuando hicieron falta, y no antes. No hay un `actualizar_parcial` en el repositorio porque el servicio resuelve el PATCH con `obtener` + `reemplazar`. |
| **D** — Inversión de dependencias | Los servicios reciben sus dependencias en el constructor y dependen de las **abstracciones** (`RepositorioMuestras`, `FuenteMuestras`), no de las clases concretas. Quién crea qué se decide en un único sitio: `api/dependencies.py`. En los tests se sustituyen con `app.dependency_overrides` (por ejemplo, una fuente que siempre falla, para probar el 503 sin red). |

### Qué hace cada módulo

- **`app/config.py`:**
  - Centraliza la configuración: la ruta del JSON, el título, la versión, la API key y la fuente externa.
  - Todo lo que cambia entre entornos se lee de **variables de entorno** (`RUTA_DATOS`, `API_KEY`, `URL_FUENTE`, `TIMEOUT_FUENTE`), así que se puede ajustar sin tocar código (útil en Render, en Docker o en tests).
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
  - Métodos: `obtener`, `listar`, `contar` (hito 2), `crear`, `reemplazar`, `borrar` (hito 3) y `reemplazar_todas` (recarga).
- **`app/repositories/memoria.py`:**
  - Guarda las muestras en un `dict[int, MuestraOut]`: objetos Pydantic tipados en vez de diccionarios sueltos.
  - `desde_json()` es un constructor alternativo (`@classmethod`) que lee el fichero y valida cada fila.
  - `_cumple()` concentra en una sola expresión todas las condiciones de filtro; un filtro a `None` no restringe nada.
  - `_ids` es un contador (`itertools.count`) que asigna los ids nuevos sin reutilizar los borrados.
- **`app/exceptions.py`:** errores **de dominio**, que no saben nada de HTTP.
  - `RecursoNoEncontrado` y su subclase `MuestraNoEncontrada` se traducen a 404.
  - `DatosInvalidos` (un PATCH que deja la muestra incoherente) se traduce a 422.
  - `FuenteNoDisponible` (UCI caída o con formato inesperado) se traduce a 503.
  - Los servicios lanzan estos errores y es `main.py` quien los traduce a códigos HTTP. Así los servicios se podrían reutilizar desde un script o una CLI.
- **`app/fuentes/base.py` y `app/fuentes/uci.py`:**
  - La interfaz `FuenteMuestras` y su implementación `FuenteUCI`, que descarga y valida los CSV de UCI.
  - Detalle en la sección *Extra · API key y caída de la fuente externa*.
- **`app/services/muestras.py`:**
  - `ServicioMuestras` aplica las reglas de negocio del CRUD: si el repositorio devuelve `None`, lanza el error de dominio.
  - También monta la respuesta paginada y resuelve el PATCH (combinar y revalidar).
- **`app/services/recarga.py`:** `ServicioRecarga` sincroniza el repositorio con la fuente externa (descarga primero, reemplaza después).
- **`app/api/dependencies.py`:**
  - `get_repositorio()` crea el repositorio. Con `@lru_cache` se crea **una sola vez** y se reutiliza en todas las peticiones (si no, se releería el JSON en cada una).
  - `get_fuente()` crea la fuente UCI con la URL y el timeout de `config`.
  - `get_servicio()` y `get_servicio_recarga()` reciben sus dependencias por `Depends` y construyen los servicios. FastAPI resuelve la cadena solo.
- **`app/api/seguridad.py`:** la dependencia `verificar_api_key()`, que comprueba la cabecera `X-API-Key` con `secrets.compare_digest`.
- **`app/api/v1/muestras.py`:**
  - `APIRouter(prefix="/v1/muestras", tags=["muestras"])` agrupa las rutas. El `prefix` evita repetir `/v1/muestras` en cada ruta y `tags` las agrupa en `/docs`.
  - `filtros: Annotated[FiltrosMuestras, Query()]` le indica a FastAPI que rellene el modelo con los parámetros de la URL. En `/docs` siguen apareciendo como siete campos sueltos.
  - Las funciones de ruta solo hacen tres cosas: recibir, delegar en el servicio y devolver.
  - `responses=NO_ENCONTRADA | SIN_PERMISO` documenta en `/docs` los códigos de error posibles de cada ruta. El operador `|` une los dos diccionarios.
  - Las escrituras llevan `dependencies=PROTEGIDA`, que exige la API key.
- **`app/api/v1/admin.py`:** la ruta `POST /v1/admin/recargar`, protegida a nivel de router.
- **`app/api/health.py`:** el `/health` en su propio router. Pregunta al servicio, no a los datos.
- **`app/main.py`:**
  - **`logging.basicConfig(...)`:** formato y nivel del log de la aplicación.
  - **Factoría `crear_app()`:** construye y configura la aplicación. En los tests se puede crear una app limpia.
  - **`lifespan`:** se ejecuta al arrancar. Llama a `get_repositorio()` para que los datos se carguen y validen en el arranque y no en la primera petición, de modo que si el JSON está mal, falla enseguida.
  - **Tres `exception_handler`:** es el único sitio donde los errores de dominio se convierten en HTTP (404, 422 y 503).
- **`scripts/descargar_datos.py`:**
  - Descarga los datos y los guarda en `data/muestras.json`.
  - Reutiliza `FuenteUCI` de la aplicación, así que solo hay una implementación de la descarga.
  - Importa `RUTA_DATOS`, `URL_FUENTE` y `TIMEOUT_FUENTE` de `app.config`, de modo que el script y la API usan la misma configuración.
  - Crea `data/` si no existe.
  - Se ejecuta como módulo (`python -m scripts.descargar_datos`) desde la raíz, para que `import app...` funcione.

---

## Hito 1 · Datos cargados + esqueleto FastAPI

> Tras la reestructuración y los extras, este código vive en `app/fuentes/uci.py` (descarga, usada por el script y por la API), `app/schemas/muestra.py` y `app/repositories/memoria.py`.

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

> ⚠️ **Versión de FastAPI:** `Annotated[FiltrosMuestras, Query()]` (un modelo de query params mezclado con otros parámetros sueltos como `limite`) **falla en FastAPI 0.115.0**: devuelve `422 query.filtros Field required` en todas las peticiones del listado. Funciona en 0.164+. Por eso `requirements.txt` exige `fastapi>=0.164` y hay que arrancar siempre con el `.venv` del proyecto activado.

---

## Hito 3 · CRUD con validación

> Desde el extra de seguridad, todas las operaciones de este hito exigen la cabecera `X-API-Key` (sin ella: 401). Las pruebas de esta sección se hicieron antes de añadirla.

### Endpoints

| Método | Ruta | Cuerpo | Qué hace | Respuestas |
|---|---|---|---|---|
| POST | `/v1/muestras` | `Muestra` completa | Registra una muestra nueva | 201, 422 |
| PUT | `/v1/muestras/{id}` | `Muestra` completa | Sustituye la muestra entera | 200, 404, 422 |
| PATCH | `/v1/muestras/{id}` | `MuestraParcial` | Corrige solo los campos enviados | 200, 404, 422 |
| DELETE | `/v1/muestras/{id}` | — | Da de baja la muestra | 204, 404 |

### Qué hace

- **PUT vs PATCH:**
  - **PUT** *reemplaza*: exige la muestra completa, y si falta un campo da 422. Equivale a repetir el análisis entero.
  - **PATCH** *corrige*: solo cambia lo que llega en el JSON. Equivale a corregir un valor mal transcrito.
- **`MuestraParcial` (schemas):**
  - Los mismos campos que `Muestra`, todos opcionales (`| None = None`) y con los mismos límites.
  - `{"ph": -1}` da 422 aunque el resto no venga.
- **Regla de negocio `so2_coherente` (en `Muestra`):**
  - El SO₂ libre es una fracción del SO₂ total, así que nunca puede superarlo.
  - Es un `@model_validator` porque compara **dos** campos (un `Field` solo ve uno).
  - Se comprobó que las 6.497 muestras originales la cumplen.
  - Al estar en el contrato, la aplican automáticamente POST y PUT, y también la carga del JSON al arrancar.
- **Cómo funciona el PATCH (`ServicioMuestras.actualizar`):**
  1. `obtener()` la muestra actual (404 si no existe).
  2. Combinar: `actual.model_dump(exclude={"id"}) | cambios.model_dump(exclude_unset=True)`.
     - El operador `|` une dos diccionarios; si una clave está en ambos, gana el de la derecha, es decir, el cambio.
     - `exclude_unset=True` descarta los campos que el cliente **no envió**. Sin él, todos los `None` por defecto de `MuestraParcial` borrarían los valores existentes.
  3. **Revalidar** el resultado con `Muestra.model_validate()`. Por separado, `{"so2_libre": 40}` es válido (≥ 0), pero combinado con el `so2_total=34` que ya tenía la muestra rompe la regla. Solo se detecta validando la muestra **completa**.
  4. Si falla, el servicio convierte el `ValidationError` de Pydantic en `DatosInvalidos`, un error de dominio. `main.py` lo traduce a 422 con el mismo formato que FastAPI, añadiendo `"body"` al `loc`.
  5. Guardar con `reemplazar()`.
- **`ph: null` en un PATCH da 422:** enviar `null` explícitamente *sí* cuenta como «enviado» para `exclude_unset`, así que intenta poner `ph=None` y la revalidación lo rechaza. Un análisis no puede quedarse sin valor.
- **Ids nuevos (`itertools.count`):**
  - El repositorio arranca su contador en `max(id) + 1`.
  - Los ids **no se reutilizan**: si se borra la 6498, la siguiente muestra será la 6499. Un id reutilizado haría que un enlace o un registro antiguo apuntara a otra muestra.
- **`DELETE` → 204 No Content:** se borró y no hay nada que devolver. Borrar dos veces la misma muestra da 404 la segunda vez.
- **Repositorio:**
  - `crear` asigna el id.
  - `reemplazar` devuelve `None` si el id no existe.
  - `borrar` devuelve `True`/`False` (`dict.pop(id, None)`).
  - El repositorio nunca lanza errores de negocio: devuelve «no hay» y el **servicio** decide que eso es un `MuestraNoEncontrada`.
- **Persistencia:** los cambios viven en memoria y se pierden al reiniciar el servidor (se recarga `data/muestras.json`). Es el comportamiento esperado en este proyecto. Para persistir bastaría con añadir otro repositorio (SQLite, por ejemplo) sin tocar servicio ni rutas (principio O).

### Pruebas realizadas

| Petición | Resultado |
|---|---|
| POST muestra válida | 201 · se asigna id 6498 |
| POST con `ph: 15` | 422 · `ph` ≤ 14 |
| POST con `so2_libre: 50` (total 34) | 422 · `so2_libre no puede superar a so2_total` |
| POST sin el campo `ph` | 422 · `Field required` |
| POST con `tipo: "rosado"` | 422 · tinto o blanco |
| PUT completa | 200 · muestra sustituida |
| PUT solo con `{"calidad": 3}` | 422 · faltan los demás campos |
| PUT a id 99999 | 404 |
| PATCH `{"calidad": 9}` | 200 · solo cambia la calidad |
| PATCH `{"ph": -1}` | 422 · `ph` ≥ 0 |
| PATCH `{"so2_libre": 40}` (total 34) | 422 · regla de SO₂ (detectada al combinar) |
| PATCH `{"ph": null}` | 422 · el pH no puede quedar vacío |
| PATCH a id 99999 | 404 |
| DELETE | 204 · `/health` pasa de 6498 a 6497 muestras |
| DELETE otra vez / GET la borrada | 404 / 404 |
| POST tras borrar | 201 · nuevo id 6499 (el 6498 no se reutiliza) |
| Listado tras todo lo anterior | 200 · igual que en el hito 2 |

---

## Extra · API key y caída de la fuente externa (503 + logging)

Cubre dos de los «puntos extra» del enunciado:

- **API key en un endpoint:** aquí, en todas las escrituras y en la administración.
- **Manejo de caída de la fuente externa (503 + logging).**

Para que el segundo tenga sentido, la API tiene que depender en tiempo de ejecución de una fuente externa. Por eso se añadió `POST /v1/admin/recargar`, que vuelve a descargar los datos de UCI mientras la API está en marcha.

### Archivos creados y modificados

| Archivo | Cambio | Qué aporta |
|---|---|---|
| `app/config.py` | Modificado | Nuevas variables `API_KEY`, `URL_FUENTE` y `TIMEOUT_FUENTE`; versión 0.3 |
| `app/exceptions.py` | Modificado | Nuevo error de dominio `FuenteNoDisponible` |
| `app/fuentes/__init__.py` | **Nuevo** | Convierte `fuentes/` en paquete |
| `app/fuentes/base.py` | **Nuevo** | Interfaz `FuenteMuestras` |
| `app/fuentes/uci.py` | **Nuevo** | `FuenteUCI`: descarga, valida, registra en el log y traduce errores |
| `app/repositories/base.py` | Modificado | Método abstracto `reemplazar_todas()` |
| `app/repositories/memoria.py` | Modificado | Implementación de `reemplazar_todas()` |
| `app/services/recarga.py` | **Nuevo** | `ServicioRecarga` |
| `app/api/seguridad.py` | **Nuevo** | Dependencia `verificar_api_key()` |
| `app/api/dependencies.py` | Modificado | `get_fuente()` y `get_servicio_recarga()` |
| `app/api/v1/admin.py` | **Nuevo** | `POST /v1/admin/recargar` |
| `app/api/v1/muestras.py` | Modificado | POST, PUT, PATCH y DELETE protegidos con `PROTEGIDA` |
| `app/main.py` | Modificado | `logging.basicConfig`, router `admin` y handler del 503 |
| `scripts/descargar_datos.py` | Modificado | Reutiliza `FuenteUCI` en lugar de duplicar la descarga |

### Flujo de una recarga

```
POST /v1/admin/recargar  (cabecera X-API-Key)
  │
  ├─ verificar_api_key()   ── sin clave o clave mala → 401 · servidor sin API_KEY → 500
  │
  ├─ get_servicio_recarga() ── FastAPI construye ServicioRecarga(repositorio, FuenteUCI)
  │
  └─ ServicioRecarga.recargar()
       │
       ├─ FuenteUCI.descargar()            red.csv y white.csv desde UCI
       │    ├─ error de red / 4xx / 5xx ──► logger.error(...) ──► FuenteNoDisponible
       │    └─ CSV con formato inesperado ─► logger.error(...) ──► FuenteNoDisponible
       │                                                          │
       │                                    main.py ◄─────────────┘
       │                                    503 + Retry-After: 60
       │                                    (el repositorio NO se ha tocado)
       │
       └─ repositorio.reemplazar_todas(muestras)  ── solo si la descarga fue completa
            └─► 200 {"muestras": 6497}
```

### Endpoints afectados

| Método | Ruta | Requiere `X-API-Key` | Respuestas nuevas |
|---|---|---|---|
| GET | `/health`, `/v1/muestras`, `/v1/muestras/{id}` | No (lectura pública) | — |
| POST, PUT, PATCH, DELETE | `/v1/muestras…` | **Sí** | 401, 500 |
| POST | `/v1/admin/recargar` | **Sí** | 401, 500, **503** |

### Variables de entorno nuevas (`app/config.py`)

| Variable | Para qué | Por defecto |
|---|---|---|
| `API_KEY` | Clave que deben enviar las escrituras en la cabecera `X-API-Key` | *(ninguna: las escrituras dan 500)* |
| `URL_FUENTE` | Plantilla de URL de los CSV (`{}` → `red` / `white`) | URL de UCI |
| `TIMEOUT_FUENTE` | Segundos máximos de espera a la fuente | 30 |

La API key es un **secreto**: se inyecta como variable de entorno y nunca se escribe en el código ni en el repositorio. `URL_FUENTE` es **configuración**: permite apuntar a otra copia del dataset y, en la demo, provocar a propósito el 503.

### API key — `app/api/seguridad.py`

- **`APIKeyHeader(name="X-API-Key", auto_error=False)`:**
  - Declara que la clave viaja en una cabecera.
  - En `/docs` aparece el botón **Authorize** 🔒 para introducirla una vez y que Swagger la envíe en cada petición.
  - Con `auto_error=False`, si la cabecera falta FastAPI no responde por su cuenta, sino que pasa `None` a nuestra función. Así la respuesta es la misma (401 y el mismo mensaje) tanto si falta como si es incorrecta, y no damos pistas a un atacante.
- **`verificar_api_key()`:**
  - Si el servidor **no tiene** `API_KEY` configurada, responde 500: es un fallo de configuración del servidor, no del cliente. Además, las escrituras quedan cerradas por defecto: nunca se abren por olvidar la variable.
  - **`secrets.compare_digest()`** compara en tiempo constante. Un `==` normal se detiene en el primer carácter distinto, y midiendo cuánto tarda la respuesta se podría adivinar la clave carácter a carácter (*timing attack*).
  - Lee `config.API_KEY` en cada llamada (`from app import config`), no al importar. Así los tests pueden cambiarla.
- **Dónde se aplica:**
  - En `muestras.py`, la lista `PROTEGIDA = [Depends(verificar_api_key)]` se pasa como `dependencies=` solo a POST, PUT, PATCH y DELETE. Las lecturas siguen siendo públicas.
  - En `admin.py` se pone a nivel de **router**: protege todas las rutas de administración presentes y futuras.
  - Como la dependencia no devuelve nada que la ruta necesite, va en `dependencies=[...]` y no como parámetro de la función.

### Fuente externa — `app/fuentes/`

- **`FuenteMuestras` (`base.py`):** interfaz con un único método, `descargar() -> list[Muestra]`. Mismo patrón que el repositorio: el servicio depende de la abstracción (**D**), y los tests pueden inyectar una fuente falsa que falle a voluntad, sin red.
- **`FuenteUCI` (`uci.py`):**
  - Es la lógica que antes vivía en el script, movida a la aplicación.
  - Ahora la usan **tanto** `scripts/descargar_datos.py` **como** la API. Hay una sola implementación de la descarga y no dos copias que se desincronicen.
  - **Validación:** cada fila se convierte en `Muestra` con Pydantic, que pasa `"7.4"` (texto del CSV) a `float`. Además valida los datos de la fuente con las mismas reglas que la API, incluida la del SO₂.
  - **Errores traducidos a `FuenteNoDisponible`** (error de dominio):
    - `requests.RequestException`: timeout, DNS, conexión rechazada o un 4xx/5xx de UCI (por el `raise_for_status()`).
    - `KeyError`: el CSV no tiene las columnas esperadas, por ejemplo si UCI devuelve una página HTML.
    - `ValueError`: valores no numéricos o que no cumplen el contrato. El `ValidationError` de Pydantic hereda de `ValueError`.
  - **Logging:** `logger = logging.getLogger(__name__)` crea un logger con el nombre del módulo (`app.fuentes.uci`), y cada fallo se registra con `logger.error` indicando la URL y la causa. Así en el log se ve *qué* falló y *dónde*, aunque al cliente solo se le dé un mensaje genérico.

### Recarga — `app/services/recarga.py` y `app/api/v1/admin.py`

- **`ServicioRecarga`** es un servicio **separado** de `ServicioMuestras` (**S**): uno gestiona el CRUD y el otro la sincronización con la fuente. Cada uno recibe solo lo que necesita: `ServicioMuestras` no sabe que existe una fuente externa.
- **Orden seguro:**
  - Primero **descarga** todo y después **reemplaza**.
  - Si la fuente falla a mitad, la excepción salta antes de tocar el repositorio y los datos actuales quedan intactos. Lo comprueban las pruebas: tras el 503, `/health` sigue mostrando las mismas muestras.
- **`reemplazar_todas()` en el repositorio:**
  - Sustituye todo el contenido y renumera los ids del 1 al N, en el mismo orden que `data/muestras.json`, y reinicia el contador.
  - Recargar significa **volver al estado canónico de la fuente**: se descartan las altas, bajas y cambios manuales.
- **`POST /v1/admin/recargar`:**
  - Es POST y no GET porque **modifica** el estado del servidor.
  - Devuelve `{"muestras": N}`.
- **`get_fuente()` en `dependencies.py`:** no lleva `lru_cache` porque crear una `FuenteUCI` es barato (solo guarda la URL y el timeout). Los tests la sustituyen con `app.dependency_overrides[get_fuente]`.

### Manejo del 503 — `app/main.py`

- **Handler de `FuenteNoDisponible`:**
  - Responde **503 Service Unavailable**: el problema es temporal y ajeno al cliente, que puede reintentar.
  - Añade la cabecera estándar **`Retry-After: 60`**, que indica al cliente cuántos segundos esperar.
- **`logging.basicConfig(level=logging.INFO, ...)`:** configura el formato del log (hora, nivel, módulo y mensaje) para que los `logger.info/error` de la aplicación salgan por consola junto a los de uvicorn.

### Pruebas realizadas

| Petición | Resultado |
|---|---|
| GET listado sin clave | 200 · la lectura es pública |
| POST / PUT / PATCH / DELETE sin clave | 401 · `API key ausente o inválida` |
| POST con clave incorrecta | 401 · mismo mensaje |
| POST / DELETE con clave correcta | 201 / 204 |
| POST recargar sin clave | 401 |
| POST recargar con `URL_FUENTE` → 404 en UCI | **503** · `Retry-After: 60` · log `ERROR app.fuentes.uci: Fuente UCI no disponible (...): 404 Client Error` |
| POST recargar con host inexistente | **503** · log con `NameResolutionError` |
| `/health` tras los 503 | 200 · las muestras no han cambiado (la baja previa sigue aplicada) |
| POST recargar con UCI real | 200 · `{"muestras": 6497}` · la muestra borrada vuelve a existir |
| POST tras recargar | 201 · id 6498 (el contador se reinicia) |
| POST con el servidor sin `API_KEY` | 500 · `El servidor no tiene configurada la API key` |
| `/openapi.json` | esquema de seguridad `APIKeyHeader` → botón Authorize en `/docs` |
| `python -m scripts.descargar_datos` | 6497 muestras guardadas (ahora usa `FuenteUCI`) |

### Prueba en el entorno real del proyecto

Con el `.venv` del proyecto (Python 3.12 y FastAPI 0.165) se levantaron dos instancias con uvicorn:

- **Puerto 8011:** `API_KEY` definida y fuente UCI real.
- **Puerto 8012:** la misma `API_KEY`, pero `URL_FUENTE` apuntando a una ruta inexistente de UCI.

| Petición | Resultado |
|---|---|
| GET listado filtrado sin clave | 200 |
| POST sin clave / con clave mala | 401 / 401 |
| POST con clave buena | 201 |
| POST con clave buena y `ph: 15` | 422 (la validación sigue actuando tras la seguridad) |
| PATCH / DELETE con clave buena | 200 / 204 |
| Recargar desde UCI real | 200 · la muestra borrada vuelve a existir |
| Recargar en la instancia con la fuente rota | **503** · `Retry-After: 60` |
| `/health` en esa instancia tras el 503 | 200 · la API sigue en pie |

Log de uvicorn de la instancia con la fuente rota:

```
ERROR app.fuentes.uci: Fuente UCI no disponible (https://archive.ics.uci.edu/no-existe/red.csv):
      404 Client Error: Not Found for url: https://archive.ics.uci.edu/no-existe/red.csv
INFO:     127.0.0.1:63143 - "POST /v1/admin/recargar HTTP/1.1" 503 Service Unavailable
```

### Cómo probarlo desde `/docs`

1. Arranca con `$env:API_KEY = "tu-clave"` y abre http://127.0.0.1:8000/docs.
2. Prueba un POST sin autorizarte → **401**.
3. Pulsa **Authorize** 🔒, escribe la clave y confirma. Repite el POST → **201**.
4. Para ver el **503**, para el servidor y arráncalo con `$env:URL_FUENTE = "https://archive.ics.uci.edu/no-existe/{}.csv"`. Después ejecuta `POST /v1/admin/recargar` y mira la terminal: aparece la línea `ERROR app.fuentes.uci: ...`.
5. Para volver a la fuente real: `Remove-Item Env:URL_FUENTE` y reinicia el servidor.

---

## Extra · Tests con pytest + TestClient

### Cómo se ejecutan

```powershell
pip install -r requirements-dev.txt
python -m pytest
```

Resultado: **63 tests superados en menos de 1 segundo**, sin conexión a internet.

### Archivos creados

| Archivo | Qué contiene |
|---|---|
| `pytest.ini` | `testpaths = tests` (dónde buscar), `pythonpath = .` (para que `import app` funcione) y `-v` (salida detallada) |
| `requirements-dev.txt` | `-r requirements.txt` más `pytest` y `httpx2`. Separado de `requirements.txt` para que la imagen de producción no cargue herramientas de test |
| `tests/__init__.py` | Convierte `tests/` en paquete, para poder hacer `from tests.datos_prueba import ...` |
| `tests/datos_prueba.py` | Datos y dobles de prueba compartidos por todos los tests |
| `tests/conftest.py` | Fixtures de pytest: lo que cada test recibe ya preparado |
| `tests/test_*.py` | Los tests, agrupados por área |

**¿Por qué `httpx2`?** El `TestClient` de FastAPI está construido sobre el de Starlette, que en las versiones recientes usa la librería `httpx2` para simular las peticiones HTTP. Sin ella, `from fastapi.testclient import TestClient` falla con `RuntimeError: The starlette.testclient module requires the httpx2 package`.

### Las piezas clave

- **`TestClient`:**
  - Envía peticiones a la aplicación **sin levantar un servidor**: llama directamente a la app ASGI en memoria. Por eso los tests son tan rápidos.
  - Se usa dentro de `with TestClient(app) as c:` para que se ejecute el `lifespan` (arranque y parada), igual que en un servidor real.
- **Fixtures (`conftest.py`):** pytest las inyecta por nombre. Si un test declara `def test_x(client, auth)`, recibe un cliente y las cabeceras de autenticación ya preparadas. Es inyección de dependencias, igual que `Depends` en FastAPI.
  - **`repositorio`:** un `RepositorioMuestrasMemoria` **nuevo en cada test**, con 5 muestras conocidas. Lo que un test crea o borra no afecta a los demás: los tests son independientes y se pueden ejecutar en cualquier orden.
  - **`app`:**
    - Crea una aplicación **nueva** con la factoría `crear_app()`, que se escribió así precisamente para esto.
    - Sustituye dependencias con `app.dependency_overrides`: el repositorio del test en lugar del de 6.497 muestras, y una `FuenteFalsa` en lugar de `FuenteUCI`, de modo que ningún test descarga nada de internet.
    - Fija la API key con `monkeypatch.setattr(config, "API_KEY", ...)`. `monkeypatch` deshace el cambio al terminar el test. Funciona porque `seguridad.py` lee `config.API_KEY` en cada llamada, no al importar.
  - **`client`:** un `TestClient` sobre esa app.
  - **`auth`:** `{"X-API-Key": "clave-de-test"}`, para las escrituras.
- **Dobles de prueba (`datos_prueba.py`):**
  - `DATOS_PRUEBA`: 5 muestras con valores elegidos a mano, de forma que cada filtro tenga un resultado conocido (por ejemplo, `tipo=tinto` → ids 1 y 2).
  - `muestra(**cambios)`: devuelve una muestra válida con los cambios indicados. `muestra(ph=15)` es una muestra completa salvo el pH, así cada test deja claro qué está probando.
  - `FuenteFalsa` y `FuenteCaida` heredan de `FuenteMuestras`. La primera devuelve muestras fijas; la segunda siempre lanza `FuenteNoDisponible`. Es el principio **L** en acción: el servicio de recarga las usa sin notar que no son la fuente real.
- **`@pytest.mark.parametrize`:** ejecuta el mismo test con distintos datos. Por ejemplo, `test_escritura_sin_api_key_da_401` se ejecuta 5 veces (POST, PUT, PATCH, DELETE y recargar). Así 38 funciones de test dan 63 casos.

### Qué cubre cada archivo

**`test_lectura.py` (22 casos):**
- `/health` devuelve el número de muestras.
- Listado sin filtros: valores por defecto de `limite` y `desplazamiento`.
- 6 combinaciones de filtros con los ids esperados exactos, incluida una sin resultados.
- Paginación, y un desplazamiento fuera de rango que devuelve una lista vacía.
- 6 parámetros inválidos que dan 422 (`tipo=rosado`, `limite=0` y `limite=101`, `desplazamiento=-1`, `ph_min=15`, `calidad_min=11`).
- `_min > _max` en los tres rangos da 422, comprobando el mensaje.
- Detalle 200, 404 con su mensaje exacto, y 422 con un id no numérico.

**`test_escritura.py` (31 casos):**
- **Seguridad:**
  - Las 5 escrituras sin clave dan 401, y con clave incorrecta también.
  - Un servidor sin `API_KEY` responde 500.
  - Las lecturas no piden clave.
- **POST:**
  - Crea con id 6 y `/health` pasa a 6.
  - 6 valores fuera de rango dan 422.
  - Un campo obligatorio ausente da 422 con `loc = ["body", "ph"]`.
  - La regla del SO₂ da 422.
- **PUT:** reemplazo completo; un cuerpo incompleto da 422; un id inexistente da 404.
- **PATCH:**
  - Solo cambia lo enviado: se compara el antes y el después.
  - Un valor fuera de rango da 422.
  - **La validación de la muestra combinada** (`so2_libre=40` contra un total de 34) da 422 y **la muestra no se modifica**.
  - `null` da 422; un id inexistente da 404.
- **DELETE:** da 204 sin cuerpo, luego GET da 404 y borrar otra vez da 404. Además, **los ids borrados no se reutilizan**.

**`test_recarga.py` (4 casos):**
- La recarga reemplaza los datos por los de la fuente y reinicia el contador de ids.
- Con `FuenteCaida`: **503** con `Retry-After: 60` y el mensaje esperado.
- Con `FuenteCaida`: **los datos no cambian**. Una baja previa sigue aplicada y el contador no varía.

**`test_fuente_uci.py` (6 casos), pruebas unitarias de `FuenteUCI` sin red:**
- `monkeypatch.setattr(uci.requests, "get", get_falso)` sustituye `requests.get` dentro del módulo `uci` por una función que devuelve un `RespuestaFalsa` o lanza una excepción a voluntad.
- Un CSV válido se convierte en objetos `Muestra` con el tipo correcto y los números ya convertidos.
- Un `ConnectionError` da `FuenteNoDisponible`, y **queda en el log**. Se comprueba con la fixture `caplog` de pytest, que captura los mensajes de `logging`.
- Un `Timeout` o un HTTP 404 dan `FuenteNoDisponible`.
- Una página HTML en vez del CSV (`KeyError`) da `FuenteNoDisponible` y queda en el log.
- Un valor imposible en la fuente (pH = 15) da `FuenteNoDisponible`: los datos externos también se validan.

---

## Extra · Dockerfile

### Cómo se usa

```powershell
docker build -t lab-qc-api .
docker run -d --name lab-qc -p 8000:8000 -e API_KEY=una-clave-larga lab-qc-api
```

La API queda en http://127.0.0.1:8000/docs. Para pararla: `docker rm -f lab-qc`.

### El `Dockerfile`, línea a línea

| Instrucción | Por qué |
|---|---|
| `FROM python:3.12-slim` | Imagen oficial de Python, variante *slim*: Debian mínimo, sin compiladores ni documentación. La misma versión de Python con la que se desarrolló. La imagen final ocupa ~209 MB, frente a ~1 GB con la imagen completa |
| `ENV PYTHONDONTWRITEBYTECODE=1` | No genera archivos `.pyc` dentro del contenedor (no aportan nada en una imagen inmutable) |
| `ENV PYTHONUNBUFFERED=1` | Los `print` y los logs salen al momento por `docker logs`, sin quedarse en un búfer |
| `ENV PIP_NO_CACHE_DIR=1`, `PIP_DISABLE_PIP_VERSION_CHECK=1` | pip no guarda la caché de descargas (la imagen ocupa menos) ni comprueba si hay una versión nueva |
| `WORKDIR /srv` | Directorio de trabajo dentro del contenedor |
| `COPY requirements.txt .` + `RUN pip install ...` | **Primero las dependencias y después el código.** Docker cachea cada paso (*capa*): mientras `requirements.txt` no cambie, al reconstruir se reutiliza la capa con las librerías instaladas y solo se copia el código nuevo. El *rebuild* pasa de minutos a segundos |
| `COPY app`, `scripts`, `data` | Solo lo necesario para ejecutar. `data/muestras.json` va dentro, así que el contenedor arranca sin depender de UCI |
| `RUN useradd ... appuser` + `USER appuser` | El proceso **no se ejecuta como root**. Si alguien encontrara una vulnerabilidad en la API, tendría los permisos mínimos dentro del contenedor |
| `EXPOSE 8000` | Documenta el puerto en el que escucha (informativo; el que lo publica es `-p` en `docker run`) |
| `HEALTHCHECK` | Docker llama a `/health` cada 30 s. Si falla 3 veces seguidas, marca el contenedor como `unhealthy` (visible en `docker ps`). Usa `urllib` de la librería estándar porque la imagen *slim* no trae `curl` |
| `CMD ["sh", "-c", "uvicorn ... --port ${PORT:-8000}"]` | `--host 0.0.0.0` hace que uvicorn escuche desde fuera del contenedor (con `127.0.0.1` solo sería accesible desde dentro). `${PORT:-8000}` usa la variable `PORT` si existe y, si no, el 8000. Render y Railway asignan el puerto con `PORT`, así que la misma imagen sirve en local y en la nube. Hace falta `sh -c` para que se expanda la variable |

Sin `--reload`: en producción el código no cambia dentro del contenedor, y vigilar ficheros solo gastaría CPU.

### `.dockerignore`

- Excluye de la imagen: `.venv/`, `__pycache__/`, `tests/`, `.git/`, los `.md`, `requirements-dev.txt`, `pytest.ini` y `.env`.
- **Imagen más pequeña y build más rápido:** el `.venv` local pesa cientos de MB y además es de Windows, inservible en Linux.
- **Más segura:** nunca se cuela un `.env` con secretos.
- **Mejor caché:** cambiar un test o el README no invalida las capas de la imagen.

### API key en Docker

- La clave **no** está en el Dockerfile ni en la imagen: se pasa al arrancar con `-e API_KEY=...`.
- La imagen se puede publicar sin exponer el secreto, y cada entorno (local, Render…) usa su propia clave.

### Pruebas realizadas (Docker 28.5.1)

| Prueba | Resultado |
|---|---|
| `docker build -t lab-qc-api .` | Imagen de 209 MB |
| `GET /health` en el contenedor (`-p 8020:8000`) | 200 · `{"status":"ok","muestras":6497}` |
| `POST /v1/muestras` sin clave | 401 |
| `POST /v1/admin/recargar` con clave | 200 · `{"muestras":6497}`: el contenedor descarga de UCI |
| `docker exec ... whoami` | `appuser` (no root) |
| `docker inspect` tras 30 s | `healthy` |
| `-e PORT=9000 -p 8021:9000` | 200 en `/health`: respeta la variable `PORT` |
