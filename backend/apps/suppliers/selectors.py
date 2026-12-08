"""Selectores de proveedores.

``purchasing.vendor`` no guarda un tiempo de entrega propio: el lead time
declarado vive en ``purchasing.productvendor.averageleadtime`` por par
producto–proveedor y el histórico se obtiene de ``shipdate - orderdate`` de sus
órdenes de compra. Se exponen ambos por separado para no confundirlos.

Las métricas se calculan con dos agregados independientes y se combinan en
Python: unirlos en una sola consulta multiplicaría las filas (productos ×
órdenes) e inflaría los promedios.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal

from django.db.models import Avg, Count, DurationField, ExpressionWrapper, F, Max, Min

from apps.purchasing.models import PurchaseOrderHeader
from apps.suppliers.models import ProductVendor, Vendor

SECONDS_PER_DAY = Decimal(86400)


def _seconds_to_days(value) -> Decimal | None:
    """Convierte una duración agregada a días con un decimal."""
    if value is None:
        return None
    return round(Decimal(value.total_seconds()) / SECONDS_PER_DAY, 1)


def list_suppliers(
    *,
    active: bool | None = None,
    search: str = "",
) -> list[dict]:
    """Proveedores con su lead time declarado, histórico y número de productos.

    No se ocultan proveedores sin enlaces de producto ni sin órdenes: sus
    métricas se devuelven como ``null`` o ``0`` según corresponda.
    """
    queryset = Vendor.objects.all()
    if active is not None:
        queryset = queryset.filter(active_flag=active)
    if search:
        queryset = queryset.filter(name__icontains=search)
    vendors = list(queryset.order_by("name"))
    if not vendors:
        return []

    vendor_ids = [vendor.pk for vendor in vendors]

    declared = {
        row["vendor_id"]: row
        for row in (
            ProductVendor.objects.filter(vendor_id__in=vendor_ids)
            .values("vendor_id")
            .annotate(
                product_count=Count("product"),
                average_lead_time_days=Avg("average_lead_time"),
                min_lead_time_days=Min("average_lead_time"),
                max_lead_time_days=Max("average_lead_time"),
            )
        )
    }

    historical = {
        row["vendor_id"]: row["average_duration"]
        for row in (
            PurchaseOrderHeader.objects.filter(
                vendor_id__in=vendor_ids,
                ship_date__isnull=False,
            )
            .values("vendor_id")
            .annotate(
                average_duration=Avg(
                    ExpressionWrapper(
                        F("ship_date") - F("order_date"),
                        output_field=DurationField(),
                    )
                )
            )
        )
    }

    results = []
    for vendor in vendors:
        metrics = declared.get(vendor.pk, {})
        results.append(
            {
                "id": vendor.pk,
                "name": vendor.name,
                "account_number": vendor.account_number.strip(),
                "credit_rating": vendor.credit_rating,
                "preferred": vendor.preferred_vendor_status,
                "active": vendor.active_flag,
                "product_count": metrics.get("product_count", 0),
                "average_lead_time_days": metrics.get("average_lead_time_days"),
                "min_lead_time_days": metrics.get("min_lead_time_days"),
                "max_lead_time_days": metrics.get("max_lead_time_days"),
                "historical_average_lead_time_days": _seconds_to_days(historical.get(vendor.pk)),
            }
        )
    return results


def declared_lead_times(product_ids: Iterable[int]) -> dict[int, dict[str, Decimal | int]]:
    """Lead time declarado promedio y número de proveedores por producto.

    Promedia ``averageleadtime`` de todos los proveedores del producto. Los
    productos sin proveedor no aparecen.
    """
    rows = (
        ProductVendor.objects.filter(product_id__in=list(product_ids))
        .values("product_id")
        .annotate(lead_time=Avg("average_lead_time"), vendors=Count("vendor_id"))
    )
    return {
        row["product_id"]: {
            "lead_time_days": Decimal(row["lead_time"]).quantize(Decimal("0.01")),
            "vendors": row["vendors"],
        }
        for row in rows
    }
