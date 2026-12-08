"""Cálculos de caducidad de los lotes.

``app_lote`` guarda la fecha de caducidad como opcional: AdventureWorks no tiene
ese dato y el sistema nunca lo infiere. Los días se cuentan por fecha natural en
la zona horaria activa (UTC por defecto): ``0`` significa «caduca hoy» y un valor
negativo, «ya caducó hace N días».
"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta

from django.conf import settings
from django.utils import timezone

EXPIRY_WITHOUT_DATE = "sin_caducidad"
EXPIRY_EXPIRED = "caducado"
EXPIRY_SOON = "proximo"
EXPIRY_VALID = "vigente"

# Valores admitidos por el filtro `expiry_status` de la API.
EXPIRY_STATUS_CHOICES = (
    EXPIRY_WITHOUT_DATE,
    EXPIRY_EXPIRED,
    EXPIRY_SOON,
    EXPIRY_VALID,
)

DEFAULT_EXPIRY_ALERT_DAYS = 30


def expiry_threshold_days() -> int:
    """Umbral de días configurado con ``EXPIRY_ALERT_DAYS``."""
    return int(getattr(settings, "EXPIRY_ALERT_DAYS", DEFAULT_EXPIRY_ALERT_DAYS))


def days_to_expiry(fecha_caducidad: datetime | None) -> int | None:
    """Días naturales que faltan para la caducidad, o ``None`` si no hay fecha.

    ``0`` es «caduca hoy»; los valores negativos indican que ya caducó.
    """
    if fecha_caducidad is None:
        return None
    expiry_date = timezone.localtime(fecha_caducidad).date()
    return (expiry_date - timezone.localdate()).days


def expiry_status(
    fecha_caducidad: datetime | None,
    threshold_days: int | None = None,
) -> str:
    """Estado calculado del lote respecto al umbral de caducidad próxima."""
    days = days_to_expiry(fecha_caducidad)
    if days is None:
        return EXPIRY_WITHOUT_DATE
    threshold = expiry_threshold_days() if threshold_days is None else threshold_days
    if days < 0:
        return EXPIRY_EXPIRED
    if days <= threshold:
        return EXPIRY_SOON
    return EXPIRY_VALID


def expiry_bounds(
    threshold_days: int | None = None,
    *,
    today: date | None = None,
) -> tuple[datetime, datetime]:
    """Límites ``[hoy, hoy + umbral + 1)`` para filtrar por estado.

    El extremo superior es el inicio del día siguiente al umbral, de modo que
    un lote que caduca en cualquier hora del último día incluido sigue contando
    como próximo. ``caducado`` queda por debajo del primer límite y ``vigente``
    a partir del segundo.
    """
    current = today or timezone.localdate()
    threshold = expiry_threshold_days() if threshold_days is None else threshold_days
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(current, time.min), tz)
    end = timezone.make_aware(
        datetime.combine(current + timedelta(days=threshold + 1), time.min),
        tz,
    )
    return start, end
