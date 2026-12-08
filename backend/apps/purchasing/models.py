from __future__ import annotations

from django.db import models

from apps.core.models import AdventureWorksModel

MONEY = {"max_digits": 19, "decimal_places": 4}


class ShipMethod(AdventureWorksModel):
    """Método de envío (purchasing.shipmethod)."""

    ship_method_id = models.IntegerField(primary_key=True, db_column="shipmethodid")
    name = models.CharField(max_length=50, db_column="name")
    ship_base = models.DecimalField(db_column="shipbase", **MONEY)
    ship_rate = models.DecimalField(db_column="shiprate", **MONEY)
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"purchasing"."shipmethod"'
        verbose_name = "método de envío"
        verbose_name_plural = "métodos de envío"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class PurchaseOrderHeader(AdventureWorksModel):
    """Cabecera de orden de compra (purchasing.purchaseorderheader).

    ``status`` usa códigos: 1 pendiente, 2 aprobada, 3 rechazada y 4 completa.
    """

    class Status(models.IntegerChoices):
        PENDING = 1, "Pendiente"
        APPROVED = 2, "Aprobada"
        REJECTED = 3, "Rechazada"
        COMPLETE = 4, "Completa"

    purchase_order_id = models.IntegerField(primary_key=True, db_column="purchaseorderid")
    revision_number = models.SmallIntegerField(db_column="revisionnumber")
    status = models.SmallIntegerField(choices=Status.choices, db_column="status")
    vendor = models.ForeignKey(
        "suppliers.Vendor",
        db_column="vendorid",
        on_delete=models.DO_NOTHING,
        related_name="purchase_orders",
    )
    ship_method = models.ForeignKey(
        "purchasing.ShipMethod",
        db_column="shipmethodid",
        on_delete=models.DO_NOTHING,
        related_name="purchase_orders",
    )
    order_date = models.DateTimeField(db_column="orderdate")
    ship_date = models.DateTimeField(null=True, blank=True, db_column="shipdate")
    subtotal = models.DecimalField(db_column="subtotal", **MONEY)
    tax_amount = models.DecimalField(db_column="taxamt", **MONEY)
    freight = models.DecimalField(db_column="freight", **MONEY)
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"purchasing"."purchaseorderheader"'
        verbose_name = "orden de compra"
        verbose_name_plural = "órdenes de compra"
        ordering = ["-order_date", "purchase_order_id"]


class PurchaseOrderDetail(AdventureWorksModel):
    """Línea de orden de compra (purchasing.purchaseorderdetail)."""

    pk = models.CompositePrimaryKey("purchase_order", "purchase_order_detail_id")
    purchase_order = models.ForeignKey(
        "purchasing.PurchaseOrderHeader",
        db_column="purchaseorderid",
        on_delete=models.DO_NOTHING,
        related_name="lines",
    )
    purchase_order_detail_id = models.IntegerField(db_column="purchaseorderdetailid")
    due_date = models.DateTimeField(db_column="duedate")
    order_qty = models.SmallIntegerField(db_column="orderqty")
    product = models.ForeignKey(
        "catalog.Product",
        db_column="productid",
        on_delete=models.DO_NOTHING,
        related_name="purchase_lines",
    )
    unit_price = models.DecimalField(db_column="unitprice", **MONEY)
    received_qty = models.DecimalField(max_digits=8, decimal_places=2, db_column="receivedqty")
    rejected_qty = models.DecimalField(max_digits=8, decimal_places=2, db_column="rejectedqty")

    class Meta:
        managed = False
        db_table = '"purchasing"."purchaseorderdetail"'
        verbose_name = "línea de orden de compra"
        verbose_name_plural = "líneas de orden de compra"
        ordering = ["purchase_order", "purchase_order_detail_id"]
