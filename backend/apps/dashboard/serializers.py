"""Serializers del resumen del dashboard (H14)."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.inventory.serializers import LocationRefSerializer, ProductRefSerializer
from apps.purchasing.serializers import PurchaseOrderSerializer

KIND_CHOICES = ["historico", "calculo", "pronostico"]
SEVERITY_CHOICES = ["baja", "media", "alta", "critica"]


class HydratedRefsMixin(serializers.Serializer):
    """Producto y ubicación desde los mapas ``products``/``locations`` del contexto."""

    product = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()

    @extend_schema_field(ProductRefSerializer(allow_null=True))
    def get_product(self, obj):
        product = self.context.get("products", {}).get(obj.product_id)
        if product is None:
            return {"id": obj.product_id, "product_number": None, "name": None}
        return ProductRefSerializer(product).data

    @extend_schema_field(LocationRefSerializer(allow_null=True))
    def get_location(self, obj):
        location = self.context.get("locations", {}).get(obj.location_id)
        if location is None:
            return {"id": obj.location_id, "name": None}
        return LocationRefSerializer(location).data


class KpiSerializer(serializers.Serializer):
    key = serializers.CharField()
    label = serializers.CharField()
    value = serializers.IntegerField(allow_null=True)
    kind = serializers.ChoiceField(choices=KIND_CHOICES)
    description = serializers.CharField()
    source = serializers.CharField()


class ExpiryAlertSerializer(HydratedRefsMixin):
    id = serializers.IntegerField()
    severity = serializers.ChoiceField(source="severidad", choices=SEVERITY_CHOICES)
    message = serializers.CharField(source="mensaje")
    created_at = serializers.DateTimeField()


class HighRiskSerializer(HydratedRefsMixin):
    id = serializers.IntegerField()
    score = serializers.DecimalField(max_digits=5, decimal_places=2)
    level = serializers.CharField(source="nivel")
    evaluated_at = serializers.DateTimeField(source="fecha")
    explanation = serializers.CharField(source="explicacion")


class SeverityCountSerializer(serializers.Serializer):
    baja = serializers.IntegerField()
    media = serializers.IntegerField()
    alta = serializers.IntegerField()
    critica = serializers.IntegerField()


class ExpiryAlertPanelSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=KIND_CHOICES)
    total = serializers.IntegerField()
    by_severity = SeverityCountSerializer()
    results = ExpiryAlertSerializer(many=True)


class HighRiskPanelSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=KIND_CHOICES)
    available = serializers.BooleanField()
    total = serializers.IntegerField(allow_null=True)
    results = HighRiskSerializer(many=True)


class PurchaseOrderPanelSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=KIND_CHOICES)
    total = serializers.IntegerField()
    results = PurchaseOrderSerializer(many=True)


class DashboardSummarySerializer(serializers.Serializer):
    generated_at = serializers.DateTimeField()
    reference_date = serializers.DateField()
    kpis = KpiSerializer(many=True)
    expiry_alerts = ExpiryAlertPanelSerializer()
    high_risk = HighRiskPanelSerializer()
    pending_purchase_orders = PurchaseOrderPanelSerializer()
