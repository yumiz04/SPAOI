"""Tablas y datos de AdventureWorks compartidos por las pruebas.

Los modelos de los esquemas originales son ``managed = False``: ``migrate`` no
los crea y la base de prueba no contiene sus tablas. Este módulo crea el
subconjunto que usan las pruebas y siembra filas reales del dump versionado.

Lo invoca ``backend/conftest.py`` una sola vez por sesión, antes de las
pruebas. Al añadir una app que consulte AdventureWorks, amplía ``AW_MODELS`` y
sus datos aquí en lugar de duplicar ``CREATE TABLE`` en cada conftest.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from django.db import connections

from apps.catalog.models import (
    Product,
    ProductCategory,
    ProductSubcategory,
    UnitMeasure,
)
from apps.inventory.models import Location, ProductInventory, TransactionHistory

AW_SCHEMA = "production"
MODIFIED = datetime(2014, 2, 8, 10, 1, 36, 827000, tzinfo=UTC)

REFERENCE_DIR = Path("/referencia")

# Orden de creación: primero las tablas referenciadas por claves foráneas.
AW_MODELS = (
    UnitMeasure,
    ProductCategory,
    ProductSubcategory,
    Product,
    Location,
    ProductInventory,
    TransactionHistory,
)

# Las 14 ubicaciones reales de production.location.
LOCATIONS = [
    (1, "Tool Crib", "0", "0.00"),
    (2, "Sheet Metal Racks", "0", "0.00"),
    (3, "Paint Shop", "0", "0.00"),
    (4, "Paint Storage", "0", "0.00"),
    (5, "Metal Storage", "0", "0.00"),
    (6, "Miscellaneous Storage", "0", "0.00"),
    (7, "Finished Goods Storage", "0", "0.00"),
    (10, "Frame Forming", "22.5", "96.00"),
    (20, "Frame Welding", "25", "108.00"),
    (30, "Debur and Polish", "14.5", "120.00"),
    (40, "Paint", "15.75", "120.00"),
    (45, "Specialized Paint", "18", "80.00"),
    (50, "Subassembly", "12.25", "120.00"),
    (60, "Final Assembly", "12.25", "120.00"),
]

# Productos reales del dump versionado. Los valores coinciden con
# `database/scripts/referencia/12_catalogo_productos.sql`.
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

# Filas reales de production.productinventory para esos productos.
INVENTORY_ROWS = [
    (1, 1, "A", 1, 408, datetime(2014, 8, 8, tzinfo=UTC)),
    (1, 6, "B", 5, 324, datetime(2014, 8, 8, tzinfo=UTC)),
    (1, 50, "A", 5, 353, datetime(2014, 8, 8, tzinfo=UTC)),
    (776, 7, "N/A", 0, 78, datetime(2011, 5, 1, tzinfo=UTC)),
    (776, 60, "N/A", 0, 116, datetime(2011, 5, 1, tzinfo=UTC)),
    (853, 7, "N/A", 0, 0, datetime(2012, 4, 30, tzinfo=UTC)),
    (870, 7, "N/A", 0, 252, datetime(2013, 4, 30, tzinfo=UTC)),
]

# Movimientos reales del producto 870 en junio de 2014 (todos salidas por
# venta). La tabla no guarda ubicación ni saldo.
MOVEMENTS = [
    (209411, "2014-06-01", 74204, 1),
    (209412, "2014-06-01", 74205, 1),
    (209423, "2014-06-01", 74210, 4),
    (209583, "2014-06-02", 74223, 3),
    (209593, "2014-06-02", 74228, 2),
    (209597, "2014-06-02", 74230, 1),
    (209598, "2014-06-02", 74231, 1),
    (209604, "2014-06-02", 74234, 3),
    (212292, "2014-06-29", 75078, 2),
    (212295, "2014-06-29", 75079, 1),
    (212377, "2014-06-30", 75100, 2),
    (212384, "2014-06-30", 75103, 1),
    (212385, "2014-06-30", 75104, 1),
]


def create_adventureworks_tables() -> None:
    """Crea el esquema y las tablas AW que necesitan las pruebas."""
    connection = connections["default"]
    with connection.cursor() as cursor:
        cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{AW_SCHEMA}"')
    with connection.schema_editor() as editor:
        for model in AW_MODELS:
            editor.create_model(model)


def seed_adventureworks() -> None:
    """Siembra catálogo, ubicaciones, existencias y movimientos."""
    seed_catalog()
    seed_inventory()
    seed_movements()


def seed_catalog() -> None:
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


def seed_inventory() -> None:
    Location.objects.using("default").bulk_create(
        [
            Location(
                location_id=location_id,
                name=name,
                cost_rate=Decimal(cost_rate),
                availability=Decimal(availability),
                modified_date=datetime(2008, 4, 30, tzinfo=UTC),
            )
            for location_id, name, cost_rate, availability in LOCATIONS
        ]
    )
    rows = []
    for product_id, location_id, shelf, bin_number, quantity, modified_date in INVENTORY_ROWS:
        rows.append(
            ProductInventory(
                product_id=product_id,
                location_id=location_id,
                shelf=shelf,
                bin=bin_number,
                quantity=quantity,
                modified_date=modified_date,
            )
        )
    ProductInventory.objects.using("default").bulk_create(rows)


def seed_movements() -> None:
    rows = []
    for transaction_id, transaction_date, order_id, order_line_id in MOVEMENTS:
        movement_date = datetime.fromisoformat(transaction_date).replace(tzinfo=UTC)
        rows.append(
            TransactionHistory(
                transaction_id=transaction_id,
                product_id=870,
                reference_order_id=order_id,
                reference_order_line_id=order_line_id,
                transaction_date=movement_date,
                transaction_type=TransactionHistory.TransactionType.SALE,
                quantity=1,
                actual_cost=Decimal("4.99"),
                modified_date=movement_date,
            )
        )
    TransactionHistory.objects.using("default").bulk_create(rows)


def load_reference(name: str) -> str:
    """Devuelve el texto de una consulta de referencia de ``database/scripts``.

    En Compose el directorio se monta en ``/referencia``; fuera de Docker se
    resuelve desde la raíz del repositorio.
    """
    base = REFERENCE_DIR
    if not base.exists():
        base = Path(__file__).resolve().parents[4] / "database" / "scripts" / "referencia"
    return (base / name).read_text(encoding="utf-8")


def execute_reference(name: str, substitutions: list[tuple[str, object]]) -> list[dict]:
    """Ejecuta una consulta de referencia sustituyendo las variables de psql.

    Cada tupla de ``substitutions`` indica el placeholder tal como aparece en el
    archivo (``:producto_id``, ``:'desde'``…) y el valor que se pasa como
    parámetro. Se eliminan las líneas ``\\set``.
    """
    lines = [
        line for line in load_reference(name).splitlines() if not line.strip().startswith("\\set")
    ]
    sql = "\n".join(lines)
    params: list[object] = []
    for placeholder, value in substitutions:
        sql = sql.replace(placeholder, "%s")
        params.append(value)
    with connections["default"].cursor() as cursor:
        cursor.execute(sql, params)
        columns = [column[0] for column in cursor.description]
        return [dict(zip(columns, row, strict=True)) for row in cursor.fetchall()]
