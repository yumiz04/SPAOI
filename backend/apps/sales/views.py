"""Vistas de ventas agregadas y su tendencia mensual: validan y delegan en los selectores."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.sales.selectors import list_sales, sales_trend
from apps.sales.serializers import (
    SalesQuerySerializer,
    SalesSummarySerializer,
    SalesTrendSerializer,
)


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


class SalesTrendView(APIView):
    """Tendencia mensual de unidades vendidas y pedidos en un periodo acotado."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[SalesQuerySerializer],
        responses={200: SalesTrendSerializer},
        description=(
            "Unidades vendidas y pedidos distintos por mes (UTC) en un periodo "
            "inclusivo de como máximo 366 días, opcionalmente de un producto. Sólo "
            "incluye meses con ventas registradas. No suma importes porque "
            "AdventureWorks mezcla monedas. No se pagina: son 13 meses como máximo."
        ),
    )
    def get(self, request):
        params = SalesQuerySerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        filters = params.validated_data
        payload = {
            "date_from": filters["date_from"],
            "date_to": filters["date_to"],
            "product_id": filters.get("product_id"),
            "results": list(sales_trend(**filters)),
        }
        return Response(SalesTrendSerializer(payload).data)
