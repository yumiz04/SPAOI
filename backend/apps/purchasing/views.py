"""Vista de órdenes de compra: valida parámetros y delega en el selector."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.purchasing.selectors import list_purchase_orders
from apps.purchasing.serializers import PurchaseOrderQuerySerializer, PurchaseOrderSerializer


class PurchaseOrderListView(generics.ListAPIView):
    """Órdenes de compra con estado, totales y unidades agregadas."""

    serializer_class = PurchaseOrderSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[PurchaseOrderQuerySerializer],
        description=(
            "Órdenes de compra históricas de AdventureWorks. `pending=true` "
            "devuelve los estados 1 (pendiente) y 2 (aprobada); `status` filtra "
            "un código concreto. El total se reconstruye como subtotal + "
            "impuestos + flete porque el origen no tiene `totaldue`."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = PurchaseOrderQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_purchase_orders(**params.validated_data)
