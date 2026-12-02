# Guion de demo · capturas de pantalla

Guion para generar las capturas que acreditan el funcionamiento de la API en local. Cada paso indica qué ejecutar, qué debe verse y cómo nombrar la captura (carpeta `docs/capturas/`).

> Los cambios de escritura viven en memoria: al reiniciar el servidor se recargan los 6.497 datos originales. Si algo sale mal, basta con reiniciar.

## 0. Preparación

Terminal 1 (servidor):

```powershell
$env:API_KEY = "demo-pontia"
python -m uvicorn app.main:app --reload
```

Abre http://127.0.0.1:8000/docs en el navegador. Para escribir, pulsa **Authorize** y pega `demo-pontia` (cabecera `X-API-Key`). Para las pruebas de 401, usa *Authorize → Logout*.

Tip: haz las capturas con la respuesta desplegada y la URL/petición visibles (en `/docs`, el *Curl* y el *Server response*).

## 1. Salud — `01_health.png`

`GET /health` → **200** · `{"status":"ok","muestras":6497}`

## 2. Listado con filtros y paginación

| Captura | Petición | Debe verse |
|---|---|---|
| `02a_listado_basico.png` | `GET /v1/muestras` | 200 · `total: 6497`, `limite: 20`, 20 resultados |
| `02b_listado_filtros.png` | `GET /v1/muestras?tipo=tinto&calidad_min=7&limite=5` | 200 · 5 resultados, todos tintos con `calidad ≥ 7`; `total` menor |
| `02c_listado_pagina.png` | `GET /v1/muestras?limite=5&desplazamiento=5` | 200 · segunda página (ids 6 a 10) |
| `02d_filtro_invalido.png` | `GET /v1/muestras?calidad_min=9&calidad_max=3` | **422** · `calidad_min` no puede ser mayor que `calidad_max` |

## 3. Detalle y 404

| Captura | Petición | Debe verse |
|---|---|---|
| `03a_detalle.png` | `GET /v1/muestras/1` | 200 · muestra completa con `id` |
| `03b_detalle_404.png` | `GET /v1/muestras/99999` | **404** |

## 4. Seguridad: API key

| Captura | Petición | Debe verse |
|---|---|---|
| `04a_post_sin_clave.png` | `POST /v1/muestras` (sin Authorize) con el cuerpo del paso 5 | **401** · API key ausente o inválida |
| `04b_post_clave_mala.png` | Igual, con la clave `incorrecta` | **401** |

## 5. Alta (POST) — `05_post_201.png`

Con Authorize `demo-pontia`, `POST /v1/muestras`:

```json
{
  "tipo": "tinto", "acidez_fija": 7.4, "acidez_volatil": 0.7, "acido_citrico": 0.0,
  "azucar_residual": 1.9, "cloruros": 0.076, "so2_libre": 11.0, "so2_total": 34.0,
  "densidad": 0.9978, "ph": 3.51, "sulfatos": 0.56, "alcohol": 9.4, "calidad": 5
}
```

Debe verse **201** y `id: 6498`. Apunta el id: se usa en los pasos siguientes.

## 6. Validación (422)

Mismo cuerpo, cambiando un campo:

| Captura | Cambio | Debe verse |
|---|---|---|
| `06a_422_ph.png` | `"ph": 20` | **422** · `ph` debe ser ≤ 14 |
| `06b_422_so2.png` | `"so2_libre": 50` (con `so2_total: 34`) | **422** · `so2_libre no puede superar a so2_total` |
| `06c_422_calidad.png` | `"calidad": 15` | **422** |
| `06d_422_falta_campo.png` | Quita `alcohol` | **422** · campo requerido |

## 7. Modificación

| Captura | Petición | Debe verse |
|---|---|---|
| `07a_put.png` | `PUT /v1/muestras/6498` con la muestra completa y `"calidad": 7` | 200 · `calidad: 7` |
| `07b_put_incompleto.png` | `PUT /v1/muestras/6498` con solo `{"calidad": 3}` | **422** (PUT exige todos los campos) |
| `07c_patch.png` | `PATCH /v1/muestras/6498` con `{"calidad": 9}` | 200 · solo cambia `calidad`; el resto intacto |

## 8. Baja

| Captura | Petición | Debe verse |
|---|---|---|
| `08a_delete.png` | `DELETE /v1/muestras/6498` | **204** |
| `08b_get_tras_delete.png` | `GET /v1/muestras/6498` | **404** |

## 9. Sincronización con la fuente (UCI) y caída → 503

**9a.** `POST /v1/admin/recargar` con clave → **200** · `{"muestras": 6497}`. Captura: `09a_recarga_ok.png`.

**9b. Simular la caída de la fuente.** Para el servidor (Ctrl+C) y relánzalo apuntando a una URL inexistente:

```powershell
$env:API_KEY = "demo-pontia"
$env:URL_FUENTE = "http://localhost:1/{}.csv"
python -m uvicorn app.main:app --reload
```

Repite `POST /v1/admin/recargar` → **503** · «La fuente de datos (UCI) no está disponible». Haz **dos capturas**:

- `09b_recarga_503.png`: la respuesta en `/docs`.
- `09c_recarga_503_log.png`: la terminal del servidor con la línea `ERROR` de logging.

**9c. Los datos no se pierden.** Con la fuente caída, `GET /health` sigue devolviendo `muestras: 6497` → `09d_datos_intactos.png`.

Después, cierra el servidor y borra la variable: `Remove-Item Env:URL_FUENTE`.

## 10. Tests — `10_pytest.png`

```powershell
python -m pytest -v
```

Debe verse **63 passed** en menos de 1 segundo.

## 11. Docker

```powershell
docker build -t lab-qc-api .
docker run -d --name lab-qc -p 8000:8000 -e API_KEY=demo-pontia lab-qc-api
docker ps
```

| Captura | Qué debe verse |
|---|---|
| `11a_docker_build.png` | Final del build sin errores |
| `11b_docker_ps_healthy.png` | `docker ps` con estado `(healthy)` (tarda ~30 s) |
| `11c_docker_docs.png` | `/docs` abierto desde el contenedor |
| `11d_docker_whoami.png` | `docker exec lab-qc whoami` → `appuser` (no root) |

Limpieza: `docker rm -f lab-qc`.

## Checklist de requisitos

| Requisito | Capturas |
|---|---|
| Datos de fuente real | 09a |
| Listado con filtro y paginación | 02a–02d |
| Detalle con 404 | 03a, 03b |
| POST / PUT / PATCH / DELETE | 05, 07a, 07c, 08a |
| Validación 422 | 06a–06d, 07b |
| `/health` | 01 |
| Extra · API key | 04a, 04b |
| Extra · 503 + logging | 09b, 09c, 09d |
| Extra · pytest + TestClient | 10 |
| Extra · Dockerfile | 11a–11d |
