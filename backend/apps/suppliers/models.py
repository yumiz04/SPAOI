from __future__ import annotations

from django.db import models

from apps.core.models import AdventureWorksModel

MONEY = {"max_digits": 19, "decimal_places": 4}


class Vendor(AdventureWorksModel):
    """Proveedor (purchasing.vendor).

    No tiene tiempo de entrega propio: el lead time declarado vive en
    ``ProductVendor.average_lead_time`` y debe contrastarse con el histórico de
    órdenes de compra.
    """

    vendor_id = models.IntegerField(primary_key=True, db_column="businessentityid")
    account_number = models.CharField(max_length=15, db_column="accountnumber")
    name = models.CharField(max_length=50, db_column="name")
    credit_rating = models.SmallIntegerField(db_column="creditrating")
    preferred_vendor_status = models.BooleanField(db_column="preferredvendorstatus")
    active_flag = models.BooleanField(db_column="activeflag")
    purchasing_web_service_url = models.CharField(
        max_length=1024, null=True, blank=True, db_column="purchasingwebserviceurl"
    )
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"purchasing"."vendor"'
        verbose_name = "proveedor"
        verbose_name_plural = "proveedores"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ProductVendor(AdventureWorksModel):
    """Relación producto–proveedor (purchasing.productvendor)."""

    pk = models.CompositePrimaryKey("product", "vendor")
    product = models.ForeignKey(
        "catalog.Product",
        db_column="productid",
        on_delete=models.DO_NOTHING,
        related_name="vendor_links",
    )
    vendor = models.ForeignKey(
        "suppliers.Vendor",
        db_column="businessentityid",
        on_delete=models.DO_NOTHING,
        related_name="product_links",
    )
    average_lead_time = models.IntegerField(db_column="averageleadtime")
    standard_price = models.DecimalField(db_column="standardprice", **MONEY)
    last_receipt_cost = models.DecimalField(
        db_column="lastreceiptcost", null=True, blank=True, **MONEY
    )
    last_receipt_date = models.DateTimeField(db_column="lastreceiptdate", null=True, blank=True)
    min_order_qty = models.IntegerField(db_column="minorderqty")
    max_order_qty = models.IntegerField(db_column="maxorderqty")
    on_order_qty = models.IntegerField(db_column="onorderqty", null=True, blank=True)
    unit_measure_code = models.CharField(max_length=3, db_column="unitmeasurecode")
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"purchasing"."productvendor"'
        verbose_name = "producto de proveedor"
        verbose_name_plural = "productos de proveedor"
        ordering = ["product", "vendor"]
