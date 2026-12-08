"""Serializers de lotes.

La API usa nombres en inglés (``lot_code``, ``received_at``, ``expires_at``,
``quantity``) y los traduce a las columnas en español del modelo. La escritura
valida que el producto y la ubicación existan en AdventureWorks —son
referencias lógicas sin clave foránea— y que la caducidad no sea anterior al
ingreso. La lectura añade dos valores calculados: ``days_to_expiry`` y
``expiry_status``; cuando no hay caducidad registrada son ``null`` y
``sin_caducidad`` respectivamente, nunca una fecha inventada.
"""

from __future__ import annotations

from typing import Any

from django.utils import timezone
from drf_spectacular.utils import extend_schema_field
from rest_framework import serializers

from apps.catalog.selectors import product_exists
from apps.inventory.selectors import location_exists
from apps.inventory.serializers import LocationRefSerializer, ProductRefSerializer
from apps.lots.models import Lote
from apps.lots.services import (
    EXPIRY_STATUS_CHOICES,
    days_to_expiry,
    expiry_status,
)


class LoteSerializer(serializers.ModelSerializer):
    """Representación de lectura de un lote con producto y ubicación."""

    lot_code = serializers.CharField(source="codigo_lote", read_only=True)
    received_at = serializers.DateTimeField(source="fecha_ingreso", read_only=True)
    expires_at = serializers.DateTimeField(
        source="fecha_caducidad", read_only=True, allow_null=True
    )
    quantity = serializers.IntegerField(source="cantidad", read_only=True)
    product = serializers.SerializerMethodField()
    location = serializers.SerializerMethodField()
    days_to_expiry = serializers.SerializerMethodField()
    expiry_status = serializers.SerializerMethodField()

    class Meta:
        model = Lote
        fields = [
            "id",
            "lot_code",
            "product",
            "location",
            "received_at",
            "expires_at",
            "quantity",
            "days_to_expiry",
            "expiry_status",
            "created_at",
            "updated_at",
        ]

    @extend_schema_field(ProductRefSerializer)
    def get_product(self, obj: Lote):
        product = self.context.get("products", {}).get(obj.product_id)
        return ProductRefSerializer(product).data if product is not None else None

    @extend_schema_field(LocationRefSerializer)
    def get_location(self, obj: Lote):
        location = self.context.get("locations", {}).get(obj.location_id)
        return LocationRefSerializer(location).data if location is not None else None

    @extend_schema_field(serializers.IntegerField(allow_null=True))
    def get_days_to_expiry(self, obj: Lote) -> int | None:
        return days_to_expiry(obj.fecha_caducidad)

    @extend_schema_field(serializers.ChoiceField(choices=EXPIRY_STATUS_CHOICES))
    def get_expiry_status(self, obj: Lote) -> str:
        return expiry_status(obj.fecha_caducidad)


class LoteWriteSerializer(serializers.Serializer):
    """Alta y edición de lotes. Sólo el rol administrador puede escribir."""

    product_id = serializers.IntegerField(min_value=1)
    location_id = serializers.IntegerField(min_value=1)
    lot_code = serializers.CharField(max_length=50)
    received_at = serializers.DateTimeField(required=False)
    expires_at = serializers.DateTimeField(required=False, allow_null=True)
    quantity = serializers.IntegerField(min_value=0)

    def validate_lot_code(self, value: str) -> str:
        code = value.strip()
        if not code:
            raise serializers.ValidationError("El código de lote no puede estar vacío.")
        return code

    def validate_product_id(self, value: int) -> int:
        if not product_exists(value):
            raise serializers.ValidationError(
                "El producto no existe en el catálogo de AdventureWorks."
            )
        return value

    def validate_location_id(self, value: int) -> int:
        if not location_exists(value):
            raise serializers.ValidationError("La ubicación no existe en AdventureWorks.")
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        received = attrs.get("received_at")
        expires = attrs.get("expires_at")
        if received is None and self.instance is not None:
            received = self.instance.fecha_ingreso
        if "expires_at" not in attrs and self.instance is not None:
            expires = self.instance.fecha_caducidad
        if received is not None and expires is not None and expires < received:
            raise serializers.ValidationError(
                {"expires_at": ["La caducidad no puede ser anterior a la fecha de ingreso."]}
            )

        product_id = attrs.get("product_id")
        location_id = attrs.get("location_id")
        lot_code = attrs.get("lot_code")
        if self.instance is not None:
            product_id = product_id if product_id is not None else self.instance.product_id
            location_id = location_id if location_id is not None else self.instance.location_id
            lot_code = lot_code if lot_code is not None else self.instance.codigo_lote
        if product_id is not None and location_id is not None and lot_code is not None:
            duplicates = Lote.objects.filter(
                product_id=product_id,
                location_id=location_id,
                codigo_lote=lot_code,
            )
            if self.instance is not None:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise serializers.ValidationError(
                    {
                        "lot_code": [
                            "Ya existe un lote con ese código para el producto y la ubicación."
                        ]
                    }
                )
        return attrs

    def create(self, validated_data: dict[str, Any]) -> Lote:
        return Lote.objects.create(
            product_id=validated_data["product_id"],
            location_id=validated_data["location_id"],
            codigo_lote=validated_data["lot_code"],
            cantidad=validated_data["quantity"],
            fecha_ingreso=validated_data.get("received_at", timezone.now()),
            fecha_caducidad=validated_data.get("expires_at"),
        )

    def update(self, instance: Lote, validated_data: dict[str, Any]) -> Lote:
        if "product_id" in validated_data:
            instance.product_id = validated_data["product_id"]
        if "location_id" in validated_data:
            instance.location_id = validated_data["location_id"]
        if "lot_code" in validated_data:
            instance.codigo_lote = validated_data["lot_code"]
        if "quantity" in validated_data:
            instance.cantidad = validated_data["quantity"]
        if "received_at" in validated_data:
            instance.fecha_ingreso = validated_data["received_at"]
        if "expires_at" in validated_data:
            instance.fecha_caducidad = validated_data["expires_at"]
        instance.save()
        return instance


class LoteQuerySerializer(serializers.Serializer):
    """Parámetros de ``GET /api/lots/``.

    ``expiry_status`` aplica el mismo criterio de días naturales que el campo
    calculado del serializer, usando ``EXPIRY_ALERT_DAYS`` como umbral.
    """

    product_id = serializers.IntegerField(min_value=1, required=False)
    location_id = serializers.IntegerField(min_value=1, required=False)
    expiry_status = serializers.ChoiceField(choices=EXPIRY_STATUS_CHOICES, required=False)
