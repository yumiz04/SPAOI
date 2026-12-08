"""Selectores de pronósticos guardados (tabla ``app.app_pronostico``)."""

from __future__ import annotations

from django.db.models import QuerySet

from apps.forecasting.models import Pronostico


def list_latest_forecasts(
    *, product_id: int | None = None, method: str | None = None
) -> QuerySet[Pronostico]:
    """Pronóstico más reciente de cada producto, método y ventana."""
    latest_ids = (
        Pronostico.objects.order_by("product_id", "metodo", "ventana", "-fecha_generacion", "-id")
        .distinct("product_id", "metodo", "ventana")
        .values("id")
    )
    queryset = Pronostico.objects.filter(id__in=latest_ids)
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    if method is not None:
        queryset = queryset.filter(metodo=method)
    return queryset.order_by("-demanda_estimada", "product_id", "metodo", "ventana")
