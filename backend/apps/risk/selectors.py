"""Selectores de evaluaciones de riesgo (tabla ``app.app_evaluacion_riesgo``)."""

from __future__ import annotations

from django.db.models import QuerySet

from apps.risk.models import EvaluacionRiesgo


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
