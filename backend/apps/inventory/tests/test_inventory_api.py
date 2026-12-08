"""Pruebas de H09: existencias por producto y ubicación."""

from __future__ import annotations

import pytest

from apps.core.tests.aw_fixtures import execute_reference

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def test_anonymous_cannot_list_inventory(client):
    response = client.get("/api/inventory/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_list_returns_pagination_envelope(auth_client):
    response = auth_client.get("/api/inventory/")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 7  # 7 filas reales de productinventory
    assert len(body["results"]) == 7
    assert body["previous"] is None
    assert body["next"] is None


def test_inventory_row_includes_product_location_and_shelf(auth_client):
    response = auth_client.get("/api/inventory/", {"product_id": 776})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    first = body["results"][0]
    assert first == {
        "product": {"id": 776, "product_number": "BK-M82B-42", "name": "Mountain-100 Black, 42"},
        "location": {"id": 7, "name": "Finished Goods Storage"},
        "quantity": 78,
        "shelf": "N/A",
        "bin": 0,
        "modified_date": first["modified_date"],
    }
    assert body["results"][1]["location"] == {"id": 60, "name": "Final Assembly"}
    assert body["results"][1]["quantity"] == 116


def test_filter_by_location(auth_client):
    response = auth_client.get("/api/inventory/", {"location_id": 7})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 3
    assert [row["product"]["id"] for row in body["results"]] == [776, 853, 870]
    assert [row["quantity"] for row in body["results"]] == [78, 0, 252]


def test_filter_by_product_and_location(auth_client):
    response = auth_client.get("/api/inventory/", {"product_id": 1, "location_id": 50})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["quantity"] == 353
    assert body["results"][0]["location"]["name"] == "Subassembly"


def test_rows_with_zero_quantity_are_included(auth_client):
    response = auth_client.get("/api/inventory/", {"product_id": 853})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["quantity"] == 0
    assert body["results"][0]["location"]["name"] == "Finished Goods Storage"


def test_product_without_inventory_rows_returns_empty_list(auth_client):
    response = auth_client.get("/api/inventory/", {"product_id": 9001})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 0
    assert body["results"] == []


def test_unknown_product_returns_empty_list(auth_client):
    response = auth_client.get("/api/inventory/", {"product_id": 999999})

    assert response.status_code == 200
    assert response.json()["count"] == 0


def test_unknown_location_returns_empty_list(auth_client):
    response = auth_client.get("/api/inventory/", {"location_id": 999})

    assert response.status_code == 200
    assert response.json()["count"] == 0


@pytest.mark.parametrize(
    "params,field",
    [
        ({"product_id": "abc"}, "product_id"),
        ({"product_id": 0}, "product_id"),
        ({"location_id": "abc"}, "location_id"),
        ({"location_id": 0}, "location_id"),
        ({"page": "abc"}, "page"),
    ],
)
def test_invalid_parameters_return_400(auth_client, params, field):
    response = auth_client.get("/api/inventory/", params)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]


def test_inventory_matches_reference_total_and_locations(auth_client):
    total = execute_reference("01_existencias_producto.sql", [(":producto_id", 776)])[0]
    locations = execute_reference("02_ubicaciones_producto.sql", [(":producto_id", 776)])

    response = auth_client.get("/api/inventory/", {"product_id": 776})
    rows = response.json()["results"]

    assert response.status_code == 200
    assert sum(row["quantity"] for row in rows) == total["unidades_disponibles"]
    # La consulta 02 sólo devuelve ubicaciones con cantidad > 0; el endpoint
    # incluye además la fila con 0 si existiera, así que se compara el subconjunto.
    with_stock = {row["location"]["name"]: row["quantity"] for row in rows if row["quantity"] > 0}
    assert with_stock == {row["ubicacion"]: row["unidades"] for row in locations}
    assert sum(with_stock.values()) == total["unidades_disponibles"]
