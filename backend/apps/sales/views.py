"""Vista de ventas agregadas: valida parámetros y delega en el selector."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated

from apps.sales.selectors import list_sales
from apps.sales.serializers import SalesQuerySerializer, SalesSummarySerializer


class SalesListView(generics.ListAPIView):
    """Ventas históricas agregadas por producto en un periodo acotado."""

    serializer_class = SalesSummarySerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[SalesQuerySerializer],
        description=(
            "Ventas históricas agregadas por producto en un periodo inclusivo de "
            "como máximo 366 días. `line_amount` suma `orderqty * unitprice * "
            "(1 - unitpricediscount)` en la moneda de cada pedido; no se convierten "
            "monedas, por eso el orden es por unidades vendidas."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = SalesQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_sales(**params.validated_data)
