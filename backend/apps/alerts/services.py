"""Generación de alertas de caducidad a partir de los lotes registrados.

La alerta es un aviso para revisión humana: nunca descuenta existencias ni
cambia la cantidad del lote. Se mantiene **una alerta pendiente por producto y
ubicación**; si hay varios lotes próximos a caducar en el mismo par, la alerta
describe el más urgente e indica cuántos lotes están afectados.

Las alertas resueltas o revisadas no se reabren ni se modifican. Si el lote
sigue registrado como próximo a caducar, la siguiente ejecución crea una alerta
pendiente nueva: cerrar una alerta no equivale a dar de baja el lote.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone

from apps.alerts.models import Alerta
from apps.lots.models import Lote
from apps.lots.services import days_to_expiry, expiry_threshold_days


@dataclass(frozen=True)
class ExpiryAlertResult:
    """Resumen de una ejecución de ``generate_expiry_alerts``."""

    threshold_days: int
    lots_evaluated: int
    created: int
    updated: int
    unchanged: int

    @property
    def total(self) -> int:
        return self.created + self.updated + self.unchanged


def severity_for_days(days: int, threshold_days: int) -> str:
    """Severidad de la alerta según los días que faltan para caducar.

    ``critica`` si ya caducó o caduca hoy, ``alta`` en el primer tercio del
    umbral y ``media`` en el resto. La escala es determinista y explicable.
    """
    if days <= 0:
        return Alerta.Severidad.CRITICA
    if days <= max(1, threshold_days // 3):
        return Alerta.Severidad.ALTA
    return Alerta.Severidad.MEDIA


def expiry_message(lote: Lote, affected_lots: int, days: int) -> str:
    """Texto de la alerta con el lote más urgente y el número de afectados."""
    expiry = timezone.localtime(lote.fecha_caducidad).date().isoformat()
    if days < 0:
        elapsed = abs(days)
        unit = "día" if elapsed == 1 else "días"
        when = f"caducó el {expiry} (hace {elapsed} {unit})"
    elif days == 0:
        when = f"caduca hoy ({expiry})"
    else:
        unit = "día" if days == 1 else "días"
        when = f"caduca el {expiry} (en {days} {unit})"
    extra = ""
    if affected_lots > 1:
        extra = f" Hay {affected_lots} lotes con caducidad próxima o vencida en esa ubicación."
    return (
        f"Lote {lote.codigo_lote} (producto {lote.product_id}, ubicación "
        f"{lote.location_id}): {when}; quedan {lote.cantidad} unidades.{extra}"
    )


def generate_expiry_alerts(*, days: int | None = None) -> ExpiryAlertResult:
    """Crea o actualiza las alertas pendientes de caducidad próxima.

    ``days`` sobreescribe el umbral ``EXPIRY_ALERT_DAYS``. Sólo se consideran
    lotes con cantidad restante mayor que cero y con fecha de caducidad
    registrada; los lotes sin fecha nunca generan una alerta.
    """
    threshold = expiry_threshold_days() if days is None else days
    if threshold < 0:
        raise ValueError("El umbral de días no puede ser negativo.")

    today = timezone.localdate()
    limit = timezone.make_aware(
        datetime.combine(today + timedelta(days=threshold + 1), time.min),
        timezone.get_current_timezone(),
    )
    lotes = list(
        Lote.objects.filter(
            cantidad__gt=0,
            fecha_caducidad__isnull=False,
            fecha_caducidad__lt=limit,
        ).order_by("fecha_caducidad", "product_id", "location_id", "id")
    )

    groups: dict[tuple[int, int], list[Lote]] = defaultdict(list)
    for lote in lotes:
        groups[(lote.product_id, lote.location_id)].append(lote)

    created = updated = unchanged = 0
    with transaction.atomic():
        for (product_id, location_id), group in groups.items():
            main = group[0]
            days_left = days_to_expiry(main.fecha_caducidad)
            if days_left is None:  # defensivo: el filtro ya excluye los nulos
                continue
            severity = severity_for_days(days_left, threshold)
            message = expiry_message(main, len(group), days_left)
            existing = (
                Alerta.objects.filter(
                    product_id=product_id,
                    location_id=location_id,
                    tipo=Alerta.Tipo.CADUCIDAD,
                    estado=Alerta.Estado.PENDIENTE,
                )
                .order_by("id")
                .first()
            )
            if existing is None:
                Alerta.objects.create(
                    product_id=product_id,
                    location_id=location_id,
                    tipo=Alerta.Tipo.CADUCIDAD,
                    severidad=severity,
                    mensaje=message,
                )
                created += 1
            elif existing.severidad != severity or existing.mensaje != message:
                existing.severidad = severity
                existing.mensaje = message
                existing.save(update_fields=["severidad", "mensaje", "updated_at"])
                updated += 1
            else:
                unchanged += 1

    return ExpiryAlertResult(
        threshold_days=threshold,
        lots_evaluated=len(lotes),
        created=created,
        updated=updated,
        unchanged=unchanged,
    )
