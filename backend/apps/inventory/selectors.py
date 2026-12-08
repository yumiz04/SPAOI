"""Selectores de existencias y movimientos de inventario.

Las lecturas usan los modelos ``managed = False`` de AdventureWorks; el router
las dirige al alias de solo lectura ``aw``. Las consultas están acotadas: el
periodo de movimientos nunca supera ``MAX_MOVEMENT_DAYS`` y las listas se
paginen en la vista.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import UTC, date, datetime, time, timedelta

from django.db.models import Count, F, Q, QuerySet, Sum

from apps.catalog.models import Product
from apps.inventory.models import Location, ProductInventory, TransactionHistory

# Cota de seguridad para el periodo de movimientos: un año. El dump histórico
# abarca 2013-07-31 → 2014-08-03, así que un año cubre todo el rango útil.
MAX_MOVEMENT_DAYS = 366


def list_inventory(
    *,
    product_id: int | None = None,
    location_id: int | None = None,
) -> QuerySet[ProductInventory]:
    """Existencias por producto y ubicación.

    Es la foto de ``production.productinventory``: no hay histórico ni fecha de
    corte, solo ``modified_date``. Se incluyen las filas con cantidad 0 porque
    son un dato real; un producto sin fila no aparece (no es «stock cero»).
    """
    queryset = ProductInventory.objects.select_related("product", "location")
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    if location_id is not None:
        queryset = queryset.filter(location_id=location_id)
    return queryset.order_by("product_id", "location_id")


def list_movements(
    *,
    product_id: int,
    date_from: date,
    date_to: date,
) -> QuerySet[TransactionHistory]:
    """Movimientos de un producto en un periodo inclusivo.

    ``production.transactionhistory`` no guarda ubicación ni saldo acumulado.
    El límite superior se trata como día completo: se compara con
    ``date_to + 1 día`` de forma exclusiva. Las fechas se convierten a
    ``datetime`` con zona UTC porque la columna del origen es ``timestamp
    without time zone`` con valores UTC.
    """
    start = datetime.combine(date_from, time.min, tzinfo=UTC)
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=UTC)
    return (
        TransactionHistory.objects.select_related("product")
        .filter(
            product_id=product_id,
            transaction_date__gte=start,
            transaction_date__lt=end,
        )
        .order_by("-transaction_date", "-transaction_id")
    )


def list_locations() -> QuerySet[Location]:
    """Ubicaciones de AdventureWorks ordenadas por nombre (son 14)."""
    return Location.objects.order_by("name", "location_id")


def location_exists(location_id: int) -> bool:
    """Comprueba que la ubicación exista en AdventureWorks.

    Las tablas de extensión guardan ``location_id`` como referencia lógica, sin
    clave foránea; la validación se hace aquí antes de escribir.
    """
    return Location.objects.filter(location_id=location_id).exists()


def locations_by_ids(location_ids: Iterable[int]) -> dict[int, Location]:
    """Hidrata ubicaciones en una sola consulta, indexadas por ``location_id``."""
    return Location.objects.in_bulk(list(location_ids))


def products_below_safety_stock(*, product_id: int | None = None) -> QuerySet[Product]:
    """Productos cuya existencia total es menor que su ``safetystocklevel``.

    La existencia total suma todas las ubicaciones de ``productinventory``. Un
    producto sin ninguna fila de existencia no aparece: no hay dato, no es
    «stock cero» (su suma es NULL y no pasa el filtro). Anota ``total_quantity``.
    """
    queryset = Product.objects.all()
    if product_id is not None:
        queryset = queryset.filter(product_id=product_id)
    return (
        queryset.annotate(total_quantity=Sum("inventory_rows__quantity"))
        .filter(total_quantity__lt=F("safety_stock_level"))
        .order_by("total_quantity", "product_id")
    )


def inventory_totals() -> dict[str, int]:
    """Totales de la foto actual de ``productinventory`` para el dashboard.

    ``unidades`` suma todas las filas; ``productos`` y ``ubicaciones`` cuentan
    los distintos con al menos una unidad.
    """
    totals = ProductInventory.objects.aggregate(
        unidades=Sum("quantity"),
        productos=Count("product_id", distinct=True, filter=Q(quantity__gt=0)),
        ubicaciones=Count("location_id", distinct=True, filter=Q(quantity__gt=0)),
    )
    return {key: int(value or 0) for key, value in totals.items()}
