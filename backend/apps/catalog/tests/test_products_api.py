"""Pruebas de H08: API de productos y categorías."""

from __future__ import annotations

import os
from decimal import Decimal
from pathlib import Path

import pytest
from django.db import connections

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

REFERENCE_DIR = Path(os.environ.get("SPAOI_REFERENCE_DIR", "/referencia"))
if not REFERENCE_DIR.exists():  # ejecución local sin el volumen de Compose
    REFERENCE_DIR = Path(__file__).resolve().parents[4] / "database" / "scripts" / "referencia"
REFERENCE_SQL = REFERENCE_DIR / "12_catalogo_productos.sql"


def reference_row(product_id: int) -> dict:
    """Ejecuta la consulta de referencia sustituyendo las variables de psql."""
    if not REFERENCE_SQL.exists():
        pytest.skip(f"No se encontró la consulta de referencia en {REFERENCE_SQL}")
    lines = [
        line
        for line in REFERENCE_SQL.read_text(encoding="utf-8").splitlines()
        if not line.strip().startswith("\\set")
    ]
    sql = "\n".join(lines).replace(":producto_id", "%s")
    with connections["default"].cursor() as cursor:
        cursor.execute(sql, [product_id])
        columns = [column[0] for column in cursor.description]
        row = cursor.fetchone()
    return dict(zip(columns, row, strict=True))


# --- Autenticación -----------------------------------------------------


def test_anonymous_cannot_list_products(client):
    response = client.get("/api/products/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_anonymous_cannot_view_product_detail(client):
    response = client.get("/api/products/776/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


# --- Lista y paginación ------------------------------------------------


def test_list_returns_pagination_envelope(auth_client):
    response = auth_client.get("/api/products/")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 29  # 4 productos reales + 25 sintéticos
    assert len(body["results"]) == 20  # tamaño de página por defecto
    assert body["previous"] is None
    assert body["next"] is not None


def test_page_size_and_second_page(auth_client):
    response = auth_client.get("/api/products/", {"page_size": 5, "page": 2})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 29
    assert [item["id"] for item in body["results"]] == [9002, 9003, 9004, 9005, 9006]
    assert body["previous"] is not None


def test_page_size_is_capped_at_100(auth_client):
    response = auth_client.get("/api/products/", {"page_size": 1000})

    assert response.status_code == 200
    assert len(response.json()["results"]) == 29


def test_invalid_page_returns_400(auth_client):
    response = auth_client.get("/api/products/", {"page": "abc"})

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert "page" in body["error"]["details"]


# --- Búsqueda y filtros ------------------------------------------------


def test_search_matches_name_case_insensitive(auth_client):
    response = auth_client.get("/api/products/", {"search": "mountain"})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == 776


def test_search_matches_product_number(auth_client):
    response = auth_client.get("/api/products/", {"search": "WB-H098"})

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body["results"]] == [870]


def test_filter_by_category(auth_client):
    response = auth_client.get("/api/products/", {"category_id": 4})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == 870
    assert body["results"][0]["category"] == {"id": 4, "name": "Accessories"}


def test_filter_by_subcategory(auth_client):
    response = auth_client.get("/api/products/", {"subcategory_id": 24})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == 853
    assert body["results"][0]["subcategory"] == {"id": 24, "name": "Tights"}


def test_unknown_category_returns_empty_list(auth_client):
    response = auth_client.get("/api/products/", {"category_id": 999})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 0
    assert body["results"] == []


def test_invalid_category_returns_400(auth_client):
    response = auth_client.get("/api/products/", {"category_id": "abc"})

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert "category_id" in body["error"]["details"]


# --- Detalle ------------------------------------------------------------


def test_product_detail_includes_category_and_units(auth_client):
    response = auth_client.get("/api/products/776/")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == 776
    assert body["product_number"] == "BK-M82B-42"
    assert body["name"] == "Mountain-100 Black, 42"
    assert body["category"] == {"id": 1, "name": "Bikes"}
    assert body["subcategory"] == {
        "id": 1,
        "name": "Mountain Bikes",
        "category": {"id": 1, "name": "Bikes"},
    }
    assert body["size"] == "42"
    assert body["size_unit_measure"] == {"code": "CM", "name": "Centimeter"}
    assert body["weight"] == "20.77"
    assert body["weight_unit_measure"] == {"code": "LB", "name": "US pound"}
    assert body["list_price"] == "3374.9900"
    assert body["standard_cost"] == "1898.0944"
    assert body["safety_stock_level"] == 100
    assert body["reorder_point"] == 75
    assert body["days_to_manufacture"] == 4
    assert body["product_line"] == "M"
    assert body["product_class"] == "H"
    assert body["style"] == "U"
    assert body["sell_start_date"].startswith("2011-05-31T00:00:00")
    assert body["sell_end_date"].startswith("2012-05-29T00:00:00")
    assert body["discontinued_date"] is None
    assert body["is_discontinued"] is True


def test_product_detail_without_subcategory_or_units(auth_client):
    response = auth_client.get("/api/products/1/")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "Adjustable Race"
    assert body["category"] is None
    assert body["subcategory"] is None
    assert body["size_unit_measure"] is None
    assert body["weight_unit_measure"] is None
    assert body["is_discontinued"] is False


def test_product_detail_not_found(auth_client):
    response = auth_client.get("/api/products/999999/")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


# --- Categorías ---------------------------------------------------------


def test_categories_include_subcategories(auth_client):
    response = auth_client.get("/api/categories/")

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 4
    names = [category["name"] for category in body["results"]]
    assert names == ["Accessories", "Bikes", "Clothing", "Components"]

    bikes = next(category for category in body["results"] if category["name"] == "Bikes")
    assert [subcategory["name"] for subcategory in bikes["subcategories"]] == [
        "Mountain Bikes",
        "Road Bikes",
    ]


# --- Contraste con la consulta de referencia ---------------------------


@pytest.mark.parametrize("product_id", [776, 870])
def test_detail_matches_reference_query(auth_client, product_id):
    expected = reference_row(product_id)
    response = auth_client.get(f"/api/products/{product_id}/")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == expected["productid"]
    assert body["product_number"] == expected["productnumber"].strip()
    assert body["name"] == expected["name"]
    assert body["color"] == expected["color"]
    assert body["size"] == expected["size"]
    category_name = body["category"]["name"] if body["category"] else None
    subcategory_name = body["subcategory"]["name"] if body["subcategory"] else None
    assert category_name == expected["categoria"]
    assert subcategory_name == expected["subcategoria"]
    assert Decimal(body["list_price"]) == expected["listprice"]
    assert Decimal(body["standard_cost"]) == expected["standardcost"]
    if expected["unidad_talla"] is None:
        assert body["size_unit_measure"] is None
    else:
        assert body["size_unit_measure"]["name"] == expected["unidad_talla"]
    if expected["unidad_peso"] is None:
        assert body["weight_unit_measure"] is None
    else:
        assert body["weight_unit_measure"]["name"] == expected["unidad_peso"]
    assert body["is_discontinued"] is expected["fuera_de_catalogo"]
