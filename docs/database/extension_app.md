# Extensión `app` — tablas propias del sistema

AdventureWorks no representa lotes con caducidad, alertas, configuración de riesgo,
pronósticos ni evaluaciones. Esos datos viven en el esquema PostgreSQL **`app`** y se
administran con migraciones de Django; las tablas originales de AdventureWorks nunca se
modifican (`AGENTS.md`).

## Creación del esquema

`apps/core/migrations/0001_crear_esquema_app.py` ejecuta `CREATE SCHEMA IF NOT EXISTS app`
antes de las migraciones de las apps de extensión, que dependen de ella. No se crea desde
`database/scripts/init/` porque esas secuencias solo se ejecutan al vaciar el volumen y la
base de pruebas también necesita el esquema.

El esquema pertenece a `app_user`; `aw_reader` no tiene acceso a él.

## Tablas

| Tabla | App Django | Modelo | Propósito |
|---|---|---|---|
| `app.app_lote` | `lots` | `Lote` | Lotes registrados por el usuario, con caducidad opcional y cantidad restante. |
| `app.app_alerta` | `alerts` | `Alerta` | Alertas operativas por producto y ubicación. |
| `app.app_configuracion_riesgo` | `risk` | `ConfiguracionRiesgo` | Umbrales del motor difuso; una sola configuración activa. |
| `app.app_evaluacion_riesgo` | `risk` | `EvaluacionRiesgo` | Evaluaciones conservadas para explicar y auditar el riesgo. |
| `app.app_pronostico` | `forecasting` | `Pronostico` | Resultados de pronóstico con método, ventana, horizonte y fecha. |
| `app.app_conversacion` | `assistant` | `Conversacion` | Conversaciones de cada usuario con el agente (H18). |
| `app.app_mensaje` | `assistant` | `Mensaje` | Mensajes del usuario y del asistente (H18). |
| `app.app_evento_agente` | `assistant` | `EventoAgente` | Auditoría de cada llamada a herramienta del agente (H18). |
| `app.app_documento` | `documents` | `Documento` | Versiones de documentos para RAG con su texto y estado de indexación (H19). |
| `app.app_fragmento_documento` | `documents` | `FragmentoDocumento` | Fragmentos con su embedding `vector(768)` de pgvector (H19). |

### `app.app_lote`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK autoincremental |
| `product_id` | integer | no | `productid` lógico de AdventureWorks |
| `location_id` | integer | no | `locationid` lógico de AdventureWorks |
| `codigo_lote` | varchar(50) | no | Único por producto y ubicación |
| `fecha_ingreso` | timestamptz | no | Por defecto, fecha de registro |
| `fecha_caducidad` | timestamptz | sí | No se infiere si no fue registrada |
| `cantidad` | integer | no | **Cantidad restante**, no inicial |
| `created_at` / `updated_at` | timestamptz | no | Auditoría |

Restricciones: `cantidad >= 0`, `fecha_caducidad >= fecha_ingreso` (o nula) y
`(product_id, location_id, codigo_lote)` único.

### `app.app_alerta`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `product_id` / `location_id` | integer | no | Referencias lógicas a AdventureWorks |
| `tipo` | varchar(20) | no | `caducidad`, `desabasto`, `stock_bajo`, `exceso` |
| `severidad` | varchar(10) | no | `baja`, `media`, `alta`, `critica` |
| `mensaje` | text | no | Texto para el usuario |
| `estado` | varchar(12) | no | `pendiente` (por defecto), `revisada`, `resuelta` |
| `created_at` / `updated_at` | timestamptz | no | Auditoría |

Restricciones `CHECK` para `tipo`, `severidad` y `estado`.

### `app.app_configuracion_riesgo`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `cobertura_baja` | numeric(6,2) | no | Días |
| `cobertura_critica` | numeric(6,2) | no | Días; debe ser ≤ `cobertura_baja` |
| `variabilidad_alta` | numeric(6,2) | no | Coeficiente de variación |
| `activo` | boolean | no | `True` por defecto |
| `created_at` / `updated_at` | timestamptz | no | Auditoría |

Restricciones: umbrales no negativos, `cobertura_critica <= cobertura_baja` y un índice
único parcial que garantiza **una sola configuración activa**. Las configuraciones
anteriores se conservan con `activo = False`.

### `app.app_evaluacion_riesgo`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `product_id` / `location_id` | integer | no | Referencias lógicas a AdventureWorks |
| `fecha` | timestamptz | no | Fecha del cálculo |
| `score` | numeric(5,2) | no | 0–100 |
| `nivel` | varchar(6) | no | `bajo` (0–34), `medio` (35–69), `alto` (70–100) |
| `explicacion` | text | no | Variables, reglas y datos faltantes en texto |
| `detalle` | jsonb | no | Desde H23: fecha de referencia, ventana, umbrales, variables, pertenencias, reglas activadas, datos faltantes y notas. `{}` por defecto |
| `created_at` | timestamptz | no | Auditoría |

Las filas las genera el motor difuso de H23 (`POST /api/risks/evaluate/` o
`python manage.py evaluate_stockout_risk`); ver `docs/ai-evaluation/riesgo_difuso.md`.

### `app.app_pronostico`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `product_id` | integer | no | Referencia lógica a AdventureWorks |
| `location_id` | integer | sí | Desde H24 admite nulo: pronóstico del producto en todas las ubicaciones (las ventas no registran ubicación) |
| `fecha_generacion` | timestamptz | no | Por defecto, fecha de registro |
| `horizonte` | smallint | no | Días hacia adelante; > 0 |
| `demanda_estimada` | numeric(12,2) | no | Unidades para el horizonte; ≥ 0 |
| `metodo` | varchar(20) | no | `promedio_movil`, `ingenuo` |
| `ventana` | smallint | sí | Meses usados; nulo si el método no la requiere |
| `fecha_corte` | date | sí | Desde H24: último día de historial usado |
| `detalle` | jsonb | no | Desde H24: periodo, demanda diaria, meses usados, historial, evaluación con meses reservados y notas. `{}` por defecto |
| `created_at` | timestamptz | no | Auditoría |

Las filas las genera `python manage.py generate_forecasts` (H24, migración
`forecasting.0002`); ver `docs/ai-evaluation/pronostico_demanda.md`.

### `app.app_conversacion`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | uuid | no | PK; es el `conversation_id` de la API |
| `usuario_id` | bigint | no | FK al usuario de Django (`ON DELETE CASCADE`) |
| `titulo` | varchar(120) | no | Primera línea del primer mensaje (máx. 80 caracteres); puede ser vacío |
| `created_at` | timestamptz | no | Índice `app_conv_usuario_fecha_idx` (`usuario_id, created_at DESC`) |

### `app.app_mensaje`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `conversacion_id` | uuid | no | FK a `app_conversacion` (`ON DELETE CASCADE`) |
| `rol` | varchar(10) | no | `user`, `assistant` (`CHECK app_mensaje_rol_valido`) |
| `contenido` | text | no | Texto del mensaje o de la respuesta |
| `created_at` | timestamptz | no | Índice `app_mensaje_conv_fecha_idx` (`conversacion_id, created_at`) |

### `app.app_evento_agente`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `mensaje_id` | bigint | no | FK al mensaje del asistente que originó la llamada |
| `orden` | smallint | no | Posición de la llamada; único por mensaje (`app_evento_mensaje_orden`) |
| `herramienta` | varchar(60) | no | Nombre de la herramienta; índice |
| `argumentos_resumidos` | jsonb | no | Argumentos pedidos por el modelo, acotados y con claves secretas ocultas |
| `resultado_resumido` | jsonb | no | `ok`, `total`, `mostrados`, `truncado` y `error`; nunca las filas |
| `ok` | boolean | no | Si la herramienta devolvió datos; índice |
| `fuente` | varchar(200) | no | Tablas consultadas, p. ej. `AdventureWorks · purchasing.vendor` |
| `duracion_ms` | integer | no | Validación y ejecución; `0` si LangChain rechazó los argumentos antes de ejecutar |
| `created_at` | timestamptz | no | Índice `app_evento_fecha_idx` |

Sólo se guardan las respuestas correctas del agente, en una transacción. El registro se
consulta en el admin de Django (`/admin/assistant/`), de solo lectura; sólo un superusuario
puede borrar.

### `app.app_documento`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `nombre` | varchar(150) | no | Identifica el documento; cada carga es una versión |
| `nombre_archivo` | varchar(255) | no | Nombre original del archivo |
| `tipo` | varchar(4) | no | `txt`, `md`, `pdf` (`CHECK`) |
| `version` | integer | no | ≥ 1; único por `nombre` (`app_documento_version_unica`) |
| `estado` | varchar(12) | no | `procesando`, `indexado`, `error` (`CHECK`); índice |
| `vigente` | boolean | no | Versión indexada más reciente; una por `nombre` (índice único parcial `app_documento_una_vigente`) y sólo si está `indexado` (`CHECK app_documento_vigente_indexado`) |
| `tamano_bytes` | integer | no | Tamaño del archivo cargado |
| `sha256` | varchar(64) | no | Huella del archivo para trazabilidad |
| `texto` | text | no | Texto extraído; en PDF, páginas separadas por `\f`. Se reutiliza al reindexar |
| `proveedor_embeddings` | varchar(20) | no | `local`, `ollama` o `gemini`; vacío si nunca se indexó |
| `total_fragmentos` | integer | no | Fragmentos de la última indexación correcta |
| `error` | varchar(300) | no | Motivo del fallo de indexación, sin detalles del proveedor |
| `cargado_por_id` | bigint | sí | FK al usuario (`ON DELETE SET NULL`) |
| `fecha_carga` | timestamptz | no | Índice `app_documento_fecha_idx` |
| `fecha_indexacion` | timestamptz | sí | Última indexación correcta |

El archivo original no se guarda: sólo su texto, tamaño y huella.

### `app.app_fragmento_documento`

| Columna | Tipo | Nulo | Notas |
|---|---|---|---|
| `id` | bigint | no | PK |
| `documento_id` | bigint | no | FK a `app_documento` (`ON DELETE CASCADE`) |
| `orden` | integer | no | Posición; único por documento (`app_fragmento_orden_unico`) |
| `pagina` | integer | sí | Página del PDF; nulo en texto y Markdown |
| `contenido` | text | no | Hasta 1000 caracteres |
| `embedding` | vector(768) | no | Índice HNSW `app_fragmento_embedding_idx` con `vector_cosine_ops` |

La migración `documents.0001_initial` ejecuta `CREATE EXTENSION IF NOT EXISTS vector` (además
de `database/scripts/init/00_extensions.sql`) para que la extensión exista en bases ya creadas
y en la de pruebas; requiere que `app_user` pueda crear extensiones, como en Compose.

## Índices

Todas las tablas tienen índices sobre `product_id`, `location_id`, sus fechas relevantes y
los campos de estado (`estado`, `nivel`). Las combinaciones más frecuentes
(`product_id, location_id` y `estado, severidad`) también están cubiertas. Los nombres se
declaran explícitamente en los modelos para que las migraciones sean estables.

## Relación con AdventureWorks

`product_id` y `location_id` son **referencias lógicas**, no claves foráneas: las tablas de
AdventureWorks son `managed = False`, no se migran y no existen en la base de pruebas. La
validación de que el producto o la ubicación existen se hace en los `selectors`/`services`
antes de escribir, y las lecturas se combinan con los modelos de `catalog` e `inventory`.

## Lotes y alertas de caducidad (H11)

Los lotes se registran con `POST /api/lots/` (sólo `administrador`) y se consultan con
`GET /api/lots/`. El estado de caducidad se **calcula** en cada lectura; no se guarda en la
tabla. `app_lote.fecha_caducidad` es opcional y, si no se registró, el sistema no infiere
ninguna fecha: la API devuelve `expires_at: null`, `days_to_expiry: null` y
`expiry_status: "sin_caducidad"`.

`EXPIRY_ALERT_DAYS` (variable de entorno, por defecto 30) define el umbral de días naturales
para considerar un lote «próximo» a caducar. No hay tabla de configuración: es un parámetro
de despliegue y puede sobreescribirse por ejecución.

### Comandos

```bash
docker compose exec backend python manage.py seed_lots          # demo + alertas
docker compose exec backend python manage.py seed_lots --reset  # recrea los DEMO-*
docker compose exec backend python manage.py generate_expiry_alerts
docker compose exec backend python manage.py generate_expiry_alerts --days 15
```

- `seed_lots` registra lotes `DEMO-*` con fechas relativas a hoy (uno próximo a caducar, uno
  ya vencido y uno sin caducidad) y es idempotente por `(product_id, location_id,
  codigo_lote)`; `--reset` borra sólo los `DEMO-*`. Al terminar ejecuta
  `generate_expiry_alerts`, salvo con `--skip-alerts`. Falla si AdventureWorks no está
  cargado, en lugar de sembrar referencias inexistentes.
- `generate_expiry_alerts` crea o actualiza **una alerta pendiente por producto y ubicación**
  de tipo `caducidad`, con el lote más urgente y el número de afectados. Sólo considera
  lotes con cantidad restante mayor que cero y con fecha registrada. La severidad es
  determinista: `critica` si ya caducó o caduca hoy, `alta` en el primer tercio del umbral y
  `media` en el resto. Las alertas resueltas no se reabren; si el lote sigue próximo, la
  siguiente ejecución crea una pendiente nueva. No se ejecuta automáticamente: lo invoca un
  programador externo o el equipo.

Las alertas son avisos para revisión humana y **no** modifican existencias ni la cantidad del
lote. El motor de reglas (H21) detecta existencias bajo mínimo, lotes vencidos y órdenes de
compra atrasadas como hallazgos calculados, sin persistirlos; generar alertas de desabasto,
stock bajo y exceso en esta tabla está pendiente.

## Pruebas

- `apps/core/tests/test_extension_schema.py` verifica que las tablas estén en el esquema
  `app`, que las migraciones se aplicaron y que existen las restricciones e índices.
- Cada app de extensión prueba sus `CHECK`, unicidad y valores válidos en
  `apps/*/tests/test_models.py`.
- `apps/assistant/tests/test_audit.py` cubre el registro de conversaciones, mensajes y
  eventos, los resúmenes sin secretos, el aislamiento por usuario de la API de historial y
  el admin de solo lectura.
- `apps/documents/tests/` cubre la extracción y fragmentación, los proveedores de
  embeddings, la carga con validación de formato y tamaño, el versionado, la reindexación y
  una búsqueda por similitud de coseno sobre pgvector.
- `apps/lots/tests/test_lots_api.py` cubre el CRUD, los permisos por rol, CSRF, la validación
  de producto/ubicación, la unicidad del código y los estados de caducidad.
  `apps/lots/tests/test_seed_lots.py` prueba el comando de demostración y
  `apps/alerts/tests/test_expiry_alerts.py` la severidad, el umbral, la idempotencia y la
  conservación de alertas resueltas.
