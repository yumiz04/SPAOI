"""Pruebas de H13: tendencia mensual de ventas."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

QUARTER = {"date_from": "2014-04-01", "date_to": "2014-06-30"}
MONTHS = {
    "2014-04": {"date_from": "2014-04-01", "date_to": "2014-04-30"},
    "2014-05": {"date_from": "2014-05-01", "date_to": "2014-05-31"},
    "2014-06": {"date_from": "2014-06-01", "date_to": "2014-06-30"},
}


def _monthly_totals_from_sales(auth_client, extra=None):
    """Suma `/api/sales/` mes a mes para contrastar la tendencia."""
    totals = {}
    for month, period in MONTHS.items():
        response = auth_client.get("/api/sales/", {**period, **(extra or {}), "page_size": 100})
        rows = response.json()["results"]
        if rows:
            totals[month] = sum(row["units_sold"] for row in rows)
    return totals


def test_anonymous_cannot_read_trend(client):
    response = client.get("/api/sales/trend/", QUARTER)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_trend_groups_units_and_orders_by_month(auth_client):
    response = auth_client.get("/api/sales/trend/", QUARTER)

    assert response.status_code == 200
    body = response.json()
    assert body["date_from"] == "2014-04-01"
    assert body["date_to"] == "2014-06-30"
    assert body["product_id"] is None
    months = [point["month"] for point in body["results"]]
    assert months == sorted(months)
    assert all(set(point) == {"month", "units_sold", "orders"} for point in body["results"])
    assert {point["month"]: point["units_sold"] for point in body["results"]} == (
        _monthly_totals_from_sales(auth_client)
    )
    # Las unidades totales coinciden con la lista agregada del trimestre.
    quarter = auth_client.get("/api/sales/", {**QUARTER, "page_size": 100}).json()["results"]
    assert sum(point["units_sold"] for point in body["results"]) == sum(
        row["units_sold"] for row in quarter
    )


def test_trend_filters_by_product(auth_client):
    response = auth_client.get("/api/sales/trend/", {**QUARTER, "product_id": 870})

    assert response.status_code == 200
    body = response.json()
    assert body["product_id"] == 870
    assert {point["month"]: point["units_sold"] for point in body["results"]} == (
        _monthly_totals_from_sales(auth_client, {"product_id": 870})
    )
    assert sum(point["units_sold"] for point in body["results"]) == 9
    assert sum(point["orders"] for point in body["results"]) == 9


def test_period_without_sales_returns_empty_results(auth_client):
    response = auth_client.get(
        "/api/sales/trend/", {"date_from": "2010-01-01", "date_to": "2010-12-31"}
    )

    assert response.status_code == 200
    assert response.json()["results"] == []


@pytest.mark.parametrize(
    "params,field",
    [
        ({"date_to": "2014-06-30"}, "date_from"),
        ({"date_from": "2014-06-30", "date_to": "2014-06-01"}, "date_to"),
        ({"date_from": "2013-01-01", "date_to": "2014-06-30"}, "date_to"),
        ({**QUARTER, "product_id": 0}, "product_id"),
    ],
)
def test_invalid_parameters_return_400(auth_client, params, field):
    response = auth_client.get("/api/sales/trend/", params)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]
