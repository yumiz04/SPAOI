"""Configuración de pruebas automáticas (pytest-django)."""

from .base import *  # noqa: F401,F403
from .base import DATABASES

DEBUG = False
SECRET_KEY = "test-only-secret-key"
ALLOWED_HOSTS = ["testserver", "localhost", "127.0.0.1"]

# Hashers rápidos: las pruebas no necesitan el coste de PBKDF2.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"

# Las pruebas comparten una única base: `aw` es un espejo de `default` para no
# crear dos bases de prueba. Los modelos de AdventureWorks son `managed=False`,
# así que no existen tablas que migrar en ese alias.
DATABASES["aw"] = {
    **DATABASES["default"],
    "TEST": {"MIRROR": "default"},
    "OPTIONS": {"options": "-c default_transaction_read_only=on"},
}

# Ninguna prueba automática llama a un proveedor real ni consume cuota.
LLM_PROVIDER = "fake"
GEMINI_API_KEY = ""
OPENROUTER_API_KEY = ""

# Embeddings deterministas y el umbral calibrado para ellos (H20): las pruebas no
# dependen del proveedor ni del umbral del `.env` local (p. ej. ollama con 0.66).
EMBEDDING_PROVIDER = "local"
RAG_MIN_SIMILARITY = 0.12
