"""Configuración común a todos los entornos.

Toda la configuración se toma de variables de entorno (12-factor); no hay
secretos en el repositorio. Ver `.env.example` y `docs/architecture/backend.md`.
"""

from __future__ import annotations

import os
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise ImproperlyConfigured(f"Falta la variable de entorno {name}.")
    return value


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_list(name: str, default: str = "") -> list[str]:
    raw = os.environ.get(name, default)
    return [item.strip() for item in raw.split(",") if item.strip()]


SECRET_KEY = env("DJANGO_SECRET_KEY", "insecure-dev-key-change-me")
DEBUG = env_bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.accounts",
    "apps.assistant",
    # AdventureWorks (solo lectura, managed=False).
    "apps.catalog",
    "apps.inventory",
    "apps.sales",
    "apps.purchasing",
    "apps.suppliers",
    # Extensiones propias en el esquema `app`.
    "apps.lots",
    "apps.alerts",
    "apps.risk",
    "apps.forecasting",
    "apps.documents",
    "apps.reasoning",
    "apps.dashboard",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Después de la autenticación para registrar el usuario de cada solicitud (H29).
    "apps.core.observability.RequestLogMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# dj-database-url lee las URL del entorno. Los valores por defecto coinciden
# con el desarrollo local de `.env.example` y nunca son válidos en producción.
#
# `default` escribe en el esquema `app`; `aw` lee los esquemas originales de
# AdventureWorks con el rol `aw_reader`. La opción de conexión refuerza el
# solo lectura incluso si la URL apuntara por error a un rol con escritura.
_DATABASE_URL = env(
    "DATABASE_URL",
    "postgresql://app_user:change_me@db:5432/inventory",
)
_AW_DATABASE_URL = env(
    "AW_DATABASE_URL",
    "postgresql://aw_reader:change_me@db:5432/inventory",
)
_aw_database = dj_database_url.parse(_AW_DATABASE_URL, conn_max_age=0)
_aw_options = _aw_database.setdefault("OPTIONS", {})
_aw_options["options"] = (
    f"{_aw_options.get('options', '')} -c default_transaction_read_only=on".strip()
)

DATABASES = {
    "default": dj_database_url.parse(_DATABASE_URL, conn_max_age=0),
    "aw": _aw_database,
}

# Impide que las tablas de AdventureWorks pasen por migraciones o por la
# conexión de escritura. Ver `apps/core/routers.py`.
DATABASE_ROUTERS = ["apps.core.routers.AdventureWorksRouter"]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

AUTH_USER_MODEL = "accounts.User"

LANGUAGE_CODE = "es"
# AdventureWorks almacena `timestamp without time zone` en UTC. Mantener UTC
# por defecto evita conversiones ambiguas; se puede cambiar con DJANGO_TIME_ZONE.
TIME_ZONE = env("DJANGO_TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Sesión y CSRF -------------------------------------------------------
# La cookie de sesión nunca es accesible desde JavaScript. La de CSRF sí debe
# serlo porque el frontend envía el token en la cabecera X-CSRFToken.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = False
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_TRUSTED_ORIGINS = env_list(
    "DJANGO_CSRF_TRUSTED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)
CSRF_FAILURE_VIEW = "apps.core.csrf.csrf_failure"

# --- Agente y proveedor LLM ---------------------------------------------
# `fake` es determinista y no consume cuota; es el valor por defecto para que
# el stack funcione sin claves. Los entornos reales eligen `gemini`, `ollama`
# u `openrouter` mediante LLM_PROVIDER. Ninguna clave sale del backend.
LLM_PROVIDER = env("LLM_PROVIDER", "fake").strip().lower()
LLM_TEMPERATURE = float(env("LLM_TEMPERATURE", "0"))
# Con `fake`, busca el mensaje en el catálogo con una herramienta (pruebas E2E, H29).
FAKE_LLM_TOOLS = env_bool("FAKE_LLM_TOOLS", default=False)
LLM_MAX_TOKENS = int(env("AGENT_MAX_TOKENS", "4000"))
# Límites del grafo del agente por mensaje (H26): llamadas al LLM, llamadas a
# herramientas, tokens consumidos (entrada + salida), tiempo y reintentos de
# fallos transitorios del proveedor.
AGENT_MAX_ITERATIONS = int(env("AGENT_MAX_ITERATIONS", "6"))
AGENT_MAX_TOOL_CALLS = int(env("AGENT_MAX_TOOL_CALLS", "8"))
AGENT_TOKEN_BUDGET = int(env("AGENT_TOKEN_BUDGET", "40000"))
AGENT_TIMEOUT_SECONDS = float(env("AGENT_TIMEOUT_SECONDS", "300"))
AGENT_LLM_RETRIES = int(env("AGENT_LLM_RETRIES", "1"))
# Escribe en el log los argumentos y el resultado estructurado de cada herramienta y la
# respuesta estructurada del agente (demostraciones y depuración). Desactivado por defecto.
AGENT_LOG_STRUCTURED = env_bool("AGENT_LOG_STRUCTURED", default=False)
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-3.8-flash")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
OPENROUTER_MODEL = env("OPENROUTER_MODEL", "openrouter/auto")
OPENROUTER_BASE_URL = env("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
OLLAMA_BASE_URL = env("OLLAMA_BASE_URL", "http://ollama:11434")
OLLAMA_MODEL = env("OLLAMA_MODEL", "qwen3:8b")
# Razonamiento previo de modelos como qwen3: vacío respeta el comportamiento del
# modelo; `false` lo desactiva (respuestas mucho más rápidas en hardware modesto).
_OLLAMA_REASONING = env("OLLAMA_REASONING", "").strip().lower()
OLLAMA_REASONING = None if not _OLLAMA_REASONING else _OLLAMA_REASONING in ("1", "true", "yes")

# --- Lotes y caducidad ---------------------------------------------------
# Días naturales de antelación con los que se considera que un lote caduca
# pronto. Se usa para el estado ``proximo`` de la API y para las alertas de
# caducidad; el comando `generate_expiry_alerts` puede sobreescribirlo con
# `--days`. No hay tabla de configuración: es un parámetro de despliegue.
EXPIRY_ALERT_DAYS = int(env("EXPIRY_ALERT_DAYS", "30"))
if EXPIRY_ALERT_DAYS < 0:
    raise ImproperlyConfigured("EXPIRY_ALERT_DAYS no puede ser negativo.")

# --- Documentos RAG (H19) -----------------------------------------------
# EMBEDDING_PROVIDER: `local` (vectores deterministas por hashing de términos,
# sin red ni claves; es el de las pruebas), `ollama` o `gemini`. Todos generan
# vectores de EMBEDDING_DIMENSIONS, que es la dimensión fija de la columna.
EMBEDDING_PROVIDER = env("EMBEDDING_PROVIDER", "local").strip().lower()
OLLAMA_EMBEDDING_MODEL = env("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
GEMINI_EMBEDDING_MODEL = env("GEMINI_EMBEDDING_MODEL", "gemini-embedding-001")
DOCUMENT_MAX_UPLOAD_MB = int(env("DOCUMENT_MAX_UPLOAD_MB", "5"))
# Similitud de coseno mínima (0–1) para que el retriever entregue un fragmento
# al agente (H20). Depende del proveedor: calíbrala al cambiar EMBEDDING_PROVIDER.
RAG_MIN_SIMILARITY = float(env("RAG_MIN_SIMILARITY", "0.12"))
if not 0 <= RAG_MIN_SIMILARITY < 1:
    raise ImproperlyConfigured("RAG_MIN_SIMILARITY debe estar entre 0 y 1.")
if DOCUMENT_MAX_UPLOAD_MB <= 0:
    raise ImproperlyConfigured("DOCUMENT_MAX_UPLOAD_MB debe ser mayor que cero.")

# --- Django REST Framework ----------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardPagination",
    "PAGE_SIZE": 20,
    "EXCEPTION_HANDLER": "apps.core.exceptions.api_exception_handler",
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "SPAOI API",
    "DESCRIPTION": "Sistema Inteligente de Gestión y Análisis de Inventarios.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    # Severidad compartida por el motor de reglas (`severidad`) y el dashboard (`severity`).
    "ENUM_NAME_OVERRIDES": {"SeveridadEnum": ["baja", "media", "alta", "critica"]},
}

# --- Logging -------------------------------------------------------------
# Sin datos sensibles: nivel, logger, mensaje y, por solicitud, método, ruta
# patrón, estado, duración e identificador (H29). LOG_FORMAT=json escribe una
# línea JSON por registro; `text` (por defecto) es legible en la consola.
LOG_FORMAT = env("LOG_FORMAT", "text").strip().lower()
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "apps.core.observability.RequestIdFilter"},
    },
    "formatters": {
        "console": {
            "format": "{levelname} {asctime} {name} [{request_id}] {message}",
            "style": "{",
        },
        "json": {"()": "apps.core.observability.JsonFormatter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json" if LOG_FORMAT == "json" else "console",
            "filters": ["request_id"],
        },
    },
    "root": {
        "handlers": ["console"],
        "level": env("DJANGO_LOG_LEVEL", "INFO"),
    },
}
