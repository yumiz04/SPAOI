"""Serializers de proveedores.

El lead time declarado y el histórico se etiquetan por separado: el primero
sale de ``productvendor.averageleadtime`` y el segundo de las fechas reales de
las órdenes de compra. Los días se representan como cadena decimal con un
decimal, coherente con el resto de valores calculados de la API.
"""

from __future__ import annotations

from rest_framework import serializers

from apps.core.serializers import QueryBooleanField


class SupplierSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    name = serializers.CharField()
    account_number = serializers.CharField()
    credit_rating = serializers.IntegerField()
    preferred = serializers.BooleanField()
    active = serializers.BooleanField()
    product_count = serializers.IntegerField()
    average_lead_time_days = serializers.DecimalField(
        max_digits=5, decimal_places=1, allow_null=True
    )
    min_lead_time_days = serializers.IntegerField(allow_null=True)
    max_lead_time_days = serializers.IntegerField(allow_null=True)
    historical_average_lead_time_days = serializers.DecimalField(
        max_digits=5, decimal_places=1, allow_null=True
    )


class SupplierQuerySerializer(serializers.Serializer):
    """Parámetros de ``GET /api/suppliers/``.

    ``active`` filtra por el indicador de vigencia del proveedor y ``search``
    busca en el nombre sin distinguir mayúsculas.
    """

    active = QueryBooleanField(required=False)
    search = serializers.CharField(max_length=100, required=False, allow_blank=True)
