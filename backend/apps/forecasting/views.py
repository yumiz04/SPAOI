"""Vistas del pronóstico de demanda: validan parámetros y delegan en selectores."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.catalog.selectors import products_by_ids
from apps.forecasting.selectors import list_latest_forecasts
from apps.forecasting.serializers import ForecastQuerySerializer, ForecastSerializer


class ForecastListView(generics.ListAPIView):
    """Pronóstico más reciente de cada producto, método y ventana."""

    serializer_class = ForecastSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[ForecastQuerySerializer],
        description=(
            "Pronósticos de demanda guardados (estimaciones, no datos históricos): el más "
            "reciente de cada producto, método y ventana, de mayor a menor demanda estimada. "
            "Incluyen los meses usados, el historial mensual, la evaluación con meses "
            "reservados frente al pronóstico ingenuo y las notas del cálculo. Se generan con "
            "`python manage.py generate_forecasts`."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = ForecastQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_latest_forecasts(**params.validated_data)

    def paginate_queryset(self, queryset):
        page = super().paginate_queryset(queryset)
        rows = page if page is not None else list(queryset)
        self._products = products_by_ids({row.product_id for row in rows})
        return page

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["products"] = getattr(self, "_products", {})
        return context
