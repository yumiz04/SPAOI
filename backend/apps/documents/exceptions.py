"""Excepciones de la indexación de documentos."""

from rest_framework import status
from rest_framework.exceptions import APIException


class IndexingUnavailable(APIException):
    """El proveedor de embeddings falló; el documento conserva su indexación previa."""

    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = (
        "No se pudo reindexar: el proveedor de embeddings no está disponible. "
        "El documento conserva su indexación anterior."
    )
    default_code = "indexing_unavailable"
