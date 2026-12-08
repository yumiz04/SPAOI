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
from apps.purchasing.models import PurchaseOrderDetail, PurchaseOrderHeader, ShipMethod
from apps.sales.models import SalesOrderDetail, SalesOrderHeader
from apps.suppliers.models import ProductVendor, Vendor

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
    ShipMethod,
    Vendor,
    ProductVendor,
    PurchaseOrderHeader,
    PurchaseOrderDetail,
    SalesOrderHeader,
    SalesOrderDetail,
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

# --- Compras y proveedores ------------------------------------------------

# Los 5 métodos de envío reales de purchasing.shipmethod.
SHIP_METHODS = [
    (1, "XRQ - TRUCK GROUND", "3.95", "0.99"),
    (2, "ZY - EXPRESS", "9.95", "1.99"),
    (3, "OVERSEAS - DELUXE", "29.95", "2.99"),
    (4, "OVERNIGHT J-FAST", "21.95", "1.29"),
    (5, "CARGO TRANSPORT 5", "8.99", "1.49"),
]

# Proveedores reales (purchasing.vendor). 1502 no tiene enlaces de producto y
# 1614 está inactivo: sirven para probar las métricas nulas y el filtro.
# (id, cuenta, nombre, crédito, preferente, activo, url)
VENDORS = [
    (1502, "CYCLING0001", "Cycling Master", 1, True, True, None),
    (1546, "GREENLA0001", "Green Lake Bike Company", 1, True, True, None),
    (1580, "LITWARE0001", "Litware, Inc.", 1, True, True, "www.litwareinc.com/"),
    (1594, "FITNESS0001", "Fitness Association", 1, True, True, None),
    (1614, "RELIANCE0001", "Reliance Fitness, Inc.", 2, False, False, None),
]

# (producto, proveedor, lead declarado, precio, último costo, última recepción,
#  mínimo, máximo, en pedido, unidad)
PRODUCT_VENDORS = [
    (870, 1546, 45, "1.87", "1.87", "2013-12-09", 500, 2500, 1500, "EA"),
    (9001, 1546, 45, "5.00", "5.00", None, 10, 100, 0, "EA"),
    (9002, 1546, 45, "5.00", "5.00", None, 10, 100, 0, "EA"),
    (1, 1580, 17, "47.87", "50.2635", "2011-08-29", 1, 5, 3, "CS"),
    (853, 1594, 60, "32.35", "30.94", "2014-05-14", 500, 8000, 750, "EA"),
    (9003, 1594, 45, "5.00", "5.00", None, 10, 100, 0, "EA"),
    (9004, 1614, 19, "45.31", "47.5755", "2011-08-28", 1, 5, None, "CTN"),
    (9005, 1614, 19, "45.31", "47.5755", "2011-08-28", 1, 5, None, "CTN"),
    (9006, 1614, 19, "45.31", "47.5755", "2011-08-28", 1, 5, None, "CTN"),
]

# Órdenes de compra reales. Estados: 1 pendiente, 2 aprobada, 3 rechazada,
# 4 completa. Todas tienen shipdate, que es lo que permite el lead time real.
# (id, revisión, estado, proveedor, envío, fecha orden, fecha envío, subtotal,
#  impuesto, flete)
PURCHASE_ORDERS = [
    (1, 4, 4, 1580, 3, "2011-04-16", "2011-04-25", "201.04", "16.0832", "5.026"),
    (2904, 4, 3, 1580, 5, "2014-05-13", "2014-05-22", "150.7905", "12.0632", "3.7698"),
    (3852, 4, 1, 1580, 5, "2014-07-25", "2014-08-03", "150.7905", "12.0632", "3.7698"),
    (3931, 4, 1, 1580, 5, "2014-07-30", "2014-08-08", "150.7905", "12.0632", "3.7698"),
    (4007, 14, 2, 1594, 3, "2014-03-01", "2014-03-26", "554020", "44321.6", "11080.4"),
    (4009, 9, 2, 1546, 3, "2013-11-09", "2013-12-04", "14915", "1193.2", "298.3"),
]

# Una línea representativa por orden, con productos del catálogo de prueba.
# (orden, línea, vencimiento, cantidad, producto, precio, recibido, rechazado)
PURCHASE_LINES = [
    (1, 1, "2011-04-30", 4, 1, "50.26", "3.00", "0.00"),
    (2904, 6427, "2014-05-27", 3, 1, "50.2635", "3.00", "3.00"),
    (3852, 8477, "2014-08-08", 3, 1, "50.2635", "3.00", "0.00"),
    (3931, 8640, "2014-08-13", 3, 1, "50.2635", "3.00", "0.00"),
    (4007, 8811, "2014-05-14", 750, 853, "30.94", "750.00", "0.00"),
    (4009, 8831, "2013-12-09", 1500, 870, "1.87", "1500.00", "0.00"),
]

# --- Ventas ---------------------------------------------------------------

# Pedidos reales que incluyen el producto 870 entre abril y junio de 2014.
# (id, revisión, fecha orden, vencimiento, fecha envío, estado, online, cliente,
#  vendedor, territorio, envío, tipo de cambio, subtotal, impuesto, flete, total)
SALES_ORDERS = [
    (
        69659,
        8,
        "2014-04-01",
        "2014-04-13",
        "2014-04-08",
        5,
        True,
        11974,
        None,
        4,
        1,
        None,
        "38.47",
        "3.0776",
        "0.9618",
        "42.5094",
    ),
    (
        69662,
        8,
        "2014-04-01",
        "2014-04-13",
        "2014-04-08",
        5,
        True,
        28721,
        None,
        9,
        1,
        11766,
        "39.98",
        "3.1984",
        "0.9995",
        "44.1779",
    ),
    (
        69679,
        8,
        "2014-04-01",
        "2014-04-13",
        "2014-04-08",
        5,
        True,
        21420,
        None,
        4,
        1,
        None,
        "78.48",
        "6.2784",
        "1.962",
        "86.7204",
    ),
    (
        75077,
        8,
        "2014-06-29",
        "2014-07-11",
        "2014-07-06",
        5,
        True,
        16370,
        None,
        6,
        1,
        None,
        "77.92",
        "6.2336",
        "1.948",
        "86.1016",
    ),
    (
        75078,
        8,
        "2014-06-29",
        "2014-07-11",
        "2014-07-06",
        5,
        True,
        22341,
        None,
        1,
        1,
        None,
        "73.96",
        "5.9168",
        "1.849",
        "81.7258",
    ),
    (
        75079,
        8,
        "2014-06-29",
        "2014-07-11",
        "2014-07-06",
        5,
        True,
        12939,
        None,
        6,
        1,
        None,
        "68.49",
        "5.4792",
        "1.7123",
        "75.6815",
    ),
    (
        75100,
        8,
        "2014-06-30",
        "2014-07-12",
        "2014-07-07",
        5,
        True,
        13350,
        None,
        6,
        1,
        None,
        "78.48",
        "6.2784",
        "1.962",
        "86.7204",
    ),
    (
        75103,
        8,
        "2014-06-30",
        "2014-07-12",
        "2014-07-07",
        5,
        True,
        18529,
        None,
        5,
        1,
        None,
        "39.98",
        "3.1984",
        "0.9995",
        "44.1779",
    ),
    (
        75104,
        8,
        "2014-06-30",
        "2014-07-12",
        "2014-07-07",
        5,
        True,
        17151,
        None,
        1,
        1,
        None,
        "12.94",
        "1.0352",
        "0.3235",
        "14.2987",
    ),
]

# Sólo se siembran las líneas de producto 870 de esos pedidos y dos líneas
# sintéticas adicionales para probar el orden y la paginación del agregado.
# (pedido, línea, producto, cantidad, precio, descuento)
SALES_LINES = [
    (69659, 105261, 870, 1, "4.99", "0"),
    (69662, 105265, 870, 1, "4.99", "0"),
    (69679, 105308, 870, 1, "4.99", "0"),
    (75077, 121205, 870, 1, "4.99", "0"),
    (75078, 121209, 870, 1, "4.99", "0"),
    (75079, 121212, 870, 1, "4.99", "0"),
    (75100, 121260, 870, 1, "4.99", "0"),
    (75103, 121266, 870, 1, "4.99", "0"),
    (75104, 121268, 870, 1, "4.99", "0"),
    (75104, 121269, 9007, 5, "10.00", "0"),
    (75104, 121270, 9008, 3, "10.00", "0"),
]


def _schemas(models: tuple[type, ...]) -> set[str]:
    """Esquemas PostgreSQL que usan las tablas ``"esquema"."tabla"`` indicadas."""
    names = {AW_SCHEMA}
    for model in models:
        table = model._meta.db_table
        if table.startswith('"'):
            names.add(table.split('"')[1])
    return names


def create_adventureworks_tables() -> None:
    """Crea los esquemas y las tablas AW que necesitan las pruebas."""
    connection = connections["default"]
    with connection.cursor() as cursor:
        for schema in sorted(_schemas(AW_MODELS)):
            cursor.execute(f'CREATE SCHEMA IF NOT EXISTS "{schema}"')
    with connection.schema_editor() as editor:
        for model in AW_MODELS:
            editor.create_model(model)


def seed_adventureworks() -> None:
    """Siembra catálogo, inventario, movimientos, compras y ventas."""
    seed_catalog()
    seed_inventory()
    seed_movements()
    seed_purchasing()
    seed_sales()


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


def _timestamp(value: str) -> datetime:
    """Convierte una fecha ISO del dump a ``datetime`` UTC con zona."""
    return datetime.fromisoformat(value).replace(tzinfo=UTC)


def seed_purchasing() -> None:
    """Métodos de envío, proveedores, enlaces producto–proveedor y compras."""
    ShipMethod.objects.using("default").bulk_create(
        [
            ShipMethod(
                ship_method_id=ship_method_id,
                name=name,
                ship_base=Decimal(ship_base),
                ship_rate=Decimal(ship_rate),
                modified_date=MODIFIED,
            )
            for ship_method_id, name, ship_base, ship_rate in SHIP_METHODS
        ]
    )
    Vendor.objects.using("default").bulk_create(
        [
            Vendor(
                vendor_id=vendor_id,
                account_number=account_number,
                name=name,
                credit_rating=credit_rating,
                preferred_vendor_status=preferred,
                active_flag=active,
                purchasing_web_service_url=url,
                modified_date=MODIFIED,
            )
            for vendor_id, account_number, name, credit_rating, preferred, active, url in VENDORS
        ]
    )
    ProductVendor.objects.using("default").bulk_create(
        [
            ProductVendor(
                product_id=product_id,
                vendor_id=vendor_id,
                average_lead_time=lead_time,
                standard_price=Decimal(standard_price),
                last_receipt_cost=Decimal(last_receipt_cost) if last_receipt_cost else None,
                last_receipt_date=_timestamp(last_receipt_date) if last_receipt_date else None,
                min_order_qty=min_order_qty,
                max_order_qty=max_order_qty,
                on_order_qty=on_order_qty,
                unit_measure_code=unit_measure_code,
                modified_date=MODIFIED,
            )
            for (
                product_id,
                vendor_id,
                lead_time,
                standard_price,
                last_receipt_cost,
                last_receipt_date,
                min_order_qty,
                max_order_qty,
                on_order_qty,
                unit_measure_code,
            ) in PRODUCT_VENDORS
        ]
    )
    PurchaseOrderHeader.objects.using("default").bulk_create(
        [
            PurchaseOrderHeader(
                purchase_order_id=purchase_order_id,
                revision_number=revision_number,
                status=status,
                vendor_id=vendor_id,
                ship_method_id=ship_method_id,
                order_date=_timestamp(order_date),
                ship_date=_timestamp(ship_date),
                subtotal=Decimal(subtotal),
                tax_amount=Decimal(tax_amount),
                freight=Decimal(freight),
                modified_date=MODIFIED,
            )
            for (
                purchase_order_id,
                revision_number,
                status,
                vendor_id,
                ship_method_id,
                order_date,
                ship_date,
                subtotal,
                tax_amount,
                freight,
            ) in PURCHASE_ORDERS
        ]
    )
    PurchaseOrderDetail.objects.using("default").bulk_create(
        [
            PurchaseOrderDetail(
                purchase_order_id=purchase_order_id,
                purchase_order_detail_id=purchase_order_detail_id,
                due_date=_timestamp(due_date),
                order_qty=order_qty,
                product_id=product_id,
                unit_price=Decimal(unit_price),
                received_qty=Decimal(received_qty),
                rejected_qty=Decimal(rejected_qty),
            )
            for (
                purchase_order_id,
                purchase_order_detail_id,
                due_date,
                order_qty,
                product_id,
                unit_price,
                received_qty,
                rejected_qty,
            ) in PURCHASE_LINES
        ]
    )


def seed_sales() -> None:
    """Pedidos de venta reales y sus líneas del producto 870."""
    SalesOrderHeader.objects.using("default").bulk_create(
        [
            SalesOrderHeader(
                sales_order_id=sales_order_id,
                revision_number=revision_number,
                order_date=_timestamp(order_date),
                due_date=_timestamp(due_date),
                ship_date=_timestamp(ship_date),
                status=status,
                online_order_flag=online_order,
                customer_id=customer_id,
                salesperson_id=salesperson_id,
                territory_id=territory_id,
                ship_method_id=ship_method_id,
                currency_rate_id=currency_rate_id,
                subtotal=Decimal(subtotal),
                tax_amount=Decimal(tax_amount),
                freight=Decimal(freight),
                total_due=Decimal(total_due),
                modified_date=MODIFIED,
            )
            for (
                sales_order_id,
                revision_number,
                order_date,
                due_date,
                ship_date,
                status,
                online_order,
                customer_id,
                salesperson_id,
                territory_id,
                ship_method_id,
                currency_rate_id,
                subtotal,
                tax_amount,
                freight,
                total_due,
            ) in SALES_ORDERS
        ]
    )
    SalesOrderDetail.objects.using("default").bulk_create(
        [
            SalesOrderDetail(
                sales_order_id=sales_order_id,
                sales_order_detail_id=sales_order_detail_id,
                product_id=product_id,
                order_qty=order_qty,
                unit_price=Decimal(unit_price),
                unit_price_discount=Decimal(unit_price_discount),
            )
            for (
                sales_order_id,
                sales_order_detail_id,
                product_id,
                order_qty,
                unit_price,
                unit_price_discount,
            ) in SALES_LINES
        ]
    )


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
