"""Serializers del motor de reglas (H21)."""

from __future__ import annotations

from rest_framework import serializers

from apps.reasoning.engine import SEVERITY_ORDER
from apps.reasoning.services import list_rules

SEVERITY_CHOICES = list(SEVERITY_ORDER)


class RuleSerializer(serializers.Serializer):
    codigo = serializers.CharField()
    nombre = serializers.CharField()
    descripcion = serializers.CharField()
    criterio_severidad = serializers.CharField()
    entidad = serializers.CharField()
    filtra_ubicacion = serializers.BooleanField()


class FindingSerializer(serializers.Serializer):
    regla = serializers.CharField()
    severidad = serializers.ChoiceField(choices=SEVERITY_CHOICES)
    entidad = serializers.CharField()
    entidad_id = serializers.CharField()
    product_id = serializers.IntegerField(allow_null=True)
    location_id = serializers.IntegerField(allow_null=True)
    mensaje = serializers.CharField()
    datos = serializers.DictField()


class RuleSummarySerializer(serializers.Serializer):
    regla = serializers.CharField()
    nombre = serializers.CharField()
    hallazgos = serializers.IntegerField()
    error = serializers.CharField(allow_null=True)


class FindingQuerySerializer(serializers.Serializer):
    """Parámetros de ``GET /api/rules/findings/``.

    ``fecha_referencia`` es el día contra el que se comparan caducidades y
    fechas de entrega; por defecto, hoy. Los datos de AdventureWorks son
    históricos (2011-2014), así que conviene fijarla para reproducir un corte.
    """

    regla = serializers.ChoiceField(choices=[], required=False)
    fecha_referencia = serializers.DateField(required=False)
    product_id = serializers.IntegerField(required=False, min_value=1)
    location_id = serializers.IntegerField(required=False, min_value=1)
    severidad = serializers.ChoiceField(choices=SEVERITY_CHOICES, required=False)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["regla"].choices = [rule.codigo for rule in list_rules()]


class FindingPageSerializer(serializers.Serializer):
    """Envoltura paginada con el contexto de la evaluación (solo para el esquema)."""

    count = serializers.IntegerField()
    next = serializers.URLField(allow_null=True)
    previous = serializers.URLField(allow_null=True)
    fecha_referencia = serializers.DateField()
    resumen = RuleSummarySerializer(many=True)
    notas = serializers.ListField(child=serializers.CharField())
    results = FindingSerializer(many=True)
