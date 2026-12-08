"""Serializers del catálogo.

El dinero se serializa como cadena decimal (contrato de la API) y las fechas
como ISO 8601 con zona horaria.
"""

from __future__ import annotations

from rest_framework import serializers

from apps.catalog.models import Product, ProductCategory, ProductSubcategory, UnitMeasure


class UnitMeasureSerializer(serializers.ModelSerializer):
    # La columna es `character(3)` y PostgreSQL la devuelve rellena con espacios.
    code = serializers.SerializerMethodField()

    class Meta:
        model = UnitMeasure
        fields = ["code", "name"]

    def get_code(self, obj) -> str:
        return obj.code.strip()


class CategoryRefSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)

    class Meta:
        model = ProductCategory
        fields = ["id", "name"]


class SubcategoryRefSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)

    class Meta:
        model = ProductSubcategory
        fields = ["id", "name"]


class SubcategorySerializer(SubcategoryRefSerializer):
    category = CategoryRefSerializer(read_only=True)

    class Meta(SubcategoryRefSerializer.Meta):
        fields = [*SubcategoryRefSerializer.Meta.fields, "category"]


class CategorySerializer(CategoryRefSerializer):
    subcategories = SubcategoryRefSerializer(many=True, read_only=True)

    class Meta(CategoryRefSerializer.Meta):
        fields = [*CategoryRefSerializer.Meta.fields, "subcategories"]


class ProductListSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)
    category = CategoryRefSerializer(
        source="product_subcategory.category", read_only=True, allow_null=True
    )
    subcategory = SubcategoryRefSerializer(
        source="product_subcategory", read_only=True, allow_null=True
    )
    is_discontinued = serializers.BooleanField(read_only=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "product_number",
            "name",
            "color",
            "size",
            "list_price",
            "category",
            "subcategory",
            "is_discontinued",
            "sell_end_date",
        ]


class TrimmedCharField(serializers.CharField):
    """Campo de sólo lectura que quita el relleno de las columnas ``character(n)``.

    PostgreSQL devuelve ``'M '`` para ``character(2)``; el contrato expone el
    valor sin espacios sobrantes.
    """

    def to_representation(self, value) -> str | None:
        return value.strip() if isinstance(value, str) else value


class ProductDetailSerializer(ProductListSerializer):
    subcategory = SubcategorySerializer(
        source="product_subcategory", read_only=True, allow_null=True
    )
    size_unit_measure = UnitMeasureSerializer(read_only=True)
    weight_unit_measure = UnitMeasureSerializer(read_only=True)
    product_line = TrimmedCharField(read_only=True)
    product_class = TrimmedCharField(read_only=True)
    style = TrimmedCharField(read_only=True)

    class Meta(ProductListSerializer.Meta):
        fields = [
            *ProductListSerializer.Meta.fields,
            "make_flag",
            "finished_goods_flag",
            "standard_cost",
            "safety_stock_level",
            "reorder_point",
            "weight",
            "size_unit_measure",
            "weight_unit_measure",
            "days_to_manufacture",
            "product_line",
            "product_class",
            "style",
            "sell_start_date",
            "discontinued_date",
            "modified_date",
        ]


class ProductQuerySerializer(serializers.Serializer):
    """Parámetros aceptados por ``GET /api/products/``.

    Un valor no numérico o menor que 1 responde ``400 validation_error``; un
    identificador válido que no exista devuelve una lista vacía.
    """

    search = serializers.CharField(max_length=100, required=False, allow_blank=True)
    category_id = serializers.IntegerField(min_value=1, required=False)
    subcategory_id = serializers.IntegerField(min_value=1, required=False)
