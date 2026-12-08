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
│   ├── core/        # formato de errores, CSRF, paginación
│   ├── accounts/    # User, roles, login/logout/me, setup_roles
│   └── ...          # catalog, inventory, ... (H05 en adelante)
├── requirements/{base,dev}.txt
├── pyproject.toml   # ruff y pytest
├── Dockerfile · .dockerignore · entrypoint.sh
```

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
| `DATABASE_URL` | Conexión PostgreSQL (app) | `postgresql://app_user:change_me@db:5432/inventory` |
| `LLM_PROVIDER` | Proveedor del agente: `gemini`, `ollama`, `openrouter` o `fake` | `fake` |
| `GEMINI_API_KEY` · `GEMINI_MODEL` | Credencial y modelo de Gemini | vacío · `gemini-3.8-flash` |
| `OPENROUTER_API_KEY` · `OPENROUTER_MODEL` | Credencial y modelo de OpenRouter | vacío · `openrouter/auto` |
| `OLLAMA_BASE_URL` · `OLLAMA_MODEL` | Servidor y modelo local | `http://ollama:11434` · `qwen3:8b` |
| `AGENT_MAX_TOKENS` | Límite de tokens de salida | `4000` |

`config/settings/prod.py` exige `DJANGO_SECRET_KEY` y `DJANGO_ALLOWED_HOSTS`, activa
cookies `Secure` y HSTS opcional. El proveedor de despliegue está pendiente (H30); no se
añade configuración de ningún cloud.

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
├── services.py       # AgentService: prompt + proveedor + ChatResult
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
  vacíos y `conversation_id` no recupera historial. H17 añade herramientas y H18 la
  auditoría (`app_conversacion`, `app_mensaje`, `app_evento_agente`).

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
variable de entorno del contenedor no lo sobrescriba. Nunca se depende de una API LLM real.

## Alcance de H06

Incluye proyecto Django/DRF, sesión + CSRF, roles y pruebas. **No incluye** los modelos de
AdventureWorks ni el usuario `aw_reader` (H05), el frontend (H07) ni despliegue (H30).

## Alcance de H15

Incluye la interfaz `LLMProvider` y sus adaptadores, la app `assistant` con LangChain y el
prompt de reglas, y `POST /api/agent/chat/` con pruebas usando `LLM_PROVIDER=fake`.
**No incluye** herramientas de consulta (H17), persistencia/auditoría de conversaciones
(H18), LangGraph (H26), la interfaz de chat (H16) ni despliegue (H30).
