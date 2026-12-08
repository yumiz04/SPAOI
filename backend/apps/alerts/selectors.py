"""Selectores de alertas operativas (tabla ``app.app_alerta``)."""

from __future__ import annotations

from django.db.models import Case, Count, IntegerField, QuerySet, Value, When

from apps.alerts.models import Alerta

# De más a menos grave, para ordenar las alertas pendientes.
SEVERITY_RANK = Case(
    When(severidad=Alerta.Severidad.CRITICA, then=Value(0)),
    When(severidad=Alerta.Severidad.ALTA, then=Value(1)),
    When(severidad=Alerta.Severidad.MEDIA, then=Value(2)),
    default=Value(3),
    output_field=IntegerField(),
)


def pending_alerts(*, tipo: str | None = None) -> QuerySet[Alerta]:
    """Alertas pendientes, de la más grave a la menos y las más recientes primero."""
    queryset = Alerta.objects.filter(estado=Alerta.Estado.PENDIENTE)
    if tipo is not None:
        queryset = queryset.filter(tipo=tipo)
    return queryset.annotate(severity_rank=SEVERITY_RANK).order_by(
        "severity_rank", "-created_at", "-id"
    )


def pending_alert_counts(*, tipo: str | None = None) -> dict[str, int]:
    """Número de alertas pendientes por severidad (las cuatro siempre presentes)."""
    queryset = Alerta.objects.filter(estado=Alerta.Estado.PENDIENTE)
    if tipo is not None:
        queryset = queryset.filter(tipo=tipo)
    counts = dict.fromkeys(Alerta.Severidad.values, 0)
    for row in queryset.values("severidad").annotate(total=Count("id")):
        counts[row["severidad"]] = row["total"]
    return counts
