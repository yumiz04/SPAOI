"""Excepciones del módulo del agente."""

from rest_framework import status
from rest_framework.exceptions import APIException


class ProviderConfigurationError(Exception):
    """El proveedor LLM seleccionado no está configurado correctamente.

    Es un error interno: la vista nunca expone su detalle al usuario. El
    servicio lo traduce a :class:`AgentUnavailable`.
    """


class AgentUnavailable(APIException):
    """El agente no pudo obtener una respuesta del proveedor LLM."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "El asistente no está disponible en este momento."
    default_code = "agent_unavailable"
