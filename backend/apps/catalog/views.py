"""Vistas del catálogo: listan y delegan en los selectores."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated

from apps.catalog.selectors import get_product, list_categories, list_products
from apps.catalog.serializers import (
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    ProductQuerySerializer,
)


class ProductListView(generics.ListAPIView):
    """Lista paginada de productos con búsqueda y filtro por categoría."""

    serializer_class = ProductListSerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[ProductQuerySerializer],
        description=(
            "Productos del catálogo histórico. `search` busca en nombre y número; "
            "`category_id` y `subcategory_id` filtran por categoría. "
            "Los productos fuera de catálogo se incluyen con `is_discontinued`."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = ProductQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_products(**params.validated_data)


class ProductDetailView(generics.RetrieveAPIView):
    """Detalle de un producto con categoría, subcategoría y unidades."""

    serializer_class = ProductDetailSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        product = get_product(self.kwargs["product_id"])
        if product is None:
            raise NotFound("El producto no existe.")
        return product


class CategoryListView(generics.ListAPIView):
    """Categorías comerciales con sus subcategorías."""

    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return list_categories()
