"""Serializers de existencias y movimientos.

El dinero se serializa como cadena decimal y las fechas como ISO 8601 con zona
horaria, igual que el resto de la API. Las transacciones no tienen ubicación:
solo producto, fecha, tipo, cantidad y referencias.
"""

from __future__ import annotations

from rest_framework import serializers

from apps.catalog.models import Product
from apps.inventory.models import Location, ProductInventory, TransactionHistory
from apps.inventory.selectors import MAX_MOVEMENT_DAYS


class ProductRefSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)

    class Meta:
        model = Product
        fields = ["id", "product_number", "name"]


class LocationRefSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)

    class Meta:
        model = Location
        fields = ["id", "name"]


class InventorySerializer(serializers.ModelSerializer):
    product = ProductRefSerializer(read_only=True)
    location = LocationRefSerializer(read_only=True)

    class Meta:
        model = ProductInventory
        fields = ["product", "location", "quantity", "shelf", "bin", "modified_date"]


class MovementSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)
    product = ProductRefSerializer(read_only=True)
    date = serializers.DateTimeField(source="transaction_date", read_only=True)
    transaction_type_label = serializers.SerializerMethodField()
    direction = serializers.CharField(read_only=True)
    unit_cost = serializers.DecimalField(
        source="actual_cost", max_digits=19, decimal_places=4, read_only=True
    )

    class Meta:
        model = TransactionHistory
        fields = [
            "id",
            "product",
            "date",
            "transaction_type",
            "transaction_type_label",
            "direction",
            "quantity",
            "reference_order_id",
            "reference_order_line_id",
            "unit_cost",
        ]

    def get_transaction_type_label(self, obj: TransactionHistory) -> str:
        return obj.get_transaction_type_display()


class InventoryQuerySerializer(serializers.Serializer):
    """Parámetros de ``GET /api/inventory/``.

    Ambos filtros son opcionales; un identificador inexistente devuelve una
    lista vacía y un valor no numérico responde ``400``.
    """

    product_id = serializers.IntegerField(min_value=1, required=False)
    location_id = serializers.IntegerField(min_value=1, required=False)


class MovementQuerySerializer(serializers.Serializer):
    """Parámetros de ``GET /api/movements/``.

    El producto y el periodo son obligatorios: así la consulta siempre está
    acotada. Ambos extremos son inclusivos y el periodo no puede abarcar más de
    ``MAX_MOVEMENT_DAYS`` días naturales (un año).
    """

    product_id = serializers.IntegerField(min_value=1)
    date_from = serializers.DateField()
    date_to = serializers.DateField()

    def validate(self, attrs: dict) -> dict:
        date_from = attrs["date_from"]
        date_to = attrs["date_to"]
        if date_from > date_to:
            raise serializers.ValidationError(
                {"date_to": ["La fecha final no puede ser anterior a la inicial."]}
            )
        span_days = (date_to - date_from).days + 1
        if span_days > MAX_MOVEMENT_DAYS:
            raise serializers.ValidationError(
                {"date_to": [f"El periodo máximo es de {MAX_MOVEMENT_DAYS} días."]}
            )
        return attrs
