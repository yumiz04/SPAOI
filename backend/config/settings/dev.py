"""Configuración de desarrollo local (por defecto en `manage.py`)."""

from .base import *  # noqa: F401,F403
from .base import env_bool, env_list

DEBUG = env_bool("DJANGO_DEBUG", default=True)

ALLOWED_HOSTS = sorted(
    {
        *env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1"),
        "localhost",
        "127.0.0.1",
    }
)

# Cookies sin `Secure` para trabajar por HTTP en local. En producción se
# activan desde `prod.py`.
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False

EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend"
