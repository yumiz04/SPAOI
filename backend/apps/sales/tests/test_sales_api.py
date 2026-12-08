"""Pruebas de H10: ventas agregadas por producto y periodo."""

from __future__ import annotations

from decimal import Decimal

import pytest

from apps.core.tests.aw_fixtures import execute_reference

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

QUARTER = {"date_from": "2014-04-01", "date_to": "2014-06-30"}
JUNE = {"date_from": "2014-06-01", "date_to": "2014-06-30"}


def test_anonymous_cannot_list_sales(client):
    response = client.get("/api/sales/", QUARTER)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_list_returns_pagination_envelope_and_orders_by_units(auth_client):
    response = auth_client.get("/api/sales/", QUARTER)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 3
    assert body["previous"] is None
    assert body["next"] is None
    assert [row["product"]["id"] for row in body["results"]] == [870, 9007, 9008]
    assert [row["units_sold"] for row in body["results"]] == [9, 5, 3]


def test_sales_row_exposes_product_units_orders_and_amount(auth_client):
    response = auth_client.get("/api/sales/", QUARTER)

    assert response.status_code == 200
    first = response.json()["results"][0]
    assert first == {
        "product": {"id": 870, "product_number": "WB-H098", "name": "Water Bottle - 30 oz."},
        "units_sold": 9,
        "orders": 9,
        "line_amount": "44.91",
    }


def test_filter_by_product(auth_client):
    response = auth_client.get("/api/sales/", {**QUARTER, "product_id": 9007})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["units_sold"] == 5
    assert body["results"][0]["line_amount"] == "50.00"


def test_product_without_sales_returns_empty_list(auth_client):
    response = auth_client.get("/api/sales/", {**QUARTER, "product_id": 776})

    assert response.status_code == 200
    assert response.json()["count"] == 0
    assert response.json()["results"] == []


def test_period_without_data_returns_empty_list(auth_client):
    response = auth_client.get(
        "/api/sales/",
        {"date_from": "2013-01-01", "date_to": "2013-12-31"},
    )

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_date_range_is_inclusive_on_both_ends(auth_client):
    single_day = auth_client.get(
        "/api/sales/",
        {"date_from": "2014-06-29", "date_to": "2014-06-29"},
    )
    last_day = auth_client.get(
        "/api/sales/",
        {"date_from": "2014-06-30", "date_to": "2014-06-30"},
    )

    assert single_day.status_code == 200
    assert single_day.json()["results"][0]["units_sold"] == 3
    assert last_day.status_code == 200
    assert last_day.json()["count"] == 3


def test_page_size_and_second_page(auth_client):
    response = auth_client.get("/api/sales/", {**QUARTER, "page_size": 2, "page": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert [row["product"]["id"] for row in body["results"]] == [9008]
    assert body["previous"] is not None
    assert body["next"] is None


def test_page_size_is_capped_at_100(auth_client):
    response = auth_client.get("/api/sales/", {**QUARTER, "page_size": 1000})

    assert response.status_code == 200
    assert len(response.json()["results"]) == 3


@pytest.mark.parametrize(
    "params,field",
    [
        ({"date_to": "2014-06-30"}, "date_from"),
        ({"date_from": "2014-04-01"}, "date_to"),
        ({**QUARTER, "product_id": 0}, "product_id"),
        ({**QUARTER, "date_from": "2014-13-01"}, "date_from"),
        ({**QUARTER, "date_to": "no-es-fecha"}, "date_to"),
        ({"date_from": "2014-06-30", "date_to": "2014-04-01"}, "date_to"),
        ({"date_from": "2013-08-01", "date_to": "2014-08-02"}, "date_to"),
        ({**QUARTER, "page": "abc"}, "page"),
    ],
)
def test_invalid_parameters_return_400(auth_client, params, field):
    response = auth_client.get("/api/sales/", params)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]


def test_period_of_366_days_is_accepted(auth_client):
    response = auth_client.get(
        "/api/sales/",
        {"date_from": "2013-08-02", "date_to": "2014-08-02"},
    )

    assert response.status_code == 200


def test_367_day_period_is_rejected(auth_client):
    response = auth_client.get(
        "/api/sales/",
        {"date_from": "2013-08-01", "date_to": "2014-08-02"},
    )

    assert response.status_code == 400
    details = response.json()["error"]["details"]
    assert "El periodo máximo es de 366 días." in details["date_to"]


def test_sales_match_reference_query(auth_client):
    expected = execute_reference(
        "05_top_vendidos_trimestre.sql",
        [
            (":'desde'", "2014-04-01"),
            (":'hasta'", "2014-07-01"),
            (":limite", 10),
        ],
    )

    response = auth_client.get("/api/sales/", QUARTER)
    rows = response.json()["results"]

    assert response.status_code == 200
    assert len(rows) == len(expected) == 3
    for row, reference in zip(rows, expected, strict=True):
        assert row["product"]["id"] == reference["productid"]
        assert row["product"]["name"] == reference["name"]
        assert row["units_sold"] == reference["unidades_vendidas"]
        assert row["orders"] == reference["pedidos"]
        assert Decimal(row["line_amount"]) == reference["importe_lineas"]
