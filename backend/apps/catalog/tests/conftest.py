"""Tablas y datos de AdventureWorks para las pruebas de catálogo.

Los modelos de ``production.*`` son ``managed = False``: ``migrate`` no los crea
y la base de prueba no contiene sus tablas. Este conftest crea el subconjunto
que usa H08 y siembra los productos reales del dump más un bloque sintético
para comprobar la paginación.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal

import pytest
from django.db import connections
from rest_framework.test import APIClient

from apps.accounts.tests.helpers import create_user
from apps.catalog.models import (
    Product,
    ProductCategory,
    ProductSubcategory,
    UnitMeasure,
)

AW_SCHEMA = "production"
MODIFIED = datetime(2014, 2, 8, 10, 1, 36, 827000, tzinfo=UTC)

# Productos reales del dump versionado. Los identificadores y valores coinciden
# con `database/scripts/referencia/12_catalogo_productos.sql`.
REAL_PRODUCTS = [
    {
        "product_id": 1,
        "name": "Adjustable Race",
        "product_number": "AR-5381",
        "make_flag": False,
        "finished_goods_flag": False,
        "color": None,
        "safety_stock_level": 1000,
        "reorder_point": 750,
        "standard_cost": Decimal("0.0000"),
        "list_price": Decimal("0.0000"),
        "size": None,
        "size_unit_measure_id": None,
        "weight": None,
        "weight_unit_measure_id": None,
        "days_to_manufacture": 0,
        "product_line": None,
        "product_class": None,
        "style": None,
        "product_subcategory_id": None,
        "sell_start_date": datetime(2008, 4, 30, tzinfo=UTC),
        "sell_end_date": None,
        "discontinued_date": None,
    },
    {
        "product_id": 776,
        "name": "Mountain-100 Black, 42",
        "product_number": "BK-M82B-42",
        "make_flag": True,
        "finished_goods_flag": True,
        "color": "Black",
        "safety_stock_level": 100,
        "reorder_point": 75,
        "standard_cost": Decimal("1898.0944"),
        "list_price": Decimal("3374.9900"),
        "size": "42",
        "size_unit_measure_id": "CM",
        "weight": Decimal("20.77"),
        "weight_unit_measure_id": "LB",
        "days_to_manufacture": 4,
        "product_line": "M ",
        "product_class": "H ",
        "style": "U ",
        "product_subcategory_id": 1,
        "sell_start_date": datetime(2011, 5, 31, tzinfo=UTC),
        "sell_end_date": datetime(2012, 5, 29, tzinfo=UTC),
        "discontinued_date": None,
    },
    {
        "product_id": 853,
        "name": "Women's Tights, M",
        "product_number": "TG-W091-M",
        "make_flag": False,
        "finished_goods_flag": True,
        "color": "Black",
        "safety_stock_level": 4,
        "reorder_point": 3,
        "standard_cost": Decimal("30.9334"),
        "list_price": Decimal("74.9900"),
        "size": "M",
        "size_unit_measure_id": None,
        "weight": None,
        "weight_unit_measure_id": None,
        "days_to_manufacture": 0,
        "product_line": "S ",
        "product_class": None,
        "style": "W ",
        "product_subcategory_id": 24,
        "sell_start_date": datetime(2012, 5, 30, tzinfo=UTC),
        "sell_end_date": datetime(2013, 5, 29, tzinfo=UTC),
        "discontinued_date": None,
    },
    {
        "product_id": 870,
        "name": "Water Bottle - 30 oz.",
        "product_number": "WB-H098",
        "make_flag": False,
        "finished_goods_flag": True,
        "color": None,
        "safety_stock_level": 4,
        "reorder_point": 3,
        "standard_cost": Decimal("1.8663"),
        "list_price": Decimal("4.9900"),
        "size": None,
        "size_unit_measure_id": None,
        "weight": None,
        "weight_unit_measure_id": None,
        "days_to_manufacture": 0,
        "product_line": "S ",
        "product_class": None,
        "style": None,
        "product_subcategory_id": 28,
        "sell_start_date": datetime(2013, 5, 30, tzinfo=UTC),
        "sell_end_date": None,
        "discontinued_date": None,
    },
]

SYNTHETIC_PRODUCTS = 25


def _create_adventureworks_tables() -> None:
    connection = connections["default"]
    with connection.cursor() as cursor:
        cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{AW_SCHEMA}"')
    with connection.schema_editor() as editor:
        for model in (UnitMeasure, ProductCategory, ProductSubcategory, Product):
            editor.create_model(model)


def _seed_catalog() -> None:
    UnitMeasure.objects.using("default").bulk_create(
        [
            UnitMeasure(code="CM", name="Centimeter", modified_date=MODIFIED),
            UnitMeasure(code="LB", name="US pound", modified_date=MODIFIED),
        ]
    )
    ProductCategory.objects.using("default").bulk_create(
        [
            ProductCategory(category_id=1, name="Bikes"),
            ProductCategory(category_id=2, name="Components"),
            ProductCategory(category_id=3, name="Clothing"),
            ProductCategory(category_id=4, name="Accessories"),
        ]
    )
    ProductSubcategory.objects.using("default").bulk_create(
        [
            ProductSubcategory(subcategory_id=1, category_id=1, name="Mountain Bikes"),
            ProductSubcategory(subcategory_id=2, category_id=1, name="Road Bikes"),
            ProductSubcategory(subcategory_id=24, category_id=3, name="Tights"),
            ProductSubcategory(subcategory_id=28, category_id=4, name="Bottles and Cages"),
        ]
    )

    products = [Product(**row, modified_date=MODIFIED) for row in REAL_PRODUCTS]
    for index in range(1, SYNTHETIC_PRODUCTS + 1):
        products.append(
            Product(
                product_id=9000 + index,
                name=f"Producto sintético {index:02d}",
                product_number=f"SYN-{index:04d}",
                make_flag=False,
                finished_goods_flag=True,
                color=None,
                safety_stock_level=10,
                reorder_point=5,
                standard_cost=Decimal("5.0000"),
                list_price=Decimal("10.0000"),
                size=None,
                size_unit_measure_id=None,
                weight=None,
                weight_unit_measure_id=None,
                days_to_manufacture=0,
                product_line=None,
                product_class=None,
                style=None,
                product_subcategory_id=None,
                sell_start_date=datetime(2014, 1, 1, tzinfo=UTC),
                sell_end_date=None,
                discontinued_date=None,
                modified_date=MODIFIED,
            )
        )
    Product.objects.using("default").bulk_create(products)


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Crea y siembra las tablas de AdventureWorks antes de las pruebas."""
    with django_db_blocker.unblock():
        _create_adventureworks_tables()
        _seed_catalog()
    yield


@pytest.fixture
def client():
    return APIClient()


@pytest.fixture
def user():
    return create_user("analista")


@pytest.fixture
def auth_client(client, user):
    client.force_login(user)
    return client
