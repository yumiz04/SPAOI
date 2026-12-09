# SPAOI — Sistema Inteligente de Gestión y Análisis de Inventarios

Proyecto académico del Equipo Astro. La base de datos y los servicios de negocio son la
fuente de verdad; la IA interpreta, coordina y explica. El LLM nunca inventa datos ni
ejecuta decisiones operativas.

## Estado

H01 completada: repositorio limpio, estructura base y estrategia de ramas. H02 completada:
`compose.yaml` levanta PostgreSQL 16 + pgvector y el perfil opcional de Ollama. H04 completada:
AdventureWorks se restaura al crear el volumen, con diccionario de datos y once consultas de
referencia. H06 completada: backend Django 5.2 + DRF con autenticación por sesión, CSRF, roles
y documentación OpenAPI. H07 completada: SPA React + Vite + TypeScript con login, rutas
protegidas, layout principal y servicio `frontend` en Compose. H15 completada: agente
conversacional mínimo con proveedor LLM intercambiable (`LLM_PROVIDER`), prompt de reglas y
`POST /api/agent/chat/`; las pruebas usan el proveedor `fake`. H05 y H08–H11 completadas:
modelos de AdventureWorks de solo lectura y API operativa de catálogo, existencias,
movimientos, ventas, compras, proveedores y lotes con caducidades y alertas. H12 completada:
vistas web de productos (tabla paginada con búsqueda y filtros, detalle con existencias por
ubicación en barras) e inventario por ubicación. H13 completada: vistas web de movimientos,
ventas con gráfica de tendencia mensual, compras, proveedores y lotes con la caducidad
próxima resaltada. H17 completada: el agente consulta datos reales con siete herramientas
de solo lectura sobre los selectores de dominio, con argumentos validados por Pydantic. El prototipo
anterior queda archivado en el tag `legacy-v0`.

## Stack

| Área | Tecnología |
|---|---|
| Backend | Python 3.12, Django 5.2 + Django REST Framework, sesión de Django + CSRF |
| Frontend | React + Vite + TypeScript, Material UI, React Router, TanStack Query |
| Base de datos | PostgreSQL 16 + pgvector; AdventureWorks como fuente operativa de solo lectura |
| Agente | LangChain + LangGraph, un solo agente con herramientas en `backend/apps/assistant` |
| IA adicional | Lógica difusa (`scikit-fuzzy`) para riesgo; Naive Bayes para intención; reglas de negocio |
| Pruebas | pytest + pytest-django, Vitest + React Testing Library, Playwright |
| Entorno | Docker Compose (`compose.yaml`) |

## Estructura

```
backend/   config/ (settings base|dev|test|prod) · apps/ · requirements/
frontend/  src/{app,components,features,pages,services,hooks}
database/  adventureworks/ · scripts/ · documentation/
e2e/       pruebas Playwright
docs/      architecture/adr · api · database · ai-evaluation · user-guide · backlog
```

Cada app de Django sigue `models.py` → `selectors.py` / `services.py` → `serializers.py` →
`views.py` → `urls.py` → `tests/`. Las vistas no contienen lógica de negocio y las
herramientas del agente llaman a `selectors`/`services`, nunca al ORM ni a SQL.

## Documentación

- [Guía para levantar el proyecto desde cero](docs/user-guide/instalacion_desde_cero.md)
- [Guía de desarrollo](docs/GUIA_DESARROLLO.md)
- [Especificación funcional](docs/Especificacion_Sistema_Inteligente_Inventarios.md)
- [Contrato de la API](docs/api/contrato_api.md)
- [Arquitectura del backend](docs/architecture/backend.md)
- [Arquitectura del frontend](docs/architecture/frontend.md)
- [Diccionario de datos de AdventureWorks](docs/database/diccionario_datos.md)
- [Consultas de referencia de los 11 casos de uso](database/scripts/referencia/README.md)
- [Backlog del equipo](docs/backlog/BACKLOG.md)
- [Decisiones de arquitectura (ADR)](docs/architecture/adr/)
- Reglas obligatorias del proyecto: [AGENTS.md](AGENTS.md)

## Puesta en marcha

> **¿Primera vez?** Sigue la [guía para levantar el proyecto desde cero](docs/user-guide/instalacion_desde_cero.md):
> requisitos, `.env` según el LLM que vayas a usar (sin LLM, OpenRouter u Ollama), usuario
> administrador, datos de demostración, verificación y problemas frecuentes. Resumen:
>
> ```powershell
> git clone https://github.com/yumiz04/SPAOI.git; cd SPAOI
> Copy-Item .env.example .env                                   # elige el LLM en .env
> docker compose up -d --build                                  # db + backend + frontend
> docker compose exec backend python manage.py createsuperuser  # y asígnale el rol administrador
> docker compose exec backend python manage.py seed_lots
> docker compose exec backend python manage.py evaluate_stockout_risk
> docker compose exec backend python manage.py generate_forecasts
> docker compose exec backend python manage.py load_base_documents
> ```
>
> La aplicación queda en <http://localhost:5173>.

Requisitos: Docker con Compose v2. Copia `.env.example` a `.env` y ajusta tus valores
locales; `.env` está ignorado por Git.

```bash
cp .env.example .env        # PowerShell: Copy-Item .env.example .env
docker compose up -d --build db backend frontend
docker compose ps
docker compose exec db psql -U app_user -d inventory -c "\dx"
docker compose exec db psql -U app_user -d inventory -c "SELECT count(*) FROM sales.salesorderheader;"
docker compose down         # conserva el volumen; `docker compose down -v` borra los datos
```

| Servicio | Puerto host | Estado |
|---|---|---|
| `db` | 5432 (`DB_PORT`) | PostgreSQL 16 + pgvector, AdventureWorks restaurada, `aw_reader` de solo lectura |
| `backend` | 8000 (`BACKEND_PORT`) | H06 + H15, Django 5.2 + DRF, sesión + CSRF y agente mínimo |
| `frontend` | 5173 (`FRONTEND_PORT`) | H07, SPA React + Vite con login y rutas protegidas |
| `ollama` | 11434 | H02, perfil `ollama` |

La SPA queda en <http://localhost:5173> y reenvía `/api` al backend; la sesión y el CSRF son
del mismo origen.

Al inicializar el volumen, `database/scripts/init/` crea la extensión `vector`, restaura
AdventureWorks desde `database/adventureworks/adventureworks.dump` y crea el usuario
`aw_reader`. La restauración tarda unos segundos; si la consulta de recuento devuelve
`31465`, la base está lista. Para recargar los datos: `docker compose down -v` y de nuevo
`docker compose up -d db`.

AdventureWorks se consulta con `aw_reader` (solo `SELECT`); `app_user` es el usuario de la
aplicación y de las migraciones de Django. Las credenciales de desarrollo por defecto
(`change_me`) sirven sólo en local y se cambian en `.env`.

### Backend

El contenedor `backend` aplica las migraciones y crea los roles (`administrador`,
`encargado`, `analista`) al arrancar. Para entrar al admin y probar el login:

```bash
docker compose exec backend python manage.py createsuperuser
docker compose exec backend python manage.py setup_roles   # idempotente
docker compose exec backend python manage.py seed_lots     # lotes y alertas de demo
docker compose exec backend python manage.py generate_expiry_alerts  # opcional --days N
docker compose exec backend pytest
docker compose exec backend ruff check . && docker compose exec backend ruff format --check .
```

- API: <http://localhost:8000/api/> · Swagger: <http://localhost:8000/api/docs/> · esquema:
  <http://localhost:8000/api/schema/> · admin: <http://localhost:8000/admin/>.
- Autenticación: `GET /api/auth/csrf/`, `POST /api/auth/login/`, `POST /api/auth/logout/`,
  `GET /api/auth/me/`. Cookies de sesión `HttpOnly` + token CSRF en `X-CSRFToken`; nada en
  `localStorage`. Contrato completo en [docs/api/contrato_api.md](docs/api/contrato_api.md).
- Consultas operativas (solo lectura de AdventureWorks): `/api/products/`, `/api/categories/`,
  `/api/inventory/`, `/api/locations/`, `/api/movements/`, `/api/sales/`, `/api/sales/trend/`, `/api/purchase-orders/` y
  `/api/suppliers/`.
- Lotes: `GET /api/lots/` para cualquier usuario con sesión; `POST`, `PUT`, `PATCH` y
  `DELETE` exigen el rol `administrador` y token CSRF. `expires_at` es opcional y nunca se
  infiere. El umbral de caducidad próxima es `EXPIRY_ALERT_DAYS` (por defecto 30) y las
  alertas se generan con `generate_expiry_alerts`.
- Agente: `POST /api/agent/chat/` requiere sesión y CSRF. `LLM_PROVIDER` elige
  `gemini`, `ollama`, `openrouter` o `fake`; por defecto `fake`, que responde sin claves ni
  cuota. Con un proveedor real el agente usa las herramientas de consulta (H17). Cada respuesta
  se registra (H18): `GET /api/agent/conversations/` y `/{id}/` devuelven el historial del
  usuario y el admin de Django (`/admin/assistant/`) muestra la auditoría de llamadas a
  herramientas.
- Documentos RAG (H19): el rol `administrador` carga `.txt`, `.md` o `.pdf` en
  `/admin/documents` (API `/api/documents/`); se extrae el texto, se fragmenta y se indexa en
  pgvector con `EMBEDDING_PROVIDER` (`local` por defecto, `ollama` o `gemini`). Tras cambiar de
  proveedor, reindexa los documentos desde la misma pantalla.
- Respuestas documentales (H20): el agente consulta las políticas con
  `buscar_politicas_inventario` y cita documento, versión y fragmento. Carga los documentos
  base (políticas, caducidad e indicadores) con:

  ```bash
  docker compose exec backend python manage.py load_base_documents
  ```
- Dashboard (H14): `/dashboard` muestra los KPIs consolidados de `GET /api/dashboard/summary/`,
  las alertas de caducidad pendientes, los productos en riesgo alto y las órdenes de compra
  pendientes. Cada valor indica si es Histórico, Cálculo o Pronóstico.
- Motor de reglas (H21): `GET /api/rules/` lista las reglas (lote vencido, existencia bajo
  mínimo y orden de compra atrasada) y `GET /api/rules/findings/` devuelve sus hallazgos por
  severidad; `fecha_referencia` fija el corte (los datos son de 2011–2014). El agente usa el
  mismo motor con `evaluar_reglas_negocio`. Detalle en `docs/architecture/reglas_negocio.md`.
- Intención bayesiana (H22): un clasificador Naive Bayes estima si la consulta es de
  existencias, ventas, compras, riesgo o documental y se lo pasa al agente como pista para
  elegir herramientas (nunca como dato). Compáralo con la regla base con:

  ```bash
  docker compose exec backend python manage.py evaluate_intent_classifier --terms 8
  ```
- Riesgo de desabasto (H23): un motor de lógica difusa combina cobertura, tiempo de entrega y
  variabilidad de la demanda en un riesgo 0–100 (bajo, medio o alto) explicado con sus
  variables y reglas activadas. `POST /api/risks/evaluate/` (administrador o encargado) lo
  calcula y guarda, `GET /api/risks/` lista la última evaluación y el agente lo consulta con
  `evaluar_riesgo_desabasto`. Tras actualizar, reconstruye la imagen (dependencia
  `scikit-fuzzy`) y evalúa con:

  ```bash
  docker compose exec backend python manage.py evaluate_stockout_risk   # --dry-run para no guardar
  ```

  Detalle en `docs/ai-evaluation/riesgo_difuso.md`.
- Pronóstico de demanda (H24): promedio móvil mensual (3 meses por defecto) y pronóstico
  ingenuo por producto, evaluados con MAE, RMSE y WAPE en meses reservados. `GET
  /api/forecasts/` lista los pronósticos guardados y el agente los calcula con
  `consultar_pronostico`. Son estimaciones exploratorias:

  ```bash
  docker compose exec backend python manage.py generate_forecasts   # --window, --horizon, --method, --dry-run
  docker compose exec backend python manage.py evaluate_forecasts   # compara métodos
  ```

  Detalle en `docs/ai-evaluation/pronostico_demanda.md`.
- Agente orquestado con LangGraph (H26): grafo de estados con nodos interpretar, planificar,
  ejecutar herramienta, validar y responder; límites por mensaje de iteraciones, herramientas,
  tokens y tiempo (`AGENT_*` en `.env.example`) y reintentos de fallos transitorios. Diagrama en
  `docs/architecture/agente_langgraph.md`.
- Pruebas E2E, seguridad y observabilidad (H29): flujo Playwright de 10 pasos (§14.4), pruebas
  de seguridad de la §14.5 sobre todas las rutas de la API, logs estructurados
  (`LOG_FORMAT=json`, cabecera `X-Request-ID`) y medición p95 sin LLM:

  ```bash
  LLM_PROVIDER=fake FAKE_LLM_TOOLS=true docker compose up -d
  cd e2e && npm install && npm run install-browser && npm test
  npm run test:llm               # opcional, ya dentro de e2e/: 2 mensajes con el LLM real de .env (gasta cuota)
  docker compose exec backend python manage.py measure_performance --repeticiones 30
  ```

  Detalle en `docs/architecture/pruebas_e2e_seguridad.md`.
- Evaluación del agente (H28): un dataset versionado de 41 preguntas por función mide la
  selección de herramienta, los argumentos, la fundamentación, la abstención y la ejecución
  (§13.2) y permite comparar proveedores. Resultado medido con el modelo local `qwen3:4b`:
  34/41 casos correctos; la corrida remota no se realizó por la cuota gratuita de Gemini:

  ```bash
  docker compose exec backend python manage.py evaluate_agent --provider ollama --output apps/assistant/evaluation/resultados/ollama.json
  docker compose exec backend python manage.py evaluate_agent --compare <resultado1.json> <resultado2.json>
  ```

  Detalle en `docs/ai-evaluation/evaluacion_agente.md`.
- Vistas de riesgo y pronóstico (H25):
  - `/risks` lista las evaluaciones con su nivel, filtros y un panel que explica variables,
    pertenencias, reglas activadas y datos faltantes.
  - `/forecasts` grafica las ventas mensuales junto a la demanda estimada, marcada como
    pronóstico.
  - El administrador ajusta los umbrales del riesgo en `/admin/risk-parameters`
    (`GET`/`PUT /api/risks/config/`).

### Frontend

La SPA usa el cliente HTTP `src/services/apiClient.ts` (cookies de sesión y `X-CSRFToken`) y
protege las rutas: sin sesión redirige a `/login` y, tras autenticarse, vuelve al destino
pedido. El menú lateral y el usuario actual están en el layout principal.

```bash
cd frontend
npm ci
npm run dev        # http://localhost:5173; proxy /api → VITE_API_PROXY_TARGET
npm run lint && npm run typecheck && npm test && npm run build
```

Con el stack en Compose la SPA se sirve en <http://localhost:5173>; el contenedor usa
`http://backend:8000` como destino del proxy. Detalle en
[docs/architecture/frontend.md](docs/architecture/frontend.md).

LLM local (opcional):

```bash
docker compose --profile ollama up -d
```

Descarga `OLLAMA_MODEL` (por defecto `qwen3:8b`) en el volumen `ollama_models`; solo la
primera vez. `docker compose up --build` levanta el stack completo (`db`, `backend` y
`frontend`).

## Ramas y commits

`main` y `develop`; una rama por subtarea `feature/SCRUM-<n>-descripcion-corta`; commits en
español con Conventional Commits y clave de Jira (`feat(inventory): SCRUM-12 ...`); PR a
`develop` con una revisión. Detalle en
[ADR 0002](docs/architecture/adr/0002-estrategia-de-ramas.md).

## Despliegue: pendiente de definir por Amado

El entorno productivo y el proveedor de despliegue están **pendientes** de la decisión de
Amado (H30). Hasta que exista el ADR correspondiente no se crean configuraciones de ningún
proveedor cloud: todo debe funcionar con `docker compose up` y configurarse por variables de
entorno (12-factor).
