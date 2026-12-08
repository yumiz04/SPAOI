from __future__ import annotations

from django.db import models

from apps.core.models import AdventureWorksModel

MONEY = {"max_digits": 19, "decimal_places": 4}


class Location(AdventureWorksModel):
    """Ubicación de inventario (production.location)."""

    location_id = models.IntegerField(primary_key=True, db_column="locationid")
    name = models.CharField(max_length=50, db_column="name")
    cost_rate = models.DecimalField(db_column="costrate", **MONEY)
    availability = models.DecimalField(max_digits=8, decimal_places=2, db_column="availability")
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"production"."location"'
        verbose_name = "ubicación"
        verbose_name_plural = "ubicaciones"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ProductInventory(AdventureWorksModel):
    """Existencias por producto y ubicación (production.productinventory).

    Es una foto sin fecha de corte: solo existe ``modified_date`` y no hay
    histórico de existencias. La cantidad es ``smallint`` en el origen.
    """

    pk = models.CompositePrimaryKey("product", "location")
    product = models.ForeignKey(
        "catalog.Product",
        db_column="productid",
        on_delete=models.DO_NOTHING,
        related_name="inventory_rows",
    )
    location = models.ForeignKey(
        "inventory.Location",
        db_column="locationid",
        on_delete=models.DO_NOTHING,
        related_name="inventory_rows",
    )
    shelf = models.CharField(max_length=10, db_column="shelf")
    bin = models.SmallIntegerField(db_column="bin")
    quantity = models.IntegerField(db_column="quantity")
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"production"."productinventory"'
        verbose_name = "existencia"
        verbose_name_plural = "existencias"
        ordering = ["product", "location"]


class TransactionHistory(AdventureWorksModel):
    """Libro de transacciones de inventario (production.transactionhistory).

    ``quantity`` siempre es positiva. La dirección se deduce del tipo:
    ``S`` (venta) es salida; ``P`` (compra) y ``W`` (orden de trabajo) son
    entradas. La tabla no registra ubicación ni saldo acumulado.
    """

    class TransactionType(models.TextChoices):
        SALE = "S", "Salida por venta"
        PURCHASE = "P", "Entrada por compra"
        WORK_ORDER = "W", "Entrada por orden de trabajo"

    transaction_id = models.IntegerField(primary_key=True, db_column="transactionid")
    product = models.ForeignKey(
        "catalog.Product",
        db_column="productid",
        on_delete=models.DO_NOTHING,
        related_name="transactions",
    )
    reference_order_id = models.IntegerField(db_column="referenceorderid")
    reference_order_line_id = models.IntegerField(db_column="referenceorderlineid")
    transaction_date = models.DateTimeField(db_column="transactiondate")
    transaction_type = models.CharField(
        max_length=1, choices=TransactionType.choices, db_column="transactiontype"
    )
    quantity = models.IntegerField(db_column="quantity")
    actual_cost = models.DecimalField(db_column="actualcost", **MONEY)
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"production"."transactionhistory"'
        verbose_name = "transacción de inventario"
        verbose_name_plural = "transacciones de inventario"
        ordering = ["-transaction_date", "transaction_id"]

    @property
    def direction(self) -> str:
        """Dirección del efecto en inventario: ``salida`` o ``entrada``.

        ``quantity`` siempre es positiva; la dirección se deduce del tipo de
        transacción (venta = salida; compra y orden de trabajo = entrada).
        """
        if self.transaction_type == self.TransactionType.SALE:
            return "salida"
        return "entrada"
