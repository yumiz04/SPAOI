"""Vistas de existencias, ubicaciones y movimientos: listan y delegan en los selectores."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.inventory.selectors import list_inventory, list_locations, list_movements
from apps.inventory.serializers import (
    InventoryQuerySerializer,
    InventorySerializer,
    LocationRefSerializer,
    MovementQuerySerializer,
    MovementSerializer,
)


class InventoryListView(generics.ListAPIView):
    """Existencias por producto y ubicación (foto sin histórico)."""

    serializer_class = InventorySerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[InventoryQuerySerializer],
        description=(
            "Existencias actuales por producto y ubicación. Se incluyen las filas "
            "con cantidad 0; un producto sin fila en `production.productinventory` "
            "no aparece (no existen datos de existencias para él)."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = InventoryQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_inventory(**params.validated_data)


class LocationListView(generics.ListAPIView):
    """Ubicaciones de inventario, para filtrar las existencias por ubicación."""

    serializer_class = LocationRefSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        description=(
            "Ubicaciones de `production.location` ordenadas por nombre. Alimentan "
            "el filtro `location_id` de `/api/inventory/`."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return list_locations()


class MovementListView(generics.ListAPIView):
    """Movimientos de un producto en un periodo acotado."""

    serializer_class = MovementSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[MovementQuerySerializer],
        description=(
            "Movimientos de inventario de un producto en un periodo inclusivo de "
            "como máximo un año. La tabla de origen no registra ubicación ni saldo; "
            "`direction` se deduce de `transaction_type`."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = MovementQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_movements(**params.validated_data)
