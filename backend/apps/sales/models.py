from __future__ import annotations

from django.db import models

from apps.core.models import AdventureWorksModel

MONEY = {"max_digits": 19, "decimal_places": 4}


class SalesOrderHeader(AdventureWorksModel):
    """Cabecera de pedido de venta (sales.salesorderheader).

    Todos los pedidos del conjunto están en estado 5 (enviado): es un
    histórico cerrado, útil para demanda, no para operación en vivo.
    """

    sales_order_id = models.IntegerField(primary_key=True, db_column="salesorderid")
    revision_number = models.SmallIntegerField(db_column="revisionnumber")
    order_date = models.DateTimeField(db_column="orderdate")
    due_date = models.DateTimeField(db_column="duedate")
    ship_date = models.DateTimeField(null=True, blank=True, db_column="shipdate")
    status = models.SmallIntegerField(db_column="status")
    online_order_flag = models.BooleanField(db_column="onlineorderflag")
    customer_id = models.IntegerField(db_column="customerid")
    salesperson_id = models.IntegerField(null=True, blank=True, db_column="salespersonid")
    territory_id = models.IntegerField(null=True, blank=True, db_column="territoryid")
    ship_method = models.ForeignKey(
        "purchasing.ShipMethod",
        db_column="shipmethodid",
        on_delete=models.DO_NOTHING,
        related_name="sales_orders",
    )
    currency_rate_id = models.IntegerField(null=True, blank=True, db_column="currencyrateid")
    subtotal = models.DecimalField(db_column="subtotal", **MONEY)
    tax_amount = models.DecimalField(db_column="taxamt", **MONEY)
    freight = models.DecimalField(db_column="freight", **MONEY)
    total_due = models.DecimalField(db_column="totaldue", null=True, blank=True, **MONEY)
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"sales"."salesorderheader"'
        verbose_name = "pedido de venta"
        verbose_name_plural = "pedidos de venta"
        ordering = ["-order_date", "sales_order_id"]


class SalesOrderDetail(AdventureWorksModel):
    """Línea de pedido de venta (sales.salesorderdetail)."""

    pk = models.CompositePrimaryKey("sales_order", "sales_order_detail_id")
    sales_order = models.ForeignKey(
        "sales.SalesOrderHeader",
        db_column="salesorderid",
        on_delete=models.DO_NOTHING,
        related_name="lines",
    )
    sales_order_detail_id = models.IntegerField(db_column="salesorderdetailid")
    product = models.ForeignKey(
        "catalog.Product",
        db_column="productid",
        on_delete=models.DO_NOTHING,
        related_name="sales_lines",
    )
    order_qty = models.SmallIntegerField(db_column="orderqty")
    unit_price = models.DecimalField(db_column="unitprice", **MONEY)
    unit_price_discount = models.DecimalField(db_column="unitpricediscount", **MONEY)

    class Meta:
        managed = False
        db_table = '"sales"."salesorderdetail"'
        verbose_name = "línea de pedido de venta"
        verbose_name_plural = "líneas de pedido de venta"
        ordering = ["sales_order", "sales_order_detail_id"]
