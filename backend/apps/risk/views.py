"""Vistas del riesgo de desabasto: validan parámetros y delegan en el servicio."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import HasRole
from apps.accounts.roles import ADMINISTRADOR, ENCARGADO
from apps.catalog.selectors import products_by_ids
from apps.inventory.selectors import locations_by_ids
from apps.risk.selectors import list_latest_evaluations
from apps.risk.serializers import (
    RiskEvaluateRequestSerializer,
    RiskEvaluateResponseSerializer,
    RiskEvaluationSerializer,
    RiskQuerySerializer,
)
from apps.risk.services import evaluate_risk


class RiskListView(generics.ListAPIView):
    """Última evaluación guardada de cada producto y ubicación."""

    serializer_class = RiskEvaluationSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[RiskQuerySerializer],
        description=(
            "Evaluaciones de riesgo de desabasto guardadas: la más reciente de cada par "
            "producto–ubicación, del mayor al menor puntaje. Son cálculos del motor "
            "difuso con su explicación (variables, pertenencias, reglas activadas y datos "
            "faltantes)."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = RiskQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_latest_evaluations(**params.validated_data)

    def paginate_queryset(self, queryset):
        page = super().paginate_queryset(queryset)
        rows = page if page is not None else list(queryset)
        self._products = products_by_ids({row.product_id for row in rows})
        self._locations = locations_by_ids({row.location_id for row in rows})
        return page

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["products"] = getattr(self, "_products", {})
        context["locations"] = getattr(self, "_locations", {})
        return context


class RiskEvaluateView(APIView):
    """Calcula (y por defecto guarda) el riesgo de desabasto."""

    permission_classes = [IsAuthenticated, HasRole]
    allowed_roles = (ADMINISTRADOR, ENCARGADO)

    @extend_schema(
        request=RiskEvaluateRequestSerializer,
        responses=RiskEvaluateResponseSerializer,
        description=(
            "Evalúa con lógica difusa las filas de inventario que cumplen los filtros (todas "
            "si no se indica producto ni ubicación). `reference_date` es por defecto el "
            "último día con ventas. Con `persist=true` guarda las evaluaciones en "
            "`app_evaluacion_riesgo`. Requiere rol administrador o encargado y token CSRF."
        ),
    )
    def post(self, request):
        params = RiskEvaluateRequestSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        data = dict(params.validated_data)
        limit = data.pop("limit")
        report = evaluate_risk(**data)
        body = RiskEvaluateResponseSerializer(report, context={"limit": limit}).data
        return Response(body, status=status.HTTP_201_CREATED if report.persistido else 200)
