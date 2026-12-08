"""Formato único de errores de la API.

Todas las respuestas de error tienen la forma::

    {"error": {"code": "...", "message": "...", "details": ...}}

`details` conserva el detalle original de DRF (errores por campo, etc.) para
que el frontend pueda señalar el campo concreto sin interpretar mensajes.
"""

from __future__ import annotations

from typing import Any

from django.http import Http404
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

_DEFAULT_MESSAGES = {
    "validation_error": "Datos inválidos.",
    "not_authenticated": "Se requiere autenticación.",
    "authentication_failed": "No se pudo autenticar.",
    "permission_denied": "No tiene permiso para realizar esta acción.",
    "csrf_failed": "Falta el token CSRF o no es válido.",
    "not_found": "Recurso no encontrado.",
    "method_not_allowed": "Método no permitido.",
    "throttled": "Demasiadas solicitudes.",
    "parse_error": "El cuerpo de la solicitud no es válido.",
    "unsupported_media_type": "Tipo de contenido no soportado.",
    "agent_unavailable": "El asistente no está disponible en este momento.",
}


def _first_code(value: Any) -> str | None:
    """Devuelve el primer código de error de una estructura anidada de DRF."""
    if isinstance(value, dict):
        for item in value.values():
            code = _first_code(item)
            if code:
                return code
    elif isinstance(value, (list, tuple)):
        for item in value:
            code = _first_code(item)
            if code:
                return code
    elif isinstance(value, str):
        return value
    return None


def _code_for(exc: Exception) -> str:
    # DRF convierte Http404 en NotFound dentro de su handler, pero aquí se
    # recibe la excepción original de Django.
    if isinstance(exc, Http404):
        return "not_found"
    if isinstance(exc, exceptions.ValidationError):
        return "validation_error"
    if isinstance(exc, exceptions.NotAuthenticated):
        return "not_authenticated"
    if isinstance(exc, exceptions.AuthenticationFailed):
        return "authentication_failed"
    if isinstance(exc, exceptions.PermissionDenied):
        # SessionAuthentication convierte los fallos de CSRF en PermissionDenied.
        if str(exc.detail).startswith("CSRF Failed"):
            return "csrf_failed"
        return "permission_denied"
    if isinstance(exc, exceptions.NotFound):
        return "not_found"
    if isinstance(exc, exceptions.MethodNotAllowed):
        return "method_not_allowed"
    if isinstance(exc, exceptions.Throttled):
        return "throttled"
    if isinstance(exc, exceptions.ParseError):
        return "parse_error"
    if isinstance(exc, exceptions.UnsupportedMediaType):
        return "unsupported_media_type"
    if isinstance(exc, exceptions.APIException):
        return _first_code(exc.get_codes()) or "error"
    return "error"


def _first_text(value: Any) -> str | None:
    if isinstance(value, dict):
        for item in value.values():
            text = _first_text(item)
            if text:
                return text
    elif isinstance(value, (list, tuple)):
        for item in value:
            text = _first_text(item)
            if text:
                return text
    elif isinstance(value, str):
        return value
    return None


def _message_for(exc: Exception, code: str) -> str:
    if code in _DEFAULT_MESSAGES:
        return _DEFAULT_MESSAGES[code]
    detail = getattr(exc, "detail", None)
    text = _first_text(detail)
    if text:
        return text
    return "Ocurrió un error al procesar la solicitud."


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    response = drf_exception_handler(exc, context)
    if response is None:  # excepción no controlada: la maneja Django (500)
        return None

    code = _code_for(exc)
    response.data = {
        "error": {
            "code": code,
            "message": _message_for(exc, code),
            "details": response.data,
        }
    }
    return response
