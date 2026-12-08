"""Configuración de producción.

El entorno de despliegue está pendiente (H30). Este módulo sólo aplica
endurecimiento estándar y exige configuración explícita por variables de
entorno; no incluye configuración de ningún proveedor cloud.
"""

from django.core.exceptions import ImproperlyConfigured

from .base import *  # noqa: F401,F403
from .base import SECRET_KEY, env, env_list

DEBUG = False

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")
if not ALLOWED_HOSTS:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS es obligatoria en producción.")

if SECRET_KEY == "insecure-dev-key-change-me":
    raise ImproperlyConfigured("DJANGO_SECRET_KEY debe definirse en producción.")

SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_HSTS_SECONDS = int(env("DJANGO_HSTS_SECONDS", "0"))
