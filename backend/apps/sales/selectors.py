"""Selectores de ventas agregadas por producto y periodo.

Las lecturas usan los modelos ``managed = False`` de AdventureWorks; el router
las dirige al alias de solo lectura ``aw``. El periodo es obligatorio y está
acotado por ``MAX_PERIOD_DAYS`` (validado en el serializer).
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, QuerySet, Sum, Value

from apps.core.periods import period_bounds
from apps.sales.models import SalesOrderDetail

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
