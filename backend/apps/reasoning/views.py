"""Vistas del motor de reglas: validan parámetros y delegan en el servicio."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.reasoning.serializers import (
    FindingPageSerializer,
    FindingQuerySerializer,
    FindingSerializer,
    RuleSerializer,
)
from apps.reasoning.services import evaluate_rules, list_rules


class RuleListView(generics.ListAPIView):
    """Catálogo de reglas de negocio documentadas."""

    serializer_class = RuleSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    @extend_schema(description="Reglas disponibles en el motor, con su criterio de severidad.")
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return list_rules()


class FindingListView(generics.ListAPIView):
    """Hallazgos de las reglas a una fecha de referencia (cálculo, solo lectura)."""

    serializer_class = FindingSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[FindingQuerySerializer],
        responses=FindingPageSerializer,
        description=(
            "Evalúa las reglas de negocio y devuelve sus hallazgos de más a menos "
            "graves. Son cálculos sobre datos históricos: no modifican existencias, "
            "lotes ni órdenes. Con `location_id` solo se evalúan las reglas que "
            "pueden acotarse por ubicación y `notas` indica las omitidas."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        if getattr(self, "swagger_fake_view", False):
            # drf-spectacular genera el esquema sin evaluar las reglas.
            return []
        params = FindingQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        data = dict(params.validated_data)
        regla = data.pop("regla", None)
        self.report = evaluate_rules(reglas=[regla] if regla else None, **data)
        return self.report.hallazgos

    def get_paginated_response(self, data):
        response = super().get_paginated_response(data)
        report = self.report
        response.data = {
            "count": response.data["count"],
            "next": response.data["next"],
            "previous": response.data["previous"],
            "fecha_referencia": report.fecha_referencia.isoformat(),
            "resumen": report.resumen,
            "notas": report.notas,
            "results": response.data["results"],
        }
        return response
