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
from apps.risk.fuzzy import COVERAGE_MAX, CV_MAX, Thresholds
from apps.risk.selectors import (
    active_configuration,
    configuration_history,
    list_latest_evaluations,
)
from apps.risk.serializers import (
    RiskEvaluateRequestSerializer,
    RiskEvaluateResponseSerializer,
    RiskEvaluationSerializer,
    RiskQuerySerializer,
    RiskThresholdsResponseSerializer,
    RiskThresholdsUpdateSerializer,
)
from apps.risk.services import active_thresholds, evaluate_risk, update_thresholds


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


def _thresholds_body() -> dict:
    active = active_configuration()
    payload = {
        "source": "configuracion" if active else "predeterminado",
        "thresholds": active_thresholds(),
        "active": active,
        "defaults": Thresholds(),
        "limits": {"coverage_max_days": COVERAGE_MAX, "variability_max": CV_MAX},
        "history": configuration_history(),
    }
    return RiskThresholdsResponseSerializer(payload).data


class RiskThresholdsView(APIView):
    """Umbrales del motor difuso: cualquier rol los consulta, solo administración los cambia."""

    allowed_roles = (ADMINISTRADOR,)

    def get_permissions(self):
        if self.request.method == "GET":
            return [IsAuthenticated()]
        return [IsAuthenticated(), HasRole()]

    @extend_schema(
        responses=RiskThresholdsResponseSerializer,
        description=(
            "Umbrales vigentes del riesgo de desabasto (configuración activa o, si no hay, "
            "los predeterminados), límites admitidos y las últimas 10 configuraciones."
        ),
    )
    def get(self, request):
        return Response(_thresholds_body())

    @extend_schema(
        request=RiskThresholdsUpdateSerializer,
        responses=RiskThresholdsResponseSerializer,
        description=(
            "Activa una nueva configuración de umbrales y deja la anterior inactiva en el "
            "historial. No recalcula las evaluaciones guardadas: se aplica en la próxima "
            "evaluación. Requiere rol administrador y token CSRF."
        ),
    )
    def put(self, request):
        params = RiskThresholdsUpdateSerializer(data=request.data)
        params.is_valid(raise_exception=True)
        data = params.validated_data
        update_thresholds(
            cobertura_critica=data["coverage_critical_days"],
            cobertura_baja=data["coverage_low_days"],
            variabilidad_alta=data["high_variability"],
        )
        return Response(_thresholds_body())
