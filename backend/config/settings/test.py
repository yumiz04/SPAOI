"""Configuración de pruebas automáticas (pytest-django)."""

from .base import *  # noqa: F401,F403

DEBUG = False
SECRET_KEY = "test-only-secret-key"
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]

# Hashers rápidos: las pruebas no necesitan el coste de PBKDF2.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Ninguna prueba automática llama a un proveedor real ni consume cuota.
LLM_PROVIDER = "fake"
GEMINI_API_KEY = ""
OPENROUTER_API_KEY = ""
