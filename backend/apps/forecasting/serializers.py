"""Serializers del pronóstico de demanda (H24)."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.forecasting.models import Pronostico
from apps.inventory.serializers import ProductRefSerializer

METHOD_CHOICES = Pronostico.Metodo.values


class MonthUnitsSerializer(serializers.Serializer):
    month = serializers.CharField(source="mes", help_text="AAAA-MM")
    units = serializers.IntegerField(source="unidades")


class MonthUsedSerializer(MonthUnitsSerializer):
    days = serializers.IntegerField(source="dias")


class ErrorMetricsSerializer(serializers.Serializer):
    n = serializers.IntegerField(help_text="Pares producto–mes evaluados.")
    mae = serializers.FloatField()
    rmse = serializers.FloatField()
    wape = serializers.FloatField(allow_null=True, help_text="Nulo si la demanda real fue 0.")
    actual_total = serializers.FloatField(source="real_total")
    forecast_total = serializers.FloatField(source="estimado_total")


class HoldoutEvaluationSerializer(serializers.Serializer):
    holdout_months = serializers.IntegerField(source="meses_reservados")
    start = serializers.CharField(source="desde")
    end = serializers.CharField(source="hasta")
    method = ErrorMetricsSerializer(source="metodo")
    naive = ErrorMetricsSerializer(source="ingenuo", allow_null=True)
    beats_naive = serializers.BooleanField(source="supera_ingenuo", allow_null=True)


class ForecastSerializer(serializers.Serializer):
    """Pronóstico guardado (``GET /api/forecasts/``)."""

    id = serializers.IntegerField()
    kind = serializers.SerializerMethodField()
    product = serializers.SerializerMethodField()
    location_id = serializers.IntegerField(allow_null=True)
    method = serializers.CharField(source="metodo")
    window = serializers.IntegerField(source="ventana", allow_null=True)
    horizon_days = serializers.IntegerField(source="horizonte")
    estimated_demand = serializers.DecimalField(
        source="demanda_estimada", max_digits=12, decimal_places=2
    )
    generated_at = serializers.DateTimeField(source="fecha_generacion")
    cutoff_date = serializers.DateField(source="fecha_corte", allow_null=True)
    period = serializers.SerializerMethodField()
    daily_demand = serializers.SerializerMethodField()
    months_used = serializers.SerializerMethodField()
    history = serializers.SerializerMethodField()
    evaluation = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()

    @extend_schema_field(serializers.CharField())
    def get_kind(self, obj):
        return "pronostico"

    @extend_schema_field(ProductRefSerializer(allow_null=True))
    def get_product(self, obj):
        product = self.context.get("products", {}).get(obj.product_id)
        return ProductRefSerializer(product).data if product else None

    @extend_schema_field(serializers.CharField(allow_null=True))
    def get_period(self, obj):
        return obj.detalle.get("periodo")

    @extend_schema_field(serializers.FloatField(allow_null=True))
    def get_daily_demand(self, obj):
        return obj.detalle.get("demanda_diaria")

    @extend_schema_field(MonthUsedSerializer(many=True))
    def get_months_used(self, obj):
        return MonthUsedSerializer(obj.detalle.get("meses_usados", []), many=True).data

    @extend_schema_field(MonthUnitsSerializer(many=True))
    def get_history(self, obj):
        return MonthUnitsSerializer(obj.detalle.get("historial", []), many=True).data

    @extend_schema_field(HoldoutEvaluationSerializer(allow_null=True))
    def get_evaluation(self, obj):
        evaluation = obj.detalle.get("evaluacion")
        return HoldoutEvaluationSerializer(evaluation).data if evaluation else None

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_notes(self, obj):
        return obj.detalle.get("notas", [])


class ForecastQuerySerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=False, min_value=1)
    method = serializers.ChoiceField(choices=METHOD_CHOICES, required=False)


class ForecastResultSerializer(serializers.Serializer):
    """Pronóstico calculado al vuelo (herramienta del agente y comando)."""

    product = serializers.SerializerMethodField()
    method = serializers.CharField(source="metodo")
    window = serializers.IntegerField(source="ventana", allow_null=True)
    horizon_days = serializers.IntegerField(source="horizonte_dias")
    estimated_demand = serializers.FloatField(source="demanda_estimada", allow_null=True)
    daily_demand = serializers.FloatField(source="demanda_diaria", allow_null=True)
    months_used = MonthUsedSerializer(source="meses_usados", many=True)
    history = MonthUnitsSerializer(source="historial", many=True)
    evaluation = HoldoutEvaluationSerializer(source="evaluacion", allow_null=True)
    reason_not_generated = serializers.CharField(source="motivo", allow_null=True)
    notes = serializers.ListField(source="notas", child=serializers.CharField())

    @extend_schema_field(ProductRefSerializer)
    def get_product(self, obj):
        return {
            "id": obj.product_id,
            "product_number": obj.product_number,
            "name": obj.product_name,
        }
