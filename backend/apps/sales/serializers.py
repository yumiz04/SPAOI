"""Serializers de ventas agregadas.

El dinero se serializa como cadena decimal y las fechas como ISO 8601 con zona
horaria, igual que el resto de la API.
"""

from __future__ import annotations

from rest_framework import serializers

from apps.core.periods import validate_period


class SalesProductSerializer(serializers.Serializer):
    id = serializers.IntegerField(source="product_id")
    product_number = serializers.CharField(source="product__product_number")
    name = serializers.CharField(source="product__name")


class SalesSummarySerializer(serializers.Serializer):
    # El selector devuelve filas planas con `product_id` y los campos del
    # producto: `source="*"` pasa la fila completa al serializer anidado.
    product = SalesProductSerializer(source="*")
    units_sold = serializers.IntegerField()
    orders = serializers.IntegerField()
    line_amount = serializers.DecimalField(max_digits=14, decimal_places=2)


class SalesQuerySerializer(serializers.Serializer):
    """Parámetros de ``GET /api/sales/``.

    El periodo es obligatorio y ambos extremos son inclusivos. El importe es la
    suma de las líneas en la moneda de cada pedido: no se convierten monedas.
    """

    date_from = serializers.DateField()
    date_to = serializers.DateField()
    product_id = serializers.IntegerField(min_value=1, required=False)

    def validate(self, attrs: dict) -> dict:
        return validate_period(attrs)


class SalesTrendPointSerializer(serializers.Serializer):
    """Un mes de la tendencia: ``month`` en formato ``YYYY-MM``."""

    month = serializers.SerializerMethodField()
    units_sold = serializers.IntegerField()
    orders = serializers.IntegerField()

    def get_month(self, obj: dict) -> str:
        return obj["month"].strftime("%Y-%m")


class SalesTrendSerializer(serializers.Serializer):
    """Respuesta de ``GET /api/sales/trend/``: filtros aplicados y meses."""

    date_from = serializers.DateField()
    date_to = serializers.DateField()
    product_id = serializers.IntegerField(allow_null=True)
    results = SalesTrendPointSerializer(many=True)
