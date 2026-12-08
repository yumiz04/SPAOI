"""Vista de proveedores: valida parámetros y delega en el selector."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.suppliers.selectors import list_suppliers
from apps.suppliers.serializers import SupplierQuerySerializer, SupplierSerializer


class SupplierListView(generics.ListAPIView):
    """Proveedores con lead time declarado, histórico y número de productos."""

    serializer_class = SupplierSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[SupplierQuerySerializer],
        description=(
            "Proveedores de AdventureWorks. `average_lead_time_days` es el lead "
            "time declarado por par producto–proveedor (promedio, mínimo y "
            "máximo); `historical_average_lead_time_days` es el promedio real de "
            "`shipdate - orderdate` de sus órdenes. Un proveedor sin enlaces de "
            "producto o sin órdenes devuelve `null` en esas métricas."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = SupplierQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_suppliers(**params.validated_data)
