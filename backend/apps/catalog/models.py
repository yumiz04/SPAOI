from __future__ import annotations

from django.db import models

from apps.core.models import AdventureWorksModel

# AdventureWorks usa `numeric` sin escala fija para los importes monetarios.
MONEY = {"max_digits": 19, "decimal_places": 4}


class ProductCategory(AdventureWorksModel):
    """Categoría comercial de producto (production.productcategory)."""

    category_id = models.IntegerField(primary_key=True, db_column="productcategoryid")
    name = models.CharField(max_length=50, db_column="name")

    class Meta:
        managed = False
        db_table = '"production"."productcategory"'
        verbose_name = "categoría de producto"
        verbose_name_plural = "categorías de producto"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class ProductSubcategory(AdventureWorksModel):
    """Subcategoría de producto (production.productsubcategory)."""

    subcategory_id = models.IntegerField(primary_key=True, db_column="productsubcategoryid")
    category = models.ForeignKey(
        "catalog.ProductCategory",
        db_column="productcategoryid",
        on_delete=models.DO_NOTHING,
        related_name="subcategories",
    )
    name = models.CharField(max_length=50, db_column="name")

    class Meta:
        managed = False
        db_table = '"production"."productsubcategory"'
        verbose_name = "subcategoría de producto"
        verbose_name_plural = "subcategorías de producto"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class UnitMeasure(AdventureWorksModel):
    """Unidad de medida (production.unitmeasure).

    AdventureWorks no guarda una unidad de venta por producto: sólo la unidad
    de la talla y la del peso. Este modelo permite exponer el nombre de esa
    unidad sin inventar un dato que el origen no tiene.
    """

    code = models.CharField(max_length=3, primary_key=True, db_column="unitmeasurecode")
    name = models.CharField(max_length=50, db_column="name")
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"production"."unitmeasure"'
        verbose_name = "unidad de medida"
        verbose_name_plural = "unidades de medida"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Product(AdventureWorksModel):
    """Catálogo maestro de productos (production.product).

    Los productos descontinuados se reconocen por ``discontinued_date`` o
    ``sell_end_date``; no se infiere ninguna fecha que AdventureWorks no tenga.
    """

    product_id = models.IntegerField(primary_key=True, db_column="productid")
    name = models.CharField(max_length=50, db_column="name")
    product_number = models.CharField(max_length=25, db_column="productnumber")
    make_flag = models.BooleanField(db_column="makeflag")
    finished_goods_flag = models.BooleanField(db_column="finishedgoodsflag")
    color = models.CharField(max_length=15, null=True, blank=True, db_column="color")
    safety_stock_level = models.SmallIntegerField(db_column="safetystocklevel")
    reorder_point = models.SmallIntegerField(db_column="reorderpoint")
    standard_cost = models.DecimalField(db_column="standardcost", **MONEY)
    list_price = models.DecimalField(db_column="listprice", **MONEY)
    size = models.CharField(max_length=5, null=True, blank=True, db_column="size")
    size_unit_measure = models.ForeignKey(
        "catalog.UnitMeasure",
        db_column="sizeunitmeasurecode",
        null=True,
        blank=True,
        on_delete=models.DO_NOTHING,
        related_name="products_by_size",
    )
    weight = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True, db_column="weight"
    )
    weight_unit_measure = models.ForeignKey(
        "catalog.UnitMeasure",
        db_column="weightunitmeasurecode",
        null=True,
        blank=True,
        on_delete=models.DO_NOTHING,
        related_name="products_by_weight",
    )
    days_to_manufacture = models.IntegerField(db_column="daystomanufacture")
    product_line = models.CharField(max_length=2, null=True, blank=True, db_column="productline")
    product_class = models.CharField(max_length=2, null=True, blank=True, db_column="class")
    style = models.CharField(max_length=2, null=True, blank=True, db_column="style")
    product_subcategory = models.ForeignKey(
        "catalog.ProductSubcategory",
        db_column="productsubcategoryid",
        null=True,
        blank=True,
        on_delete=models.DO_NOTHING,
        related_name="products",
    )
    sell_start_date = models.DateTimeField(db_column="sellstartdate")
    sell_end_date = models.DateTimeField(null=True, blank=True, db_column="sellenddate")
    discontinued_date = models.DateTimeField(null=True, blank=True, db_column="discontinueddate")
    modified_date = models.DateTimeField(db_column="modifieddate")

    class Meta:
        managed = False
        db_table = '"production"."product"'
        verbose_name = "producto"
        verbose_name_plural = "productos"
        ordering = ["product_id"]

    def __str__(self) -> str:
        return f"{self.product_number} · {self.name}"

    @property
    def is_discontinued(self) -> bool:
        """Fuera de catálogo si terminó su venta o está descontinuado.

        En este dump ``discontinueddate`` es siempre nula, pero se comprueba
        igualmente para no depender de esa particularidad.
        """
        return self.sell_end_date is not None or self.discontinued_date is not None
