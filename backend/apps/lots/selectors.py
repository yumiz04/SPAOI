"""Selectores de lotes.

Las lecturas se hacen sobre la tabla propia ``app.app_lote``. El lote guarda
``product_id`` y ``location_id`` como referencias lógicas a AdventureWorks, sin
clave foránea: la hidratación de nombres se hace en una sola consulta por
recurso mediante ``products_by_ids``/``locations_by_ids``.
"""

from __future__ import annotations

from datetime import date

from django.db.models import QuerySet

from apps.lots.models import Lote
from apps.lots.services import (
    EXPIRY_EXPIRED,
    EXPIRY_SOON,
    EXPIRY_VALID,
    EXPIRY_WITHOUT_DATE,
    expiry_bounds,
    expiry_threshold_days,
)


def list_lotes(
    *,
    product_id: int | None = None,
    location_id: int | None = None,
    expiry_status: str | None = None,
) -> QuerySet[Lote]:
    """Lotes filtrados por producto, ubicación y estado de caducidad.

    El orden es por caducidad ascendente (los más urgentes primero); los lotes
    sin fecha quedan al final porque PostgreSQL ordena ``NULLS LAST`` en un
    ``ORDER BY`` ascendente. El identificador cierra el orden para que la
    paginación sea estable.
    """
    queryset = Lote.objects.all()
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    if location_id is not None:
        queryset = queryset.filter(location_id=location_id)
    if expiry_status is not None:
        queryset = _filter_by_expiry_status(queryset, expiry_status)
    return queryset.order_by("fecha_caducidad", "product_id", "location_id", "id")


def _filter_by_expiry_status(queryset: QuerySet[Lote], status: str) -> QuerySet[Lote]:
    """Aplica el mismo criterio de días que ``expiry_status`` del serializer."""
    if status == EXPIRY_WITHOUT_DATE:
        return queryset.filter(fecha_caducidad__isnull=True)
    start, end = expiry_bounds(expiry_threshold_days())
    if status == EXPIRY_EXPIRED:
        return queryset.filter(fecha_caducidad__lt=start)
    if status == EXPIRY_SOON:
        return queryset.filter(fecha_caducidad__gte=start, fecha_caducidad__lt=end)
    if status == EXPIRY_VALID:
        return queryset.filter(fecha_caducidad__gte=end)
    return queryset.none()


def expired_lots_with_stock(
    *,
    as_of: date,
    product_id: int | None = None,
    location_id: int | None = None,
) -> QuerySet[Lote]:
    """Lotes con cantidad restante cuya caducidad es anterior al día ``as_of``.

    Usa los mismos límites que el estado ``caducado`` (``expiry_bounds``): un lote
    que caduca el mismo día ``as_of`` todavía no está vencido. Los lotes sin
    fecha de caducidad nunca aparecen.
    """
    start, _ = expiry_bounds(0, today=as_of)
    queryset = Lote.objects.filter(cantidad__gt=0, fecha_caducidad__lt=start)
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    if location_id is not None:
        queryset = queryset.filter(location_id=location_id)
    return queryset.order_by("fecha_caducidad", "product_id", "location_id", "id")
