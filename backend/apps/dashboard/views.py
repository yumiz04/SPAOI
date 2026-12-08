"""Vista del dashboard: delega en el servicio y serializa el resumen."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.dashboard.serializers import DashboardSummarySerializer
from apps.dashboard.services import build_summary


class DashboardSummaryView(APIView):
    """KPIs consolidados y paneles de alertas, riesgo y órdenes pendientes."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses=DashboardSummarySerializer,
        description=(
            "Resumen del panel principal. Cada KPI y cada panel indican su `kind`: "
            "`historico` (dato registrado), `calculo` (agregado o evaluación del sistema) "
            "o `pronostico`. Los paneles muestran hasta 5 filas y su `total` completo. "
            "Sin evaluaciones de riesgo registradas, `high_risk.available` es false y el "
            "KPI de riesgo alto es null."
        ),
    )
    def get(self, request):
        summary = build_summary()
        context = {
            "products": summary.pop("products"),
            "locations": summary.pop("locations"),
        }
        return Response(DashboardSummarySerializer(summary, context=context).data)
