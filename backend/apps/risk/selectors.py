"""Selectores de evaluaciones de riesgo (tabla ``app.app_evaluacion_riesgo``)."""

from __future__ import annotations

from django.db.models import QuerySet

from apps.risk.models import ConfiguracionRiesgo, EvaluacionRiesgo


def latest_evaluations() -> QuerySet[EvaluacionRiesgo]:
    """Última evaluación de cada par producto–ubicación."""
    latest_ids = (
        EvaluacionRiesgo.objects.order_by("product_id", "location_id", "-fecha", "-id")
        .distinct("product_id", "location_id")
        .values("id")
    )
    return EvaluacionRiesgo.objects.filter(id__in=latest_ids)


def latest_high_risk() -> QuerySet[EvaluacionRiesgo]:
    """Pares producto–ubicación cuya evaluación más reciente es de riesgo alto."""
    return (
        latest_evaluations()
        .filter(nivel=EvaluacionRiesgo.Nivel.ALTO)
        .order_by("-score", "product_id", "location_id")
    )


def has_evaluations() -> bool:
    return EvaluacionRiesgo.objects.exists()


def list_latest_evaluations(
    *,
    level: str | None = None,
    product_id: int | None = None,
    location_id: int | None = None,
) -> QuerySet[EvaluacionRiesgo]:
    """Última evaluación de cada par, del mayor al menor puntaje."""
    queryset = latest_evaluations()
    if level is not None:
        queryset = queryset.filter(nivel=level)
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    if location_id is not None:
        queryset = queryset.filter(location_id=location_id)
    return queryset.order_by("-score", "product_id", "location_id")


def active_configuration() -> ConfiguracionRiesgo | None:
    return ConfiguracionRiesgo.objects.filter(activo=True).first()


def configuration_history(limit: int = 10) -> list[ConfiguracionRiesgo]:
    """Últimas configuraciones de umbrales, de la más reciente a la más antigua."""
    return list(ConfiguracionRiesgo.objects.order_by("-created_at", "-id")[:limit])
