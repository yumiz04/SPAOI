"""Respuesta JSON cuando falla la validación CSRF.

Django responde con HTML por defecto; el contrato de la API exige el mismo
envelope que el resto de errores.
"""

from __future__ import annotations

from django.http import HttpRequest, JsonResponse


def csrf_failure(request: HttpRequest, reason: str = "") -> JsonResponse:
    # `reason` se registra en logs pero no se devuelve: puede revelar detalles
    # internos de la comprobación.
    return JsonResponse(
        {
            "error": {
                "code": "csrf_failed",
                "message": "Falta el token CSRF o no es válido.",
                "details": None,
            }
        },
        status=403,
    )
