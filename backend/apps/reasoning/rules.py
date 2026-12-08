"""Reglas de negocio documentadas de H21.

Cada regla lee con los selectores de su dominio y traduce las filas a
hallazgos. Los umbrales de severidad son parámetros del prototipo y están
documentados en ``docs/architecture/reglas_negocio.md``.
"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date

from apps.inventory.selectors import products_below_safety_stock
from apps.lots.selectors import expired_lots_with_stock
from apps.purchasing.selectors import overdue_purchase_order_lines
from apps.reasoning.engine import Finding, Rule, RuleContext

# Una orden con más días de atraso que este umbral se considera de severidad alta.
OVERDUE_HIGH_DAYS = 30


def _days_between(earlier: date, later: date) -> int:
    return (later - earlier).days


def evaluate_expired_lots(context: RuleContext) -> Iterator[Finding]:
    """Lote con cantidad restante y caducidad anterior a la fecha de referencia."""
    lots = expired_lots_with_stock(
        as_of=context.as_of,
        product_id=context.product_id,
        location_id=context.location_id,
    )
    for lot in lots:
        expiry = lot.fecha_caducidad.date()
        days = _days_between(expiry, context.as_of)
        yield Finding(
            regla="lote_vencido",
            severidad="critica",
            entidad="lote",
            entidad_id=str(lot.pk),
            product_id=lot.product_id,
            location_id=lot.location_id,
            mensaje=(
                f"El lote {lot.codigo_lote} del producto {lot.product_id} en la "
                f"ubicación {lot.location_id} venció el {expiry.isoformat()} "
                f"y conserva {lot.cantidad} unidades."
            ),
            datos={
                "codigo_lote": lot.codigo_lote,
                "fecha_caducidad": expiry.isoformat(),
                "dias_vencido": days,
                "cantidad": lot.cantidad,
            },
        )


def evaluate_stock_below_minimum(context: RuleContext) -> Iterator[Finding]:
    """Existencia total del producto por debajo de su nivel de seguridad."""
    products = products_below_safety_stock(product_id=context.product_id)
    for product in products:
        total = int(product.total_quantity)
        minimum = int(product.safety_stock_level)
        yield Finding(
            regla="existencia_bajo_minimo",
            severidad="critica" if total == 0 else "alta",
            entidad="producto",
            entidad_id=str(product.product_id),
            product_id=product.product_id,
            mensaje=(
                f"{product.name} tiene {total} unidades en total, por debajo de su "
                f"nivel de seguridad de {minimum}."
            ),
            datos={
                "producto": product.name,
                "existencia_total": total,
                "nivel_seguridad": minimum,
                "faltante": minimum - total,
                "punto_reorden": int(product.reorder_point),
            },
        )


def evaluate_overdue_purchase_orders(context: RuleContext) -> Iterator[Finding]:
    """Línea de orden pendiente o aprobada, vencida y no recibida por completo."""
    lines = overdue_purchase_order_lines(as_of=context.as_of, product_id=context.product_id)
    for line in lines:
        order = line.purchase_order
        due = line.due_date.date()
        days = _days_between(due, context.as_of)
        ordered = int(line.order_qty)
        received = line.received_qty
        pending = line.order_qty - received
        yield Finding(
            regla="orden_compra_atrasada",
            severidad="alta" if days > OVERDUE_HIGH_DAYS else "media",
            entidad="linea_orden_compra",
            entidad_id=f"{order.purchase_order_id}-{line.purchase_order_detail_id}",
            product_id=line.product_id,
            mensaje=(
                f"La orden de compra {order.purchase_order_id} a {order.vendor.name} "
                f"debía entregar {line.product.name} el {due.isoformat()}; lleva "
                f"{days} días de atraso con {pending.normalize():f} de {ordered} "
                "unidades sin recibir."
            ),
            datos={
                "orden_compra_id": order.purchase_order_id,
                "estado": order.status,
                "proveedor": {"id": order.vendor_id, "nombre": order.vendor.name},
                "producto": line.product.name,
                "fecha_entrega": due.isoformat(),
                "dias_atraso": days,
                "cantidad_ordenada": ordered,
                "cantidad_recibida": f"{received:.2f}",
                "cantidad_pendiente": f"{pending:.2f}",
            },
        )


RULES = (
    Rule(
        codigo="lote_vencido",
        nombre="Lote vencido",
        descripcion=(
            "Lote registrado con cantidad restante mayor que cero y fecha de caducidad "
            "anterior al día de referencia. Los lotes sin caducidad nunca se consideran "
            "vencidos."
        ),
        criterio_severidad="Siempre crítica.",
        entidad="lote",
        filtra_ubicacion=True,
        evaluar=evaluate_expired_lots,
    ),
    Rule(
        codigo="existencia_bajo_minimo",
        nombre="Existencia bajo mínimo",
        descripcion=(
            "Producto con filas de inventario cuya existencia total (todas las "
            "ubicaciones) es menor que su nivel de seguridad (safetystocklevel). Los "
            "productos sin filas de inventario no se evalúan."
        ),
        criterio_severidad="Crítica si la existencia total es 0; alta en otro caso.",
        entidad="producto",
        filtra_ubicacion=False,
        evaluar=evaluate_stock_below_minimum,
    ),
    Rule(
        codigo="orden_compra_atrasada",
        nombre="Orden de compra atrasada",
        descripcion=(
            "Línea de una orden de compra en estado pendiente (1) o aprobada (2) cuya "
            "fecha de entrega es anterior al día de referencia y con cantidad recibida "
            "menor que la ordenada."
        ),
        criterio_severidad=(
            f"Alta con más de {OVERDUE_HIGH_DAYS} días de atraso; media en otro caso."
        ),
        entidad="linea_orden_compra",
        filtra_ubicacion=False,
        evaluar=evaluate_overdue_purchase_orders,
    ),
)
