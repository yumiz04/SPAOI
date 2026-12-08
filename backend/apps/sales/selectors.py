"""Selectores de ventas agregadas por producto y periodo.

Las lecturas usan los modelos ``managed = False`` de AdventureWorks; el router
las dirige al alias de solo lectura ``aw``. El periodo es obligatorio y está
acotado por ``MAX_PERIOD_DAYS`` (validado en el serializer).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Max, QuerySet, Sum, Value
from django.db.models.functions import TruncDate, TruncMonth

from apps.core.periods import period_bounds
from apps.sales.models import SalesOrderDetail, SalesOrderHeader

# El port no incluye la columna calculada `linetotal`: se reconstruye con
# `orderqty * unitprice * (1 - unitpricediscount)`, como en la consulta 05.
LINE_AMOUNT = ExpressionWrapper(
    F("order_qty") * F("unit_price") * (Value(Decimal("1")) - F("unit_price_discount")),
    output_field=DecimalField(max_digits=19, decimal_places=4),
)


def list_sales(
    *,
    date_from: date,
    date_to: date,
    product_id: int | None = None,
) -> QuerySet[dict]:
    """Ventas agregadas por producto en un periodo inclusivo.

    Cada fila suma unidades vendidas, pedidos distintos e importe de las
    líneas. El importe está en la moneda de cada pedido: AdventureWorks mezcla
    monedas y el contrato no las convierte, por eso el orden es por unidades y
    no por importe.
    """
    start, end = period_bounds(date_from, date_to)
    queryset = SalesOrderDetail.objects.filter(
        sales_order__order_date__gte=start,
        sales_order__order_date__lt=end,
    )
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    return (
        queryset.values("product_id", "product__product_number", "product__name")
        .annotate(
            units_sold=Sum("order_qty"),
            orders=Count("sales_order", distinct=True),
            line_amount=Sum(LINE_AMOUNT),
        )
        .order_by("-units_sold", "product_id")
    )


def sales_trend(
    *,
    date_from: date,
    date_to: date,
    product_id: int | None = None,
) -> QuerySet[dict]:
    """Unidades vendidas y pedidos distintos por mes en un periodo inclusivo.

    El mes se trunca en UTC, igual que el resto de periodos de la API. Sólo se
    devuelven meses con líneas de venta; no se suman importes porque
    AdventureWorks mezcla monedas. Como el periodo máximo es de 366 días, el
    resultado tiene como mucho 13 meses.
    """
    start, end = period_bounds(date_from, date_to)
    queryset = SalesOrderDetail.objects.filter(
        sales_order__order_date__gte=start,
        sales_order__order_date__lt=end,
    )
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    return (
        queryset.annotate(month=TruncMonth("sales_order__order_date", tzinfo=UTC))
        .values("month")
        .annotate(
            units_sold=Sum("order_qty"),
            orders=Count("sales_order", distinct=True),
        )
        .order_by("month")
    )


def last_sale_date() -> date | None:
    """Día del pedido de venta más reciente del histórico."""
    latest = SalesOrderHeader.objects.aggregate(latest=Max("order_date"))["latest"]
    return latest.astimezone(UTC).date() if latest else None


def weekly_units_sold(product_ids: Iterable[int], *, end: date, weeks: int) -> dict[int, list[int]]:
    """Unidades vendidas por semana en las ``weeks`` semanas que terminan en ``end``.

    La semana 0 es la más antigua y la última incluye el día ``end``. Cada
    producto pedido aparece con ``weeks`` valores (ceros si no vendió). Las
    ventas de AdventureWorks no tienen ubicación: la demanda es por producto.
    """
    ids = list(product_ids)
    start = end - timedelta(days=weeks * 7 - 1)
    result = {product_id: [0] * weeks for product_id in ids}
    if not ids:
        return result
    rows = (
        SalesOrderDetail.objects.filter(
            product_id__in=ids,
            sales_order__order_date__gte=datetime.combine(start, time.min, tzinfo=UTC),
            sales_order__order_date__lt=datetime.combine(
                end + timedelta(days=1), time.min, tzinfo=UTC
            ),
        )
        .annotate(day=TruncDate("sales_order__order_date", tzinfo=UTC))
        .values("product_id", "day")
        .annotate(units=Sum("order_qty"))
    )
    for row in rows:
        week = (row["day"] - start).days // 7
        result[row["product_id"]][week] += int(row["units"])
    return result


def monthly_units_sold(
    product_ids: Iterable[int] | None = None, *, end: date
) -> dict[int, dict[date, int]]:
    """Unidades vendidas por producto y mes calendario hasta el día ``end`` incluido.

    Cada mes se identifica por su primer día. Solo aparecen los meses con ventas
    del producto; los meses sin venta se distinguen con ``months_with_orders``.
    Las ventas de AdventureWorks no tienen ubicación: la demanda es por producto.
    """
    queryset = SalesOrderDetail.objects.filter(
        sales_order__order_date__lt=datetime.combine(end + timedelta(days=1), time.min, tzinfo=UTC)
    )
    if product_ids is not None:
        queryset = queryset.filter(product_id__in=list(product_ids))
    rows = (
        queryset.annotate(month=TruncMonth("sales_order__order_date", tzinfo=UTC))
        .values("product_id", "month")
        .annotate(units=Sum("order_qty"))
        .order_by()
    )
    result: dict[int, dict[date, int]] = {}
    for row in rows:
        month = row["month"].date() if isinstance(row["month"], datetime) else row["month"]
        result.setdefault(row["product_id"], {})[month] = int(row["units"])
    return result


def months_with_orders(*, end: date) -> list[date]:
    """Meses (primer día) con al menos un pedido de venta registrado hasta ``end``.

    Un mes sin ningún pedido es un mes sin registro, no un mes de demanda cero.
    """
    months = (
        SalesOrderHeader.objects.filter(
            order_date__lt=datetime.combine(end + timedelta(days=1), time.min, tzinfo=UTC)
        )
        .annotate(month=TruncMonth("order_date", tzinfo=UTC))
        .values_list("month", flat=True)
        .order_by()
        .distinct()
    )
    return sorted(m.date() if isinstance(m, datetime) else m for m in months)
