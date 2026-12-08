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
