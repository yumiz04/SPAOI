"""Pruebas de H09: movimientos por producto y periodo."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.core.tests.aw_fixtures import execute_reference
from apps.inventory.models import TransactionHistory

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

JUNE = {"product_id": 870, "date_from": "2014-06-01", "date_to": "2014-06-30"}

# Orden esperado: fecha descendente y, dentro del mismo día, id descendente.
EXPECTED_JUNE_IDS = [
    212385,
    212384,
    212377,
    212295,
    212292,
    209604,
    209598,
    209597,
    209593,
    209583,
    209423,
    209412,
    209411,
]


def test_anonymous_cannot_list_movements(client):
    response = client.get("/api/movements/", JUNE)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_list_returns_pagination_envelope(auth_client):
    response = auth_client.get("/api/movements/", JUNE)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 13
    assert len(body["results"]) == 13
    assert body["previous"] is None
    assert body["next"] is None


def test_movements_are_ordered_by_date_and_id_descending(auth_client):
    response = auth_client.get("/api/movements/", JUNE)

    assert response.status_code == 200
    assert [row["id"] for row in response.json()["results"]] == EXPECTED_JUNE_IDS


def test_movement_row_exposes_product_type_and_cost(auth_client):
    response = auth_client.get(
        "/api/movements/",
        {"product_id": 870, "date_from": "2014-06-30", "date_to": "2014-06-30"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    first = body["results"][0]
    assert first == {
        "id": 212385,
        "product": {"id": 870, "product_number": "WB-H098", "name": "Water Bottle - 30 oz."},
        "date": "2014-06-30T00:00:00Z",
        "transaction_type": "S",
        "transaction_type_label": "Salida por venta",
        "direction": "salida",
        "quantity": 1,
        "reference_order_id": 75104,
        "reference_order_line_id": 1,
        "unit_cost": "4.9900",
    }


def test_date_range_is_inclusive_on_both_ends(auth_client):
    response = auth_client.get(
        "/api/movements/",
        {"product_id": 870, "date_from": "2014-06-01", "date_to": "2014-06-02"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 8  # 3 del día 1 + 5 del día 2
    assert {row["date"][:10] for row in body["results"]} == {"2014-06-01", "2014-06-02"}


def test_single_day_period_is_valid(auth_client):
    response = auth_client.get(
        "/api/movements/",
        {"product_id": 870, "date_from": "2014-06-01", "date_to": "2014-06-01"},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 3


def test_period_without_data_returns_empty_list(auth_client):
    response = auth_client.get(
        "/api/movements/",
        {"product_id": 870, "date_from": "2014-01-01", "date_to": "2014-01-31"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 0
    assert body["results"] == []


def test_product_without_movements_returns_empty_list(auth_client):
    response = auth_client.get(
        "/api/movements/",
        {"product_id": 9001, "date_from": "2014-06-01", "date_to": "2014-06-30"},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_page_size_and_second_page(auth_client):
    response = auth_client.get("/api/movements/", {**JUNE, "page_size": 5, "page": 3})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 13
    assert [row["id"] for row in body["results"]] == [209423, 209412, 209411]
    assert body["previous"] is not None
    assert body["next"] is None


def test_page_size_is_capped_at_100(auth_client):
    response = auth_client.get("/api/movements/", {**JUNE, "page_size": 1000})

    assert response.status_code == 200
    assert len(response.json()["results"]) == 13


@pytest.mark.parametrize(
    "params,field",
    [
        ({"date_from": "2014-06-01", "date_to": "2014-06-30"}, "product_id"),
        ({"product_id": 870, "date_to": "2014-06-30"}, "date_from"),
        ({"product_id": 870, "date_from": "2014-06-01"}, "date_to"),
        ({**JUNE, "product_id": 0}, "product_id"),
        ({**JUNE, "date_from": "2014-13-01"}, "date_from"),
        ({**JUNE, "date_to": "no-es-fecha"}, "date_to"),
        ({"product_id": 870, "date_from": "2014-06-30", "date_to": "2014-06-01"}, "date_to"),
        ({"product_id": 870, "date_from": "2013-08-01", "date_to": "2014-08-02"}, "date_to"),
        ({**JUNE, "page": "abc"}, "page"),
    ],
)
def test_invalid_parameters_return_400(auth_client, params, field):
    response = auth_client.get("/api/movements/", params)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]


def test_period_of_366_days_is_accepted(auth_client):
    response = auth_client.get(
        "/api/movements/",
        {"product_id": 870, "date_from": "2013-08-02", "date_to": "2014-08-02"},
    )

    assert response.status_code == 200


def test_367_day_period_is_rejected(auth_client):
    response = auth_client.get(
        "/api/movements/",
        {"product_id": 870, "date_from": "2013-08-01", "date_to": "2014-08-02"},
    )

    assert response.status_code == 400
    details = response.json()["error"]["details"]
    assert "El periodo máximo es de 366 días." in details["date_to"]


def test_movements_match_reference_query(auth_client):
    expected = execute_reference(
        "04_movimientos_producto.sql",
        [
            (":producto_id", 870),
            (":'desde'", "2014-06-01"),
            (":'hasta'", "2014-06-30"),
            (":limite", 50),
        ],
    )

    response = auth_client.get("/api/movements/", JUNE)
    rows = response.json()["results"]

    assert response.status_code == 200
    assert len(rows) == len(expected) == 13
    for row, reference in zip(rows, expected, strict=True):
        assert row["date"][:10] == str(reference["fecha"])
        assert row["transaction_type"] == reference["transactiontype"]
        assert row["direction"] == reference["direccion"]
        assert row["quantity"] == reference["unidades"]
        assert row["reference_order_id"] == reference["orden_referencia"]
        assert row["reference_order_line_id"] == reference["linea_referencia"]
        assert Decimal(row["unit_cost"]) == reference["costo_unitario"]


def test_direction_is_derived_from_transaction_type():
    sale = TransactionHistory(transaction_type=TransactionHistory.TransactionType.SALE)
    purchase = TransactionHistory(transaction_type=TransactionHistory.TransactionType.PURCHASE)
    work_order = TransactionHistory(transaction_type=TransactionHistory.TransactionType.WORK_ORDER)

    assert sale.direction == "salida"
    assert purchase.direction == "entrada"
    assert work_order.direction == "entrada"
