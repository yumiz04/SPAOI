"""Serializers de órdenes de compra.

El estado se expone como código y etiqueta. El total y las fechas siguen las
convenciones de la API: dinero como cadena decimal y fechas ISO 8601 con zona
horaria.
"""

from __future__ import annotations

from rest_framework import serializers

from apps.core.periods import validate_period
from apps.core.serializers import QueryBooleanField
from apps.purchasing.models import PurchaseOrderHeader
from apps.suppliers.models import Vendor


class VendorRefSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)

    class Meta:
        model = Vendor
        fields = ["id", "name"]


class PurchaseOrderSerializer(serializers.ModelSerializer):
    id = serializers.IntegerField(source="pk", read_only=True)
    vendor = VendorRefSerializer(read_only=True)
    status = serializers.IntegerField(read_only=True)
    status_label = serializers.CharField(source="get_status_display", read_only=True)
    total = serializers.DecimalField(
        source="total_amount", max_digits=14, decimal_places=2, read_only=True
    )
    units_ordered = serializers.IntegerField(read_only=True)
    units_received = serializers.IntegerField(read_only=True)

    class Meta:
        model = PurchaseOrderHeader
        fields = [
            "id",
            "order_date",
            "ship_date",
            "vendor",
            "status",
            "status_label",
            "total",
            "units_ordered",
            "units_received",
        ]


class PurchaseOrderQuerySerializer(serializers.Serializer):
    """Parámetros de ``GET /api/purchase-orders/``.

    ``pending=true`` devuelve los estados 1 y 2; ``pending=false`` los estados 3
    y 4. ``status`` filtra un código concreto. ``date_from`` y ``date_to`` se
    envían juntos y acotan la fecha de la orden.
    """

    status = serializers.ChoiceField(choices=PurchaseOrderHeader.Status.choices, required=False)
    pending = QueryBooleanField(required=False)
    vendor_id = serializers.IntegerField(min_value=1, required=False)
    date_from = serializers.DateField(required=False)
    date_to = serializers.DateField(required=False)

    def validate(self, attrs: dict) -> dict:
        date_from = attrs.get("date_from")
        date_to = attrs.get("date_to")
        if date_from is None and date_to is None:
            return attrs
        if date_from is None:
            raise serializers.ValidationError({"date_from": ["Indica date_from y date_to juntos."]})
        if date_to is None:
            raise serializers.ValidationError({"date_to": ["Indica date_from y date_to juntos."]})
        return validate_period(attrs)
