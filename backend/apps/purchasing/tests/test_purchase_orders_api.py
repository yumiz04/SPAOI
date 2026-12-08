"""Pruebas de H10: órdenes de compra y filtro de pendientes."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.core.tests.aw_fixtures import execute_reference

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def test_anonymous_cannot_list_purchase_orders(client):
    response = client.get("/api/purchase-orders/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_list_returns_pagination_envelope_ordered_by_date(auth_client):
    response = auth_client.get("/api/purchase-orders/")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 6
    assert [row["id"] for row in body["results"]] == [3931, 3852, 2904, 4007, 4009, 1]


def test_purchase_order_row_exposes_status_total_and_units(auth_client):
    response = auth_client.get("/api/purchase-orders/", {"vendor_id": 1546})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0] == {
        "id": 4009,
        "order_date": "2013-11-09T00:00:00Z",
        "ship_date": "2013-12-04T00:00:00Z",
        "vendor": {"id": 1546, "name": "Green Lake Bike Company"},
        "status": 2,
        "status_label": "Aprobada",
        "total": "16406.50",
        "units_ordered": 1500,
        "units_received": 1500,
    }


def test_pending_filter_returns_pending_and_approved(auth_client):
    response = auth_client.get("/api/purchase-orders/", {"pending": "true"})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 4
    assert [row["id"] for row in body["results"]] == [3931, 3852, 4007, 4009]
    assert {row["status"] for row in body["results"]} == {1, 2}


def test_pending_false_returns_resolved_orders(auth_client):
    response = auth_client.get("/api/purchase-orders/", {"pending": "false"})

    assert response.status_code == 200
    body = response.json()
    assert [row["id"] for row in body["results"]] == [2904, 1]
    assert {row["status"] for row in body["results"]} == {3, 4}


def test_filter_by_status(auth_client):
    response = auth_client.get("/api/purchase-orders/", {"status": 4})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == 1
    assert body["results"][0]["status_label"] == "Completa"


def test_filter_by_vendor(auth_client):
    response = auth_client.get("/api/purchase-orders/", {"vendor_id": 1580})

    assert response.status_code == 200
    body = response.json()
    assert [row["id"] for row in body["results"]] == [3931, 3852, 2904, 1]


def test_unknown_vendor_returns_empty_list(auth_client):
    response = auth_client.get("/api/purchase-orders/", {"vendor_id": 999})

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_filter_by_optional_date_range(auth_client):
    response = auth_client.get(
        "/api/purchase-orders/",
        {"date_from": "2014-01-01", "date_to": "2014-12-31"},
    )

    assert response.status_code == 200
    body = response.json()
    assert [row["id"] for row in body["results"]] == [3931, 3852, 2904, 4007]


@pytest.mark.parametrize(
    "params,field",
    [
        ({"status": 9}, "status"),
        ({"vendor_id": 0}, "vendor_id"),
        ({"date_from": "2014-01-01"}, "date_to"),
        ({"date_to": "2014-12-31"}, "date_from"),
        ({"date_from": "2014-12-31", "date_to": "2014-01-01"}, "date_to"),
        ({"date_from": "2013-08-01", "date_to": "2014-08-02"}, "date_to"),
        ({"page": "abc"}, "page"),
    ],
)
def test_invalid_parameters_return_400(auth_client, params, field):
    response = auth_client.get("/api/purchase-orders/", params)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]


def test_pending_orders_match_reference_query(auth_client):
    expected = execute_reference(
        "06_ordenes_compra_pendientes.sql",
        [(":limite", 20)],
    )

    response = auth_client.get("/api/purchase-orders/", {"pending": "true"})
    rows = response.json()["results"]

    assert response.status_code == 200
    assert len(rows) == len(expected) == 4
    by_id = {row["id"]: row for row in rows}
    for reference in expected:
        row = by_id[reference["purchaseorderid"]]
        assert row["order_date"][:10] == str(reference["fecha_orden"])
        assert row["vendor"]["name"] == reference["proveedor"]
        assert row["status"] == reference["status"]
        assert row["status_label"].lower() == reference["estado"]
        assert Decimal(row["total"]) == reference["total"]
        assert row["units_ordered"] == reference["unidades_pedidas"]
        assert row["units_received"] == reference["unidades_recibidas"]
