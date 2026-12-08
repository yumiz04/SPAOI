"""Selectores de órdenes de compra.

Lee ``purchasing.purchaseorderheader`` y agrega sus líneas. La conexión ``aw``
es de solo lectura y el router dirige estos modelos a ella. El estado se expone
con su etiqueta y «pendiente» en el negocio significa estados 1 (pendiente) y
2 (aprobada), como en la consulta de referencia 06.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time

from django.db.models import (
    DecimalField,
    ExpressionWrapper,
    F,
    IntegerField,
    QuerySet,
    Sum,
    Value,
)
from django.db.models.functions import Coalesce

from apps.core.periods import period_bounds
from apps.purchasing.models import PurchaseOrderDetail, PurchaseOrderHeader

# `purchaseorderheader` no tiene `totaldue`: se reconstruye sumando sus partes.
TOTAL_AMOUNT = ExpressionWrapper(
    F("subtotal") + F("tax_amount") + F("freight"),
    output_field=DecimalField(max_digits=19, decimal_places=4),
)

PENDING_STATUSES = (PurchaseOrderHeader.Status.PENDING, PurchaseOrderHeader.Status.APPROVED)
RESOLVED_STATUSES = (PurchaseOrderHeader.Status.REJECTED, PurchaseOrderHeader.Status.COMPLETE)


def list_purchase_orders(
    *,
    status: int | None = None,
    pending: bool | None = None,
    vendor_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> QuerySet[PurchaseOrderHeader]:
    """Órdenes de compra con sus totales y unidades agregadas.

    ``pending`` es un filtro de negocio: ``True`` devuelve estados 1 y 2;
    ``False`` devuelve 3 y 4. ``status`` filtra un código concreto y se puede
    combinar con ``pending``. Las fechas son opcionales, pero se envían juntas y
    el periodo no supera ``MAX_PERIOD_DAYS`` (validado en el serializer).
    """
    queryset = PurchaseOrderHeader.objects.select_related("vendor", "ship_method").annotate(
        total_amount=TOTAL_AMOUNT,
        units_ordered=Coalesce(Sum("lines__order_qty"), Value(0), output_field=IntegerField()),
        units_received=Coalesce(
            Sum("lines__received_qty"),
            Value(0),
            output_field=DecimalField(max_digits=14, decimal_places=2),
        ),
    )
    if pending is not None:
        queryset = queryset.filter(status__in=PENDING_STATUSES if pending else RESOLVED_STATUSES)
    if status is not None:
        queryset = queryset.filter(status=status)
    if vendor_id is not None:
        queryset = queryset.filter(vendor_id=vendor_id)
    if date_from is not None and date_to is not None:
        start, end = period_bounds(date_from, date_to)
        queryset = queryset.filter(order_date__gte=start, order_date__lt=end)
    return queryset.order_by("-order_date", "-purchase_order_id")


def overdue_purchase_order_lines(
    *, as_of: date, product_id: int | None = None, vendor_id: int | None = None
) -> QuerySet[PurchaseOrderDetail]:
    """Líneas de órdenes abiertas vencidas y con cantidad pendiente de recibir.

    Una línea está atrasada si su orden sigue pendiente o aprobada (estados 1 y
    2), su ``duedate`` es anterior al día ``as_of`` y lo recibido es menor que lo
    pedido. ``duedate`` es ``timestamp without time zone`` con valores UTC.
    """
    start = datetime.combine(as_of, time.min, tzinfo=UTC)
    queryset = PurchaseOrderDetail.objects.select_related(
        "purchase_order__vendor", "product"
    ).filter(
        purchase_order__status__in=PENDING_STATUSES,
        due_date__lt=start,
        received_qty__lt=F("order_qty"),
    )
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    if vendor_id is not None:
        queryset = queryset.filter(purchase_order__vendor_id=vendor_id)
    return queryset.order_by("due_date", "purchase_order_id", "purchase_order_detail_id")
