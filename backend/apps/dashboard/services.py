"""Resumen consolidado del dashboard (H14).

Reúne indicadores de inventario, lotes, alertas, riesgo y compras a través de
los selectores de cada dominio. Cada bloque declara su ``kind``: ``historico``
(dato registrado), ``calculo`` (agregado o evaluación del sistema) o
``pronostico``. No escribe en ninguna tabla.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from django.utils import timezone

from apps.alerts.models import Alerta
from apps.alerts.selectors import pending_alert_counts, pending_alerts
from apps.catalog.selectors import products_by_ids
from apps.inventory.selectors import (
    inventory_totals,
    locations_by_ids,
    products_below_safety_stock,
)
from apps.lots.selectors import expired_lots_with_stock
from apps.purchasing.selectors import list_purchase_orders
from apps.risk.selectors import has_evaluations, latest_high_risk

HISTORICO = "historico"
CALCULO = "calculo"

# Filas que muestra cada panel; el total siempre se informa completo.
PANEL_LIMIT = 5


@dataclass(frozen=True)
class Kpi:
    key: str
    label: str
    value: int | None
    kind: str
    description: str
    source: str


def build_summary(*, limit: int = PANEL_LIMIT) -> dict[str, Any]:
    """Indicadores y paneles del dashboard con su tipo de dato."""
    today = timezone.localdate()
    totals = inventory_totals()
    expired_lots = expired_lots_with_stock(as_of=today).count()
    below_minimum = products_below_safety_stock().count()
    alert_counts = pending_alert_counts()
    expiry_counts = pending_alert_counts(tipo=Alerta.Tipo.CADUCIDAD)
    risk_available = has_evaluations()
    high_risk = latest_high_risk()
    high_risk_total = high_risk.count() if risk_available else None
    orders = list_purchase_orders(pending=True)
    orders_total = orders.count()

    kpis = [
        Kpi(
            "units_in_stock",
            "Unidades en existencia",
            totals["unidades"],
            CALCULO,
            "Suma de las existencias actuales de todas las ubicaciones.",
            "AdventureWorks · production.productinventory",
        ),
        Kpi(
            "products_in_stock",
            "Productos con existencia",
            totals["productos"],
            CALCULO,
            "Productos distintos con al menos una unidad en alguna ubicación.",
            "AdventureWorks · production.productinventory",
        ),
        Kpi(
            "products_below_minimum",
            "Productos bajo mínimo",
            below_minimum,
            CALCULO,
            "Productos cuya existencia total es menor que su nivel de seguridad.",
            "Motor de reglas · existencia_bajo_minimo",
        ),
        Kpi(
            "high_risk_products",
            "Productos en riesgo alto",
            high_risk_total,
            CALCULO,
            "Pares producto–ubicación cuya evaluación de riesgo más reciente es alta. "
            "Sin evaluaciones registradas el valor no está disponible.",
            "SPAOI · app.app_evaluacion_riesgo",
        ),
        Kpi(
            "expired_lots",
            "Lotes vencidos con unidades",
            expired_lots,
            CALCULO,
            "Lotes con cantidad restante cuya caducidad es anterior a hoy.",
            "Motor de reglas · lote_vencido",
        ),
        Kpi(
            "pending_alerts",
            "Alertas pendientes",
            sum(alert_counts.values()),
            CALCULO,
            "Alertas generadas por el sistema que siguen sin revisar.",
            "SPAOI · app.app_alerta",
        ),
        Kpi(
            "pending_purchase_orders",
            "Órdenes de compra abiertas",
            orders_total,
            CALCULO,
            "Órdenes en estado pendiente o aprobada.",
            "AdventureWorks · purchasing.purchaseorderheader",
        ),
    ]

    alerts = list(pending_alerts(tipo=Alerta.Tipo.CADUCIDAD)[:limit])
    risks = list(high_risk[:limit]) if risk_available else []
    products = products_by_ids(
        {alert.product_id for alert in alerts} | {risk.product_id for risk in risks}
    )
    locations = locations_by_ids(
        {alert.location_id for alert in alerts} | {risk.location_id for risk in risks}
    )

    return {
        "generated_at": timezone.now(),
        "reference_date": today,
        "kpis": kpis,
        "expiry_alerts": {
            "kind": CALCULO,
            "total": sum(expiry_counts.values()),
            "by_severity": expiry_counts,
            "results": alerts,
        },
        "high_risk": {
            "kind": CALCULO,
            "available": risk_available,
            "total": high_risk_total,
            "results": risks,
        },
        "pending_purchase_orders": {
            "kind": HISTORICO,
            "total": orders_total,
            "results": list(orders[:limit]),
        },
        # Hidratación de nombres para los paneles (no se serializa tal cual).
        "products": products,
        "locations": locations,
    }
