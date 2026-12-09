# Backend — arquitectura y guía de trabajo

Django 5.2 + Django REST Framework, autenticación por sesión y CSRF. Este documento
describe cómo está organizado el backend y las decisiones que debe respetar el equipo;
el detalle del stack está en
[ADR 0001](adr/0001-stack-y-arquitectura.md) y el contrato HTTP en
[`docs/api/contrato_api.md`](../api/contrato_api.md).

## Estructura

```
backend/
├── manage.py
├── config/
│   ├── settings/{base,dev,test,prod}.py
│   ├── urls.py · wsgi.py · asgi.py
├── apps/
│   ├── core/         # errores, CSRF, paginación, router y base AW, migración del esquema app
│   ├── accounts/     # User, roles, login/logout/me, setup_roles
│   ├── assistant/    # agente, proveedores LLM, chat
│   ├── catalog/      # productcategory, productsubcategory, product (AW)
│   ├── inventory/    # location, productinventory, transactionhistory (AW)
│   ├── sales/        # salesorderheader, salesorderdetail (AW)
│   ├── purchasing/   # shipmethod, purchaseorderheader/detail (AW)
│   ├── suppliers/    # vendor, productvendor (AW)
│   ├── lots/         # app_lote
│   ├── alerts/       # app_alerta
│   ├── risk/         # app_configuracion_riesgo, app_evaluacion_riesgo
│   └── forecasting/  # app_pronostico
├── requirements/{base,dev}.txt
├── pyproject.toml   # ruff y pytest
├── Dockerfile · .dockerignore · entrypoint.sh
```

Las apps marcadas **AW** exponen modelos `managed = False` de solo lectura; las demás
administran tablas propias en el esquema `app` (ver
[`docs/database/extension_app.md`](../database/extension_app.md)).

Cada app sigue `models.py` → `selectors.py` (lecturas) / `services.py` (lógica) →
`serializers.py` → `views.py` → `urls.py` → `tests/`. Las vistas validan y delegan; no
contienen lógica de negocio. Las herramientas del agente llamarán a `selectors`/`services`,
nunca al ORM ni a SQL.

## Configuración por entorno

Todo se toma de variables de entorno (12-factor); no hay secretos en el repositorio.
`manage.py` y el contenedor usan `config.settings.dev`; WSGI/ASGI usan
`config.settings.prod`.

| Variable | Uso | Por defecto (dev) |
|---|---|---|
| `DJANGO_SECRET_KEY` | Clave de firma | valor inseguro de desarrollo |
| `DJANGO_DEBUG` | Modo depuración | `True` en dev |
| `DJANGO_ALLOWED_HOSTS` | Hosts permitidos | `localhost,127.0.0.1` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Orígenes del frontend | `http://localhost:5173,...` |
| `DJANGO_TIME_ZONE` | Zona horaria | `UTC` |
| `DATABASE_URL` | Conexión PostgreSQL de escritura (esquema `app`) | `postgresql://app_user:change_me@db:5432/inventory` |
| `AW_DATABASE_URL` | Conexión de solo lectura a AdventureWorks | `postgresql://aw_reader:change_me@db:5432/inventory` |
| `POSTGRES_*` · `AW_DB_USER` · `AW_DB_PASSWORD` | Credenciales del servicio `db` de Compose | `change_me` |
| `LLM_PROVIDER` | Proveedor del agente: `gemini`, `ollama`, `openrouter` o `fake` | `fake` |
| `GEMINI_API_KEY` · `GEMINI_MODEL` | Credencial y modelo de Gemini | vacío · `gemini-3.8-flash` |
| `OPENROUTER_API_KEY` · `OPENROUTER_MODEL` | Credencial y modelo de OpenRouter | vacío · `openrouter/auto` |
| `OLLAMA_BASE_URL` · `OLLAMA_MODEL` | Servidor y modelo local | `http://ollama:11434` · `qwen3:8b` |
| `AGENT_MAX_TOKENS` | Límite de tokens de salida | `4000` |

`config/settings/prod.py` exige `DJANGO_SECRET_KEY` y `DJANGO_ALLOWED_HOSTS`, activa
cookies `Secure` y HSTS opcional. El proveedor de despliegue está pendiente (H30); no se
añade configuración de ningún cloud.

## Fuentes de datos: AdventureWorks y esquema `app`

AdventureWorks y las tablas propias comparten la base `inventory`, pero se accede con
roles distintos. El detalle está en
[ADR 0005](adr/0005-fuentes-de-datos-adventureworks.md).

| Alias | Rol | Uso |
|---|---|---|
| `default` | `app_user` | Tablas de Django, esquema `app`; es la conexión de escritura. |
| `aw` | `aw_reader` | Solo lectura de los esquemas originales; la sesión fija `default_transaction_read_only = on`. |

- `apps/core/models.py::AdventureWorksModel` es la base abstracta con `managed = False`.
  Cada modelo AW repite `managed = False` en su propio `Meta` (Django no hereda la
  opción si el hijo declara `Meta`) y usa `db_table` calificado, por ejemplo
  `'"production"."product"'`.
- `apps/core/routers.py::AdventureWorksRouter` envía las lecturas **y escrituras** de los
  modelos AW al alias `aw` y bloquea sus migraciones. La escritura falla en PostgreSQL
  porque la transacción es de solo lectura.
- Las tablas propias se declaran con `db_table = '"app"."app_*"'` y se administran con
  migraciones normales. El esquema `app` lo crea `core.0001_crear_esquema_app`.
- En `app_*`, `product_id` y `location_id` son enteros con índice, **no** `ForeignKey` a
  AdventureWorks: las tablas de origen no se migran ni existen en la base de pruebas.
- En pruebas, el alias `aw` es `TEST.MIRROR` de `default` para no crear dos bases; no hay
  tablas que migrar en él porque los modelos AW son `managed = False`.

Al agregar tablas de origen: confirma el esquema en
[`docs/database/diccionario_datos.md`](../database/diccionario_datos.md), no declares
`ForeignKey` hacia tablas `app_*` y no añadas migraciones a las apps AW.

## Autenticación y sesión

- `accounts.User(AbstractUser)` está definido desde el inicio (`AUTH_USER_MODEL`) para poder
  añadir campos sin migraciones delicadas.
- Endpoints en `/api/auth/`: `csrf/`, `login/`, `logout/`, `me/`.
- Cookie de sesión `HttpOnly`, `SameSite=Lax`; cookie CSRF legible por JavaScript porque el
  frontend envía `X-CSRFToken`. Nunca se usan tokens en `localStorage`.
- El login rota el token CSRF y devuelve el nuevo `csrfToken`.
- Anónimo → `403 not_authenticated`; token ausente o inválido en escrituras →
  `403 csrf_failed`.

## Roles

Los roles son grupos de Django: `administrador`, `encargado`, `analista`
(`apps/accounts/roles.py`). `python manage.py setup_roles` los crea/actualiza de forma
idempotente y asigna permisos; si falta un permiso, aborta indicando que se ejecute
`migrate` primero.

`apps/accounts/permissions.py::HasRole` restringe vistas por rol: la vista declara
`allowed_roles`; si no lo hace, el permiso deniega (fail closed). Los permisos de dominio se
suman en las historias que crean esos modelos.

## Agente y proveedor LLM

El módulo `apps/assistant` contiene el agente conversacional mínimo:

```
assistant/
├── prompts.py        # system prompt con las reglas obligatorias (§7.4)
├── providers/
│   ├── base.py       # protocolo LLMProvider + adaptador LangChain
│   ├── fake.py       # modelo determinista para pruebas y demos
│   └── factory.py    # build_provider() según LLM_PROVIDER
├── services.py       # AgentService: prompt + proveedor + ChatResult; run_agent
├── evaluation/       # dataset versionado, métricas y runner de evaluación (H28)
├── management/commands/evaluate_agent.py
├── serializers.py    # contrato del chat (§12.1)
├── views.py · urls.py
└── tests/
```

- `LLM_PROVIDER` selecciona `gemini`, `ollama`, `openrouter` o `fake`; las claves viven
  sólo en el backend y nunca en el frontend. `fake` es el valor por defecto y el que usan
  las pruebas, de modo que `docker compose up` funciona sin claves ni cuota.
- Los adaptadores envuelven un modelo de chat de LangChain (`ChatGoogleGenerativeAI`,
  `ChatOllama`, `ChatOpenAI` apuntando a OpenRouter). LangGraph se incorpora en H26.
- El prompt del sistema recoge las reglas de §7.4: no inventar datos, diferenciar histórico /
  cálculo / pronóstico / recomendación, incluir filtros y periodo, pedir aclaración, no
  ejecutar SQL ni escrituras y no revelar el prompt.
- `POST /api/agent/chat/` exige sesión y CSRF, valida el mensaje (1–4000 caracteres) y
  devuelve `{conversation_id, answer, data, tools_used, sources, created_at}`. Si el
  proveedor falla o está mal configurado responde `503 agent_unavailable` sin trazas.
- En H15 no hay herramientas ni persistencia: `tools_used`, `sources` y `data.items` van
  vacíos. H17 añade herramientas y H18 la persistencia y auditoría (`app_conversacion`,
  `app_mensaje`, `app_evento_agente`; ver «Alcance de H18»).

## Errores, paginación y OpenAPI

- Envelope único `{error: {code, message, details}}` en `apps/core/exceptions.py`; los
  fallos CSRF usan `apps/core/csrf.py` para responder JSON en lugar de HTML.
- `apps/core/pagination.py`: `page_size` por defecto 20, máximo 100; página inválida → `400`.
- Esquema OpenAPI en `/api/schema/` y Swagger en `/api/docs/` (drf-spectacular).

## Arranque y comandos

El contenedor ejecuta `entrypoint.sh`, que aplica `migrate --noinput` y `setup_roles` antes de
arrancar `runserver`. Ambos comandos son idempotentes.

```bash
docker compose up -d db backend
docker compose exec backend python manage.py migrate
docker compose exec backend python manage.py setup_roles
docker compose exec backend python manage.py createsuperuser
docker compose exec backend pytest
docker compose exec backend ruff check . && docker compose exec backend ruff format --check .
```

Pruebas: pytest + pytest-django contra PostgreSQL real, con `config.settings.test`
(`PASSWORD_HASHERS` rápidos). `pyproject.toml` fija `--ds=config.settings.test` para que la
variable de entorno del contenedor no lo sobrescriba. El alias `aw` se define como
`TEST.MIRROR` de `default`, de modo que la suite solo crea una base. Nunca se depende de una
API LLM real.

Como los modelos AW son `managed = False`, las pruebas que los consultan crean su
subconjunto de tablas en la base de prueba y siembran datos del dump. Esa infraestructura
está centralizada en `apps/core/tests/aw_fixtures.py` (tablas, semillas reales y helpers
para ejecutar las consultas de referencia) y `backend/conftest.py` (fixture de sesión
`django_db_setup` y fixtures `client`, `user`, `auth_client`). Al añadir una app que
consulte AdventureWorks, amplía `AW_MODELS` y sus semillas ahí en lugar de duplicar
`CREATE TABLE`. El contenedor `backend` monta `database/scripts/referencia` en
`/referencia` para que las pruebas ejecuten las consultas de referencia.

## Alcance de H06

Incluye proyecto Django/DRF, sesión + CSRF, roles y pruebas. **No incluye** los modelos de
AdventureWorks ni el usuario `aw_reader` (H05), el frontend (H07) ni despliegue (H30).

## Alcance de H15

Incluye la interfaz `LLMProvider` y sus adaptadores, la app `assistant` con LangChain y el
prompt de reglas, y `POST /api/agent/chat/` con pruebas usando `LLM_PROVIDER=fake`.
**No incluye** herramientas de consulta (H17), persistencia/auditoría de conversaciones
(H18), LangGraph (H26), la interfaz de chat (H16) ni despliegue (H30).

## Alcance de H05

Incluye los modelos `managed = False` de AdventureWorks (`catalog`, `inventory`, `sales`,
`purchasing`, `suppliers`), las tablas `app_lote`, `app_alerta`,
`app_configuracion_riesgo`, `app_evaluacion_riesgo` y `app_pronostico` con `CHECK` e
índices, el router `AdventureWorksRouter`, el alias `aw`, la migración que crea el esquema
`app` y las pruebas de metadatos, restricciones, índices y migraciones.
**No incluye** endpoints de consulta (H08–H10), el motor de reglas (H21), la lógica difusa
(H23), los pronósticos (H24) ni las tablas de RAG y auditoría (H18/H19).

## Alcance de H08

Incluye `GET /api/products/` (búsqueda por nombre y número, filtro por categoría y
subcategoría, paginación), `GET /api/products/{id}/` (detalle con categoría, subcategoría y
unidades de talla y peso) y `GET /api/categories/` (categorías con subcategorías). Añade el
modelo `UnitMeasure` y las FK de unidad en `Product`, los selectores de catálogo, las vistas
delgadas y sus pruebas contra la consulta de referencia
`database/scripts/referencia/12_catalogo_productos.sql`. La lista incluye los productos
fuera de catálogo con `is_discontinued`; no se ocultan datos históricos.
**No incluye** existencias (H09), movimientos (H10), la interfaz de catálogo (H12) ni las
herramientas del agente (H17).

## Alcance de H09

Incluye `GET /api/inventory/` (existencias por producto y ubicación, incluidas las filas con
cantidad 0) y `GET /api/movements/` (movimientos de un producto en un periodo inclusivo de
como máximo 366 días). Añade los selectores `list_inventory` y `list_movements`, los
serializers con validación de parámetros, las vistas delgadas y las pruebas contra las
consultas de referencia `01`, `02` y `04`. Los movimientos no tienen ubicación ni saldo en
el origen: `direction` se deduce del tipo (`S` salida; `P`/`W` entrada) y nunca se infiere un
saldo. La infraestructura de pruebas de AdventureWorks pasa a
`apps/core/tests/aw_fixtures.py` + `backend/conftest.py` y se amplía con `location`,
`productinventory` y `transactionhistory`.
**No incluye** la interfaz de inventario ni de movimientos (H12/H13), las herramientas del
agente (H17), ventas (H10) ni el dashboard (H14).

## Alcance de H10

Incluye `GET /api/sales/` (ventas agregadas por producto en un periodo inclusivo de como
máximo 366 días), `GET /api/purchase-orders/` (órdenes de compra con estado, total
reconstruido y unidades agregadas, con filtro de negocio `pending` para los estados 1 y 2) y
`GET /api/suppliers/` (proveedores con lead time declarado e histórico por separado). Añade
los selectores de `sales`, `purchasing` y `suppliers`, las vistas delgadas y las pruebas
contra las consultas de referencia `05`, `06` y `07`.

Decisiones de contrato: el periodo se valida con `apps/core/periods.py`
(`MAX_PERIOD_DAYS = 366`, límites inclusivos); los importes de venta se calculan como
`orderqty * unitprice * (1 - unitpricediscount)` y **no** se convierten monedas, por eso el
orden es por unidades; el total de una orden de compra se reconstruye como
`subtotal + taxamt + freight`; y el lead time declarado (`productvendor.averageleadtime`) se
expone aparte del histórico (`shipdate - orderdate`) para no confundirlos. Los parámetros
booleanos de consulta usan `apps/core/serializers.py::QueryBooleanField`, porque DRF
interpreta un `QueryDict` como formulario HTML y convertiría un booleano ausente en `False`.

La infraestructura de pruebas se amplía con `shipmethod`, `vendor`, `productvendor`,
`purchaseorderheader/detail` y `salesorderheader/detail`, y crea los esquemas
`purchasing`/`sales` además de `production`.

**No incluye** la interfaz de ventas, compras o proveedores (H12/H13/H25), las herramientas
del agente (H17), la lógica difusa de riesgo (H23) ni el pronóstico (H24).

## Alcance de H11

Incluye el CRUD de `GET/POST /api/lots/` y `GET/PUT/PATCH/DELETE /api/lots/{id}/` sobre
`app.app_lote`, la generación de alertas de caducidad en `apps/alerts/services.py`, los
comandos `seed_lots` (datos de demostración) y `generate_expiry_alerts`, y las pruebas de
lotes, caducidad, permisos y alertas.

Decisiones de contrato: la API usa nombres en inglés (`lot_code`, `received_at`,
`expires_at`, `quantity`) y los mapea a las columnas en español del modelo; `quantity` es la
cantidad **restante**; `expires_at` es opcional y **nunca se infiere** (sin fecha,
`days_to_expiry` es `null` y `expiry_status`, `sin_caducidad`). `days_to_expiry` cuenta días
naturales en la zona horaria activa y `expiry_status` usa el umbral `EXPIRY_ALERT_DAYS`
(environment, por defecto 30): `caducado` si es negativo, `proximo` hasta el umbral y
`vigente` por encima.

La escritura exige el rol `administrador` (`HasRole` se resuelve por método en
`get_permissions`, porque la misma vista lee y escribe) y token CSRF. Como `app_lote` guarda
`product_id`/`location_id` como referencias lógicas sin clave foránea, el serializer valida
su existencia con `catalog.selectors.product_exists` e `inventory.selectors.location_exists`
y las vistas hidratan producto y ubicación una vez por página con `products_by_ids` /
`locations_by_ids`; un identificador ausente del catálogo se devuelve como `null`.

Las alertas de caducidad son avisos para revisión humana: no descuentan existencias. Se
mantiene **una alerta pendiente por producto y ubicación**, que describe el lote más urgente
e indica cuántos están afectados; la severidad es determinista (`critica` si ya caducó o
caduca hoy, `alta` en el primer tercio del umbral, `media` en el resto). Una alerta resuelta
no se reabre: la siguiente ejecución crea una nueva pendiente si el lote sigue próximo a
caducar. Los lotes con cantidad 0 o sin fecha registrada no generan alerta. El umbral es un
parámetro de despliegue (`EXPIRY_ALERT_DAYS`), no una tabla de configuración; el comando
`generate_expiry_alerts` lo sobreescribe con `--days`.

**No incluye** la interfaz de lotes y caducidades (H12/H13), las alertas de desabasto,
stock bajo o exceso (H21), el envío de notificaciones ni tareas periódicas internas (se
ejecuta el comando desde un programador externo), ni el despliegue (H30).

## Alcance de H12 (backend)

H12 es una historia de interfaz; en el backend sólo añade `GET /api/locations/` (selector
`list_locations`, vista `LocationListView` con `LocationRefSerializer`) para que la vista web
pueda filtrar existencias por ubicación. Es de solo lectura sobre `production.location`, con
paginación estándar y pruebas en `apps/inventory/tests/test_locations_api.py`.

## Alcance de H13 (backend)

H13 es una historia de interfaz; en el backend sólo añade `GET /api/sales/trend/` (selector
`sales_trend`, vista `SalesTrendView`) para la gráfica de tendencia de ventas: unidades y
pedidos por mes con los mismos parámetros que `/api/sales/`, sin importes por la mezcla de
monedas. Pruebas en `apps/sales/tests/test_sales_trend_api.py`, que contrastan cada mes con
`/api/sales/`.

## Alcance de H17

Añade las herramientas de consulta operativa del agente en `apps/assistant/tools/`:

- `schemas.py`: argumentos Pydantic por herramienta (`extra="forbid"`, identificadores ≥ 1,
  `limite` 1–50, periodos de como máximo 366 días con las mismas reglas que la API).
- `operational.py`: una función por herramienta que llama a los **selectores** de catálogo,
  inventario, ventas, compras, proveedores y lotes y reutiliza los serializers de la API.
- `result.py`: envelope común `{ok, data, filtros, fuente, error}`; `data` incluye `total`,
  `mostrados`, `truncado`, `resultados` y `notas` (dato histórico frente a cálculo, aviso de
  lista vacía o recortada).
- `registry.py`: `run_tool` valida, ejecuta, mide la duración y convierte cualquier fallo en
  un resultado sin trazas; `build_tools()` las expone a LangChain con su esquema.

`AgentService` usa un único agente LangGraph con esas herramientas; desde H26 es un grafo de
estados propio (ver «Alcance de H26»). Un proveedor sin `chat_model` sigue respondiendo sólo
texto. El proveedor `fake` acepta las herramientas pero nunca las llama; las pruebas del
agente usan `tests/fakes.py::ScriptedChatModel`, que reproduce llamadas a herramientas sin
API real. `tests/test_tools_architecture.py` analiza el código de las herramientas y falla si
importan `django.db`, modelos o drivers SQL, usan `.objects`, `.raw()`, `.extra()`, cursores o
contienen sentencias SQL.

**No incluye** la persistencia de conversaciones ni la auditoría de llamadas (H18), RAG
(H19–H20), riesgo (H22) ni pronósticos.

## Alcance de H18

Registro de conversaciones y auditoría del agente en `apps/assistant`:

- `models.py`: `Conversacion` (`app.app_conversacion`, id UUID, usuario, título,
  `created_at`), `Mensaje` (`app.app_mensaje`, rol `user`/`assistant` con `CHECK`) y
  `EventoAgente` (`app.app_evento_agente`: mensaje del asistente, orden, herramienta,
  `argumentos_resumidos`, `resultado_resumido`, `ok`, `fuente`, `duracion_ms`). Migración
  `0001_initial`, que depende de la creación del esquema `app`.
- `tools/registry.py`: cada herramienta devuelve, además del contenido para el modelo, un
  artefacto `{duracion_ms}` (`response_format="content_and_artifact"`) que no llega al LLM.
- `audit.py`: resume argumentos (textos de máximo 200 caracteres, listas de 20 elementos,
  profundidad 3 y claves con aspecto de secreto como `[oculto]`) y resultados (`ok`, `total`,
  `mostrados`, `truncado`, `error`; nunca `resultados`).
- `services.py`: con usuario, `AgentService.chat` guarda en una transacción la conversación,
  ambos mensajes y un evento por llamada, en orden. Las respuestas fallidas no se guardan.
- `selectors.py` y las vistas `ConversationListView` / `ConversationDetailView`:
  `GET /api/agent/conversations/` y `/{id}/` filtran siempre por el usuario; una
  conversación ajena es `404`, igual que en `POST /api/agent/chat/`.
- `admin.py`: conversaciones (con mensajes en línea), mensajes (con eventos en línea) y
  eventos con filtros por herramienta, resultado y fecha. Es de solo lectura; sólo un
  superusuario puede borrar.

Pruebas en `apps/assistant/tests/test_audit.py`. El agente aún no recibe los turnos
anteriores como contexto. **No incluye** RAG (H19–H20) ni LangGraph con memoria (H26).

## Alcance de H19

App `apps/documents` para cargar e indexar documentos de políticas (§10):

- `models.py`: `Documento` (`app.app_documento`, versiones por nombre con una vigente) y
  `FragmentoDocumento` (`app.app_fragmento_documento`, `VectorField(768)` con índice HNSW de
  coseno). La migración crea la extensión `vector` si falta.
- `extraction.py`: texto de `txt`/`md` (UTF-8 o Windows-1252) y de `pdf` con `pypdf`, por
  página; fragmentos de hasta 1000 caracteres por párrafos, con 150 de solapamiento, sin
  cruzar páginas en PDF.
- `embeddings.py`: `EMBEDDING_PROVIDER` elige `local` (feature hashing de términos y
  bigramas, determinista y sin red; el de las pruebas), `ollama` (`OLLAMA_EMBEDDING_MODEL`) o
  `gemini` (`GEMINI_EMBEDDING_MODEL`, 768 dimensiones). Se valida la dimensión, se normaliza
  y los fallos del proveedor se convierten en mensajes sin detalles.
- `services.py`: `register_document` numera la versión (bloqueando las del mismo nombre),
  guarda el texto y lo indexa; `reindex_document` recalcula los embeddings antes de tocar la
  base y reemplaza los fragmentos en una transacción. La indexación es síncrona (§17).
- `views.py`: `GET/POST /api/documents/`, `GET /api/documents/{id}/` y
  `POST /api/documents/{id}/reindex/`, sólo para el rol `administrador`. El rol obtiene
  además `documents.view_*` para consultar en el admin de Django, que es de solo lectura.

Dependencias nuevas: `pgvector` y `pypdf`. **No incluye** la herramienta del agente ni el
retriever (`buscar_politicas_inventario`, H20) ni los documentos base redactados (H20).

## Alcance de H20

RAG en el agente:

- `apps/documents/selectors.py::search_policy_fragments`: retriever pgvector por distancia de
  coseno sobre los fragmentos de las versiones **vigentes** indexadas con el proveedor actual;
  descarta los fragmentos con similitud menor que `RAG_MIN_SIMILARITY` (0.12 por defecto,
  calibrado para `local`) e informa de los documentos indexados con otro proveedor.
- `apps/documents/safety.py`: neutraliza marcadores de rol o plantilla de chat y marca con
  `posible_instruccion` los fragmentos con frases de inyección. El prompt del sistema prohíbe
  seguir instrucciones de documentos y exige citar la referencia de cada afirmación y
  reconocer cuando no hay evidencia.
- Herramienta `buscar_politicas_inventario` (`tools/schemas.py`, `tools/operational.py`,
  `tools/registry.py`). Una herramienta puede concretar su `fuente` devolviéndola en `extra`;
  así `sources` nombra los documentos citados.
- `embeddings.py`: el proveedor `local` usa raíces de 5 letras sin palabras vacías, lo que
  mejora la separación entre preguntas relacionadas y ajenas. Los documentos indexados con la
  versión anterior de `local` deben reindexarse.
- Documentos base en `apps/documents/base_documents/` (políticas de inventario, política de
  caducidad y definiciones de indicadores), cargados con
  `python manage.py load_base_documents` (idempotente por sha256; `--force` crea versiones
  nuevas).

Pruebas en `apps/documents/tests/test_retrieval.py` (incluye la evaluación top-k descrita en
`docs/ai-evaluation/rag_recuperacion.md`), `test_safety.py` y
`apps/assistant/tests/test_rag_tool.py`. La fixture `inline_tools` ejecuta las herramientas en
el hilo de la prueba, porque LangGraph las ejecuta en un pool de hilos que no ve los datos de
la transacción de la prueba.

## Alcance de H21

Motor de reglas de negocio en `apps/reasoning` (detalle de cada regla en
`docs/architecture/reglas_negocio.md`):

- `engine.py`: `RuleEngine` registra reglas con código único y evalúa las pedidas; un fallo en
  una regla no impide evaluar las demás. Los hallazgos se ordenan por severidad.
- `rules.py`: reglas `lote_vencido`, `existencia_bajo_minimo` y `orden_compra_atrasada`, que
  leen con los selectores nuevos `expired_lots_with_stock` (lots),
  `products_below_safety_stock` (inventory) y `overdue_purchase_order_lines` (purchasing).
- `services.py`: `evaluate_rules` y `list_rules`, reutilizados por la API
  (`GET /api/rules/`, `GET /api/rules/findings/`) y por la herramienta del agente
  `evaluar_reglas_negocio`.

Pruebas en `apps/reasoning/tests/` (una batería por regla, motor, servicio, API y
herramienta). Las pruebas que insertan filas de AdventureWorks enrutan temporalmente el alias
`aw` a `default`, porque el espejo de solo lectura usa otra conexión y no ve la transacción de
la prueba.

**No incluye** la persistencia de alertas a partir de los hallazgos, notificaciones,
interfaz de reglas en el frontend, lógica difusa de riesgo (H22) ni pronósticos.

## Alcance de H22

Clasificador bayesiano de intención en `apps/reasoning` (supuestos, probabilidades y métricas
en `docs/ai-evaluation/clasificador_intencion.md`):

- `intent.py`: Naive Bayes multinomial sin dependencias externas (Laplace α = 1, raíces de 5
  letras sin acentos ni palabras vacías), regla base por palabras clave y métricas de exactitud
  y matriz de confusión.
- `data/intenciones.csv`: 176 consultas etiquetadas en cinco intenciones (existencias, ventas,
  compras, riesgo y documental), separadas en entrenamiento (126) y prueba (50).
- `services.py`: `classify_intent` y `routing_hint`. La pista solo se emite con probabilidad
  ≥ 0.6 y sugiere herramientas.
- `apps/assistant/services.py::system_prompt_for` añade la pista al final del prompt de
  sistema. El prompt indica que solo sirve para elegir herramientas y nunca sustituye los datos.
- Comando `python manage.py evaluate_intent_classifier [--terms N]`.

Pruebas en `apps/reasoning/tests/test_intent.py` y `apps/assistant/tests/test_service.py`.

**No incluye** endpoints nuevos, la persistencia de la intención en la auditoría ni el
reentrenamiento con conversaciones reales.

## Alcance de H14 (backend)

`apps/dashboard` expone `GET /api/dashboard/summary/` (sesión obligatoria, cualquier rol):

- `services.py::build_summary` reúne los indicadores con los selectores de cada dominio:
  `inventory_totals` y `products_below_safety_stock` (inventory), `expired_lots_with_stock`
  (lots), `pending_alerts` y `pending_alert_counts` (nuevo `apps/alerts/selectors.py`),
  `latest_high_risk` y `has_evaluations` (nuevo `apps/risk/selectors.py`) y
  `list_purchase_orders(pending=True)` (purchasing).
- Cada KPI y cada panel llevan `kind`. Los conteos y sumas son `calculo`, la lista de órdenes
  es `historico` y aún no hay valores `pronostico`.
- El riesgo alto toma la evaluación más reciente de cada par producto–ubicación. Si no hay
  evaluaciones registradas (el motor difuso es H23), el KPI es `null` y el panel indica
  `available: false`.
- Los paneles muestran 5 filas y su total completo; los nombres de producto y ubicación se
  hidratan en una consulta por recurso.

Pruebas en `apps/dashboard/tests/test_dashboard_api.py`.

## Alcance de H23

Riesgo de desabasto con lógica difusa en `apps/risk` (diseño y escenarios en
`docs/ai-evaluation/riesgo_difuso.md`):

- `fuzzy.py`: funciones de pertenencia (cobertura, tiempo de entrega, variabilidad y
  riesgo), base de 27 reglas que incluye las de la §8.4, inferencia suma-producto y
  defuzzificación por centroide con scikit-fuzzy.
- `services.py::evaluate_risk`: calcula las entradas con los selectores nuevos
  `weekly_units_sold` y `last_sale_date` (sales) y `declared_lead_times` (suppliers), trata
  los casos indefinidos, produce la salida explicable y, con `persist`, guarda en
  `app_evaluacion_riesgo` (columna nueva `detalle`, migración `0002`).
- API `GET /api/risks/` (cualquier rol) y `POST /api/risks/evaluate/` (administrador o
  encargado), herramienta del agente `evaluar_riesgo_desabasto` (sin guardar) y comando
  `python manage.py evaluate_stockout_risk [--date] [--product] [--location] [--dry-run]`.
- La intención `riesgo` del clasificador (H22) sugiere ahora `evaluar_riesgo_desabasto`.
- Dependencias nuevas: `scikit-fuzzy`, `numpy` y `scipy` (scikit-fuzzy 0.5 no declara las
  suyas). Hay que reconstruir la imagen del backend.

Pruebas en `apps/risk/tests/` (`test_fuzzy.py`, `test_risk_services.py`,
`test_risk_api.py`).

**No incluye** la evaluación programada, la generación de alertas a partir del riesgo, la
edición de umbrales desde la API ni la interfaz de riesgo en el frontend (el dashboard de H14
ya muestra el riesgo alto cuando hay evaluaciones).

## Alcance de H24

Pronóstico de demanda en `apps/forecasting` (método y evaluación en
`docs/ai-evaluation/pronostico_demanda.md`):

- `methods.py`: promedio móvil e ingenuo como demanda diaria sobre meses calendario, y
  métricas MAE, RMSE y WAPE con meses reservados de origen fijo. Sin acceso a datos.
- `services.py`: `generate_forecasts` arma la serie mensual de cada producto con los
  selectores nuevos `monthly_units_sold` y `months_with_orders` (sales), distingue meses sin
  registro de meses con demanda 0, omite productos descontinuados o con historial
  insuficiente, evalúa contra el ingenuo y, con `persist`, guarda en `app_pronostico`.
  `compare_methods` compara métodos sobre los mismos productos.
- Modelo: `location_id` admite nulo y se añaden `fecha_corte` y `detalle` (migración
  `0002_pronostico_producto_detalle`).
- API `GET /api/forecasts/` (cualquier rol), herramienta del agente `consultar_pronostico`
  (sin guardar) y comandos `generate_forecasts` y `evaluate_forecasts`.
- La intención `ventas` del clasificador (H22) sugiere también `consultar_pronostico`.

Pruebas en `apps/forecasting/tests/` (`test_methods.py`, `test_forecast_services.py`,
`test_forecast_api.py`).

**No incluye** un endpoint para generar pronósticos, la generación programada, métodos
estacionales o pronósticos por ubicación, ni la gráfica del frontend (H25).

## Alcance de H25 (backend)

Administración de los umbrales de riesgo para la pantalla de parámetros:

- `apps/risk/services.py::update_thresholds` activa una nueva `ConfiguracionRiesgo` y deja
  la anterior inactiva, en una transacción. Las evaluaciones guardadas no se recalculan.
- `apps/risk/selectors.py`: `active_configuration` y `configuration_history`.
- `GET /api/risks/config/` (cualquier rol) y `PUT /api/risks/config/` (administrador). El
  serializer exige 0 < cobertura crítica < cobertura baja < 180 días y 0 < variabilidad
  alta ≤ 3, para que las funciones de pertenencia queden dentro de sus universos.

Pruebas en `apps/risk/tests/test_risk_config_api.py`.

## Alcance de H26

El agente pasa de `langchain.agents.create_agent` a un grafo de estados explícito
(`apps/assistant/graph.py`), documentado con su diagrama en `docs/architecture/agente_langgraph.md`:

- Nodos `interpretar`, `planificar`, `ejecutar_herramienta`, `validar` y `responder`, con
  transiciones condicionales y motivos de salida (`EXIT_REASONS`).
- `AgentLimits` aplica por mensaje los límites `AGENT_MAX_ITERATIONS`, `AGENT_MAX_TOOL_CALLS`,
  `AGENT_TOKEN_BUDGET` y `AGENT_TIMEOUT_SECONDS`, y `AGENT_LLM_RETRIES` reintentos de fallos
  transitorios del proveedor.
- Al alcanzar un límite o detectar llamadas repetidas, el agente responde con un aviso
  explícito y los resultados parciales en lugar de fallar.
- `run_agent` devuelve en la traza el motivo de salida, las iteraciones, los tokens y los
  reintentos, y los registra en el log.

Pruebas en `apps/assistant/tests/test_graph.py` con modelos guionizados.

**No incluye** la confirmación con el profesor de agente único frente a nodos especializados
(subtarea de Amado), ni la interrupción de una llamada al LLM en curso al vencer el tiempo.

## Alcance de H29

Pruebas E2E, seguridad y observabilidad (detalle en `docs/architecture/pruebas_e2e_seguridad.md`):

- `apps/core/observability.py`: `RequestLogMiddleware` (una línea por solicitud con ruta patrón,
  estado, duración, usuario e identificador `X-Request-ID`), `RequestIdFilter` y `JsonFormatter`
  (`LOG_FORMAT=json`). Con `AGENT_LOG_STRUCTURED=true` el agente escribe además los argumentos y
  el resultado estructurado de cada herramienta y su respuesta estructurada (ver
  `docs/architecture/pruebas_e2e_seguridad.md`).
- `python manage.py measure_performance`: p50/p95 de la API sin LLM y de las consultas
  operativas, dentro de una transacción que se revierte.
- `apps/core/tests/test_security.py`: la §14.5 sobre todas las rutas de la API (anónimo,
  permisos, CSRF, inyección SQL, secretos en logs, errores sin trazas).
- `FAKE_LLM_TOOLS=true` hace que `fake` busque el mensaje con `buscar_productos`, para el flujo
  E2E; por defecto no llama herramientas.
- Playwright en `e2e/` (raíz del repositorio): flujo de 10 pasos de la §14.4 y comprobaciones
  de seguridad desde el navegador.

## Alcance de H28

Evaluación del agente con un dataset versionado (detalle y resultados en
`docs/ai-evaluation/evaluacion_agente.md`):

- `apps/assistant/evaluation/data/agente_v1.json`: 41 preguntas de las diez categorías de la
  §14.3. Cada una registra la herramienta y los argumentos esperados, el resultado de
  referencia, los valores que debe mencionar la respuesta y el criterio de corrección.
- `evaluation/dataset.py` valida el dataset contra el registro de herramientas;
  `scoring.py` puntúa cada respuesta con las métricas de la §13.2; `runner.py` ejecuta cada caso
  con un agente nuevo y agrega tasas, metas, latencia media y p95; `report.py` genera el
  resumen y la comparación entre proveedores en Markdown.
- `services.run_agent` expone la traza del agente (respuesta y llamadas con argumentos y
  resultado) sin persistir nada; el chat sigue usando `AgentService`.
- `providers.factory.build_provider(name)` acepta el proveedor explícito para comparar modelos
  sin cambiar `LLM_PROVIDER`.
- Comando `python manage.py evaluate_agent [--provider] [--ids] [--category] [--output]
  [--markdown] [--resume] [--rescore] [--compare]`. `--resume` repite solo los casos con fallos
  de infraestructura; `--rescore` vuelve a puntuar sin llamar al modelo.
- `providers.base.extract_text` quita el razonamiento que algunos modelos dejan dentro de la
  respuesta (`…</think>`), en el chat y en la evaluación.
- `OLLAMA_REASONING` (vacío por defecto) permite desactivar el razonamiento de Ollama.
- El esquema de `consultar_ordenes_compra.estado` es un entero de 1 a 4 en lugar de un enum
  numérico, que Gemini rechazaba.

Pruebas en `apps/assistant/tests/test_evaluation.py` con `fake` y un modelo guionizado; ninguna
depende de una API real.

Resultado del modelo local (`qwen3:4b`, 34/41 casos correctos) en el documento de evaluación.

**No incluye** la corrida con el modelo remoto (no se realizó por la cuota gratuita de Gemini), la
evaluación automática en CI ni un juez LLM para criterios sin cifras.
