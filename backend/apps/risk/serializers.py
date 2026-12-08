"""Serializers del riesgo de desabasto (H23)."""

from __future__ import annotations

from decimal import Decimal

from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.inventory.serializers import LocationRefSerializer, ProductRefSerializer
from apps.risk.fuzzy import COVERAGE_MAX, CV_MAX
from apps.risk.models import EvaluacionRiesgo

LEVEL_CHOICES = EvaluacionRiesgo.Nivel.values


class ActivatedRuleSerializer(serializers.Serializer):
    rule = serializers.CharField(source="regla")
    risk_term = serializers.CharField(source="riesgo")
    activation = serializers.FloatField(source="activacion")
    from_specification = serializers.BooleanField(source="de_especificacion")


class RiskVariablesSerializer(serializers.Serializer):
    stock = serializers.IntegerField(source="existencia")
    daily_demand = serializers.FloatField(source="demanda_diaria")
    weekly_sales = serializers.ListField(
        child=serializers.IntegerField(), source="ventas_semanales"
    )
    coverage_days = serializers.FloatField(source="cobertura_dias", allow_null=True)
    lead_time_days = serializers.FloatField(source="tiempo_entrega_dias", allow_null=True)
    lead_time_source = serializers.CharField(source="fuente_tiempo_entrega", allow_null=True)
    vendors = serializers.IntegerField(source="proveedores")
    coefficient_of_variation = serializers.FloatField(
        source="coeficiente_variacion", allow_null=True
    )


class RiskEvaluationSerializer(serializers.Serializer):
    """Evaluación guardada (``GET /api/risks/``)."""

    id = serializers.IntegerField()
    product = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    score = serializers.DecimalField(max_digits=5, decimal_places=2)
    level = serializers.CharField(source="nivel")
    evaluated_at = serializers.DateTimeField(source="fecha")
    reference_date = serializers.SerializerMethodField()
    explanation = serializers.CharField(source="explicacion")
    variables = serializers.SerializerMethodField()
    memberships = serializers.SerializerMethodField()
    activated_rules = serializers.SerializerMethodField()
    missing_data = serializers.SerializerMethodField()
    notes = serializers.SerializerMethodField()

    @extend_schema_field(ProductRefSerializer(allow_null=True))
    def get_product(self, obj):
        product = self.context.get("products", {}).get(obj.product_id)
        return ProductRefSerializer(product).data if product else None

    @extend_schema_field(LocationRefSerializer(allow_null=True))
    def get_location(self, obj):
        location = self.context.get("locations", {}).get(obj.location_id)
        return LocationRefSerializer(location).data if location else None

    @extend_schema_field(serializers.DateField(allow_null=True))
    def get_reference_date(self, obj):
        return obj.detalle.get("fecha_referencia")

    @extend_schema_field(RiskVariablesSerializer(allow_null=True))
    def get_variables(self, obj):
        variables = obj.detalle.get("variables")
        return RiskVariablesSerializer(variables).data if variables else None

    @extend_schema_field(serializers.DictField(child=serializers.DictField()))
    def get_memberships(self, obj):
        return obj.detalle.get("pertenencias", {})

    @extend_schema_field(ActivatedRuleSerializer(many=True))
    def get_activated_rules(self, obj):
        return ActivatedRuleSerializer(obj.detalle.get("reglas_activadas", []), many=True).data

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_missing_data(self, obj):
        return obj.detalle.get("datos_faltantes", [])

    @extend_schema_field(serializers.ListField(child=serializers.CharField()))
    def get_notes(self, obj):
        return obj.detalle.get("notas", [])


class RiskQuerySerializer(serializers.Serializer):
    level = serializers.ChoiceField(choices=LEVEL_CHOICES, required=False)
    product_id = serializers.IntegerField(required=False, min_value=1)
    location_id = serializers.IntegerField(required=False, min_value=1)


MAX_RESULTS = 100


class RiskEvaluateRequestSerializer(serializers.Serializer):
    product_id = serializers.IntegerField(required=False, min_value=1)
    location_id = serializers.IntegerField(required=False, min_value=1)
    reference_date = serializers.DateField(required=False)
    persist = serializers.BooleanField(required=False, default=True)
    limit = serializers.IntegerField(required=False, min_value=1, max_value=MAX_RESULTS, default=20)


class RiskAssessmentSerializer(serializers.Serializer):
    """Resultado calculado (``POST /api/risks/evaluate/`` y herramienta del agente)."""

    id = serializers.IntegerField(source="evaluation_id", allow_null=True)
    product = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    score = serializers.FloatField(allow_null=True)
    level = serializers.CharField(source="nivel", allow_null=True)
    evaluated_at = serializers.DateTimeField(source="fecha", allow_null=True)
    explanation = serializers.CharField(source="explicacion")
    variables = RiskVariablesSerializer()
    memberships = serializers.DictField(source="pertenencias", child=serializers.DictField())
    activated_rules = ActivatedRuleSerializer(source="reglas_activadas", many=True)
    missing_data = serializers.ListField(source="datos_faltantes", child=serializers.CharField())
    notes = serializers.ListField(source="notas", child=serializers.CharField())

    @extend_schema_field(ProductRefSerializer)
    def get_product(self, obj):
        return {
            "id": obj.product_id,
            "product_number": obj.product_number,
            "name": obj.product_name,
        }

    @extend_schema_field(LocationRefSerializer)
    def get_location(self, obj):
        return {"id": obj.location_id, "name": obj.location_name}


class ThresholdsSerializer(serializers.Serializer):
    coverage_critical_days = serializers.FloatField(source="cobertura_critica")
    coverage_low_days = serializers.FloatField(source="cobertura_baja")
    high_variability = serializers.FloatField(source="variabilidad_alta")


class RiskEvaluateResponseSerializer(serializers.Serializer):
    reference_date = serializers.DateField(source="fecha_referencia")
    window = serializers.DictField(source="ventana")
    thresholds = ThresholdsSerializer(source="umbrales")
    persisted = serializers.BooleanField(source="persistido")
    evaluated = serializers.SerializerMethodField()
    not_evaluated = serializers.SerializerMethodField()
    by_level = serializers.SerializerMethodField()
    results = serializers.SerializerMethodField()
    not_evaluated_results = serializers.SerializerMethodField()

    def get_evaluated(self, report) -> int:
        return len(report.evaluaciones)

    def get_not_evaluated(self, report) -> int:
        return len(report.no_evaluadas)

    @extend_schema_field(serializers.DictField(child=serializers.IntegerField()))
    def get_by_level(self, report):
        counts = dict.fromkeys(LEVEL_CHOICES, 0)
        for assessment in report.evaluaciones:
            counts[assessment.nivel] += 1
        return counts

    @extend_schema_field(RiskAssessmentSerializer(many=True))
    def get_results(self, report):
        limit = self.context.get("limit", 20)
        return RiskAssessmentSerializer(report.evaluaciones[:limit], many=True).data

    @extend_schema_field(RiskAssessmentSerializer(many=True))
    def get_not_evaluated_results(self, report):
        limit = self.context.get("limit", 20)
        return RiskAssessmentSerializer(report.no_evaluadas[:limit], many=True).data


class RiskConfigurationSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    coverage_critical_days = serializers.DecimalField(
        source="cobertura_critica", max_digits=6, decimal_places=2
    )
    coverage_low_days = serializers.DecimalField(
        source="cobertura_baja", max_digits=6, decimal_places=2
    )
    high_variability = serializers.DecimalField(
        source="variabilidad_alta", max_digits=6, decimal_places=2
    )
    active = serializers.BooleanField(source="activo")
    created_at = serializers.DateTimeField()


class RiskThresholdsResponseSerializer(serializers.Serializer):
    """Umbrales vigentes del motor difuso y su historial."""

    source = serializers.ChoiceField(
        choices=["configuracion", "predeterminado"],
        help_text="`predeterminado` si no hay ninguna configuración activa.",
    )
    thresholds = ThresholdsSerializer()
    active = RiskConfigurationSerializer(allow_null=True)
    defaults = ThresholdsSerializer()
    limits = serializers.DictField(child=serializers.FloatField())
    history = RiskConfigurationSerializer(many=True)


class RiskThresholdsUpdateSerializer(serializers.Serializer):
    coverage_critical_days = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("0.01"),
        help_text="Días de cobertura por debajo de los cuales es crítica (> 0).",
    )
    coverage_low_days = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        max_value=Decimal(str(COVERAGE_MAX)) - Decimal("0.01"),
        help_text=f"Días de cobertura por debajo de los cuales es baja (< {COVERAGE_MAX:.0f}).",
    )
    high_variability = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        min_value=Decimal("0.01"),
        max_value=Decimal(str(CV_MAX)),
        help_text=f"Coeficiente de variación a partir del cual es alta (0–{CV_MAX:.0f}).",
    )

    def validate(self, attrs):
        if attrs["coverage_critical_days"] >= attrs["coverage_low_days"]:
            raise serializers.ValidationError(
                {"coverage_low_days": ["Debe ser mayor que la cobertura crítica."]}
            )
        return attrs
