"""Pruebas de H10: proveedores y tiempo de entrega."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.core.tests.aw_fixtures import execute_reference

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def supplier_by_id(body: dict, vendor_id: int) -> dict:
    return next(row for row in body["results"] if row["id"] == vendor_id)


def test_anonymous_cannot_list_suppliers(client):
    response = client.get("/api/suppliers/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_list_returns_all_suppliers_ordered_by_name(auth_client):
    response = auth_client.get("/api/suppliers/")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 5
    assert [row["name"] for row in body["results"]] == [
        "Cycling Master",
        "Fitness Association",
        "Green Lake Bike Company",
        "Litware, Inc.",
        "Reliance Fitness, Inc.",
    ]


def test_supplier_row_includes_declared_and_historical_lead_time(auth_client):
    response = auth_client.get("/api/suppliers/")

    assert response.status_code == 200
    row = supplier_by_id(response.json(), 1546)
    assert row == {
        "id": 1546,
        "name": "Green Lake Bike Company",
        "account_number": "GREENLA0001",
        "credit_rating": 1,
        "preferred": True,
        "active": True,
        "product_count": 3,
        "average_lead_time_days": "45.0",
        "min_lead_time_days": 45,
        "max_lead_time_days": 45,
        "historical_average_lead_time_days": "25.0",
    }


def test_historical_lead_time_uses_order_dates(auth_client):
    response = auth_client.get("/api/suppliers/")

    assert response.status_code == 200
    body = response.json()
    litware = supplier_by_id(body, 1580)
    fitness = supplier_by_id(body, 1594)

    assert litware["average_lead_time_days"] == "17.0"
    assert litware["historical_average_lead_time_days"] == "9.0"
    assert fitness["product_count"] == 2
    assert fitness["average_lead_time_days"] == "52.5"
    assert fitness["min_lead_time_days"] == 45
    assert fitness["max_lead_time_days"] == 60
    assert fitness["historical_average_lead_time_days"] == "25.0"


def test_supplier_without_products_or_orders_has_null_metrics(auth_client):
    response = auth_client.get("/api/suppliers/")

    assert response.status_code == 200
    row = supplier_by_id(response.json(), 1502)
    assert row["product_count"] == 0
    assert row["average_lead_time_days"] is None
    assert row["min_lead_time_days"] is None
    assert row["max_lead_time_days"] is None
    assert row["historical_average_lead_time_days"] is None


def test_inactive_supplier_is_listed_and_can_be_filtered(auth_client):
    all_suppliers = auth_client.get("/api/suppliers/")
    inactive = auth_client.get("/api/suppliers/", {"active": "false"})
    active = auth_client.get("/api/suppliers/", {"active": "true"})

    assert all_suppliers.status_code == 200
    assert inactive.status_code == 200
    assert active.status_code == 200
    assert [row["id"] for row in inactive.json()["results"]] == [1614]
    assert active.json()["count"] == 4
    reliance = supplier_by_id(all_suppliers.json(), 1614)
    assert reliance["active"] is False
    assert reliance["preferred"] is False
    assert reliance["historical_average_lead_time_days"] is None


def test_search_matches_name_case_insensitive(auth_client):
    response = auth_client.get("/api/suppliers/", {"search": "BIKE"})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == 1546


def test_unknown_search_returns_empty_list(auth_client):
    response = auth_client.get("/api/suppliers/", {"search": "no-existe"})

    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert response.json()["results"] == []


@pytest.mark.parametrize(
    "params,field",
    [
        ({"active": "quizás"}, "active"),
        ({"search": "x" * 101}, "search"),
        ({"page": "abc"}, "page"),
    ],
)
def test_invalid_parameters_return_400(auth_client, params, field):
    response = auth_client.get("/api/suppliers/", params)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]


def test_declared_lead_time_matches_reference_query(auth_client):
    expected = execute_reference(
        "07_proveedores_tiempo_entrega.sql",
        [(":minimo_productos", 3), (":limite", 10)],
    )

    response = auth_client.get("/api/suppliers/")
    body = response.json()

    assert response.status_code == 200
    assert len(expected) == 2
    for reference in expected:
        row = supplier_by_id(body, reference["proveedorid"])
        assert row["name"] == reference["proveedor"]
        assert row["product_count"] == reference["productos_suministrados"]
        assert Decimal(row["average_lead_time_days"]) == reference["lead_promedio_dias"]
        assert row["min_lead_time_days"] == reference["lead_minimo_dias"]
        assert row["max_lead_time_days"] == reference["lead_maximo_dias"]
