"""Pruebas de H21: una batería por regla de negocio.

Usan las filas reales de ``apps/core/tests/aw_fixtures.py`` y añaden solo los
casos que el extracto no cubre (lotes, inventario bajo mínimo con existencia y
órdenes con unidades sin recibir).
"""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from apps.inventory.models import ProductInventory
from apps.lots.models import Lote
from apps.purchasing.models import PurchaseOrderDetail, PurchaseOrderHeader
from apps.reasoning.engine import RuleContext
from apps.reasoning.rules import (
    evaluate_expired_lots,
    evaluate_overdue_purchase_orders,
    evaluate_stock_below_minimum,
)

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


@pytest.fixture(autouse=True)
def adventureworks_on_default(monkeypatch):
    """Lee AdventureWorks por ``default`` durante la prueba.

    En pruebas ``aw`` es un espejo de solo lectura con su propia conexión: no ve
    las filas que la prueba inserta dentro de su transacción. Enrutar ambos
    alias a ``default`` mantiene esas filas visibles y se deshacen al terminar.
    """
    monkeypatch.setattr("apps.core.routers.READONLY_ALIAS", "default")


AS_OF = date(2014, 8, 20)


def at(day: date, hour: int = 12) -> datetime:
    return datetime(day.year, day.month, day.day, hour, tzinfo=UTC)


def lot(code: str, *, expiry: date | None, cantidad: int = 5, location_id: int = 7) -> Lote:
    return Lote.objects.create(
        product_id=853,
        location_id=location_id,
        codigo_lote=code,
        fecha_ingreso=at(date(2014, 1, 1)),
        fecha_caducidad=at(expiry) if expiry else None,
        cantidad=cantidad,
    )


# --- lote_vencido ----------------------------------------------------------


def test_expired_lot_with_stock_is_a_critical_finding():
    expired = lot("L-VENC", expiry=date(2014, 8, 10))

    findings = list(evaluate_expired_lots(RuleContext(as_of=AS_OF)))

    assert len(findings) == 1
    finding = findings[0]
    assert finding.regla == "lote_vencido"
    assert finding.severidad == "critica"
    assert finding.entidad == "lote"
    assert finding.entidad_id == str(expired.pk)
    assert (finding.product_id, finding.location_id) == (853, 7)
    assert finding.datos == {
        "codigo_lote": "L-VENC",
        "fecha_caducidad": "2014-08-10",
        "dias_vencido": 10,
        "cantidad": 5,
    }
    assert "venció el 2014-08-10" in finding.mensaje


def test_expired_lot_rule_ignores_empty_undated_current_and_same_day_lots():
    lot("L-VACIO", expiry=date(2014, 8, 1), cantidad=0)
    lot("L-SIN", expiry=None)
    lot("L-HOY", expiry=AS_OF)
    lot("L-FUTURO", expiry=date(2014, 9, 30))

    assert list(evaluate_expired_lots(RuleContext(as_of=AS_OF))) == []


def test_expired_lot_rule_applies_product_and_location_filters():
    lot("L-UBI7", expiry=date(2014, 8, 1), location_id=7)
    lot("L-UBI60", expiry=date(2014, 8, 1), location_id=60)

    by_location = list(evaluate_expired_lots(RuleContext(as_of=AS_OF, location_id=60)))
    other_product = list(evaluate_expired_lots(RuleContext(as_of=AS_OF, product_id=870)))

    assert [f.datos["codigo_lote"] for f in by_location] == ["L-UBI60"]
    assert other_product == []


# --- existencia_bajo_minimo ------------------------------------------------


def test_product_without_stock_below_safety_level_is_critical():
    findings = list(evaluate_stock_below_minimum(RuleContext(as_of=AS_OF)))

    # En el extracto solo el 853 (0 unidades, nivel 4) está bajo su mínimo: 776 y
    # 870 lo superan y los productos sin filas de inventario no se evalúan.
    assert [f.entidad_id for f in findings] == ["853"]
    finding = findings[0]
    assert finding.regla == "existencia_bajo_minimo"
    assert finding.severidad == "critica"
    assert finding.datos == {
        "producto": "Women's Tights, M",
        "existencia_total": 0,
        "nivel_seguridad": 4,
        "faltante": 4,
        "punto_reorden": 3,
    }


def test_product_with_some_stock_below_safety_level_is_high_and_sums_locations():
    # Producto sintético 9001: nivel de seguridad 10; 3 + 4 unidades en dos ubicaciones.
    ProductInventory.objects.bulk_create(
        [
            ProductInventory(
                product_id=9001,
                location_id=location_id,
                shelf="A",
                bin=1,
                quantity=quantity,
                modified_date=at(date(2014, 8, 1)),
            )
            for location_id, quantity in ((1, 3), (6, 4))
        ]
    )

    findings = list(evaluate_stock_below_minimum(RuleContext(as_of=AS_OF, product_id=9001)))

    assert len(findings) == 1
    assert findings[0].severidad == "alta"
    assert findings[0].datos["existencia_total"] == 7
    assert findings[0].datos["faltante"] == 3


def test_stock_at_or_above_safety_level_is_not_a_finding():
    assert list(evaluate_stock_below_minimum(RuleContext(as_of=AS_OF, product_id=870))) == []


# --- orden_compra_atrasada -------------------------------------------------


def purchase_order(order_id: int, *, status: int, due: date, ordered: int, received: str):
    PurchaseOrderHeader.objects.create(
        purchase_order_id=order_id,
        revision_number=1,
        status=status,
        vendor_id=1546,
        ship_method_id=3,
        order_date=at(date(2014, 6, 1)),
        ship_date=at(date(2014, 6, 10)),
        subtotal=Decimal("100.00"),
        tax_amount=Decimal("8.00"),
        freight=Decimal("2.00"),
        modified_date=at(date(2014, 6, 1)),
    )
    PurchaseOrderDetail.objects.create(
        purchase_order_id=order_id,
        purchase_order_detail_id=order_id * 10,
        due_date=at(due, hour=0),
        order_qty=ordered,
        product_id=870,
        unit_price=Decimal("1.87"),
        received_qty=Decimal(received),
        rejected_qty=Decimal("0"),
    )


def test_fixture_orders_are_fully_received_so_nothing_is_overdue():
    assert list(evaluate_overdue_purchase_orders(RuleContext(as_of=date(2015, 1, 1)))) == []


def test_pending_line_past_due_with_units_missing_is_medium_then_high():
    purchase_order(9101, status=1, due=date(2014, 8, 1), ordered=100, received="40.00")

    recent = list(evaluate_overdue_purchase_orders(RuleContext(as_of=AS_OF)))
    late = list(evaluate_overdue_purchase_orders(RuleContext(as_of=date(2014, 9, 15))))

    assert len(recent) == 1
    finding = recent[0]
    assert finding.regla == "orden_compra_atrasada"
    assert finding.severidad == "media"
    assert finding.entidad == "linea_orden_compra"
    assert finding.entidad_id == "9101-91010"
    assert finding.product_id == 870
    assert finding.datos == {
        "orden_compra_id": 9101,
        "estado": 1,
        "proveedor": {"id": 1546, "nombre": "Green Lake Bike Company"},
        "producto": "Water Bottle - 30 oz.",
        "fecha_entrega": "2014-08-01",
        "dias_atraso": 19,
        "cantidad_ordenada": 100,
        "cantidad_recibida": "40.00",
        "cantidad_pendiente": "60.00",
    }
    assert "60 de 100 unidades sin recibir" in finding.mensaje
    assert [f.severidad for f in late] == ["alta"]
    assert late[0].datos["dias_atraso"] == 45


def test_overdue_rule_ignores_closed_received_and_not_yet_due_lines():
    purchase_order(9102, status=4, due=date(2014, 8, 1), ordered=100, received="0.00")
    purchase_order(9103, status=3, due=date(2014, 8, 1), ordered=100, received="0.00")
    purchase_order(9104, status=2, due=date(2014, 8, 1), ordered=100, received="100.00")
    purchase_order(9105, status=2, due=AS_OF, ordered=100, received="0.00")

    assert list(evaluate_overdue_purchase_orders(RuleContext(as_of=AS_OF))) == []


def test_overdue_rule_applies_product_filter():
    purchase_order(9106, status=2, due=date(2014, 8, 1), ordered=10, received="0.00")

    assert list(evaluate_overdue_purchase_orders(RuleContext(as_of=AS_OF, product_id=853))) == []
    assert (
        len(list(evaluate_overdue_purchase_orders(RuleContext(as_of=AS_OF, product_id=870)))) == 1
    )
