"""Logs estructurados y medición de solicitudes (H29).

- ``JsonFormatter`` escribe cada registro como una línea JSON con campos fijos
  (``ts``, ``nivel``, ``logger``, ``mensaje``) y los campos extra declarados en
  ``EXTRA_FIELDS``. Se activa con ``LOG_FORMAT=json``.
- ``RequestIdFilter`` añade a todos los registros el identificador de la
  solicitud en curso, para correlacionar el log de la API con el de las
  herramientas del agente.
- ``RequestLogMiddleware`` registra una línea por solicitud con método, ruta
  *patrón* (``api/products/<int:product_id>/``, nunca la URL concreta ni la
  query string, que pueden llevar datos del usuario), estado y duración.

Ningún campo incluye cuerpos, cabeceras, cookies ni parámetros.
"""

from __future__ import annotations

import json
import logging
import re
import time
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime

request_id_var: ContextVar[str | None] = ContextVar("request_id", default=None)

REQUEST_ID_HEADER = "X-Request-ID"
# Un identificador entrante se acepta solo si es corto y sin caracteres raros.
_SAFE_REQUEST_ID = re.compile(r"^[A-Za-z0-9-]{8,64}$")

EXTRA_FIELDS = ("request_id", "metodo", "ruta", "estado", "duracion_ms", "usuario_id")

logger = logging.getLogger("apps.core.requests")


class RequestIdFilter(logging.Filter):
    """Añade ``request_id`` a cada registro (``None`` fuera de una solicitud)."""

    def filter(self, record: logging.LogRecord) -> bool:
        if not hasattr(record, "request_id"):
            record.request_id = request_id_var.get()
        return True


class JsonFormatter(logging.Formatter):
    """Una línea JSON por registro."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "nivel": record.levelname,
            "logger": record.name,
            "mensaje": record.getMessage(),
        }
        for name in EXTRA_FIELDS:
            value = getattr(record, name, None)
            if value is not None:
                payload[name] = value
        if record.exc_info:
            # Solo el tipo: la traza completa puede incluir datos de la solicitud.
            payload["excepcion"] = record.exc_info[0].__name__ if record.exc_info[0] else None
        return json.dumps(payload, ensure_ascii=False)


def _request_id(request) -> str:
    incoming = request.headers.get(REQUEST_ID_HEADER, "")
    return incoming if _SAFE_REQUEST_ID.match(incoming) else uuid.uuid4().hex


class RequestLogMiddleware:
    """Mide cada solicitud y la registra en una línea estructurada."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = _request_id(request)
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        try:
            response = self.get_response(request)
        finally:
            request_id_var.reset(token)
        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        match = getattr(request, "resolver_match", None)
        user = getattr(request, "user", None)
        logger.info(
            "Solicitud atendida.",
            extra={
                "request_id": request_id,
                "metodo": request.method,
                "ruta": match.route if match is not None else "(sin ruta)",
                "estado": response.status_code,
                "duracion_ms": duration_ms,
                "usuario_id": user.pk if user is not None and user.is_authenticated else None,
            },
        )
        response[REQUEST_ID_HEADER] = request_id
        return response
