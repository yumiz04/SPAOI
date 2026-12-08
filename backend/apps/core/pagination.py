"""Paginación estándar de la API.

`page_size` se limita a 100 (AGENTS.md §3.3) y una página inválida responde
400 en lugar del 404 que DRF usa por defecto, para que el contrato sea
uniforme con el resto de parámetros inválidos.
"""

from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.pagination import PageNumberPagination


class StandardPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100

    def paginate_queryset(self, queryset, request, view=None):
        try:
            return super().paginate_queryset(queryset, request, view)
        except NotFound as exc:
            raise ValidationError({"page": ["El número de página no es válido."]}) from exc
