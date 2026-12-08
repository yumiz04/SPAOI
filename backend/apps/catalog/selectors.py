"""Selectores de catálogo.

Las lecturas se hacen sobre los modelos ``managed = False`` de AdventureWorks;
el router los dirige al alias de solo lectura ``aw``. Aquí no hay ORM en las
vistas: sólo consultas parametrizadas y acotadas.
"""

from __future__ import annotations

from django.db.models import Q, QuerySet

from apps.catalog.models import Product, ProductCategory

# Relaciones que necesita el detalle y que conviene traer en la misma consulta
# para no incurrir en N+1 al serializar la lista.
PRODUCT_RELATIONS = (
    "product_subcategory__category",
    "size_unit_measure",
    "weight_unit_measure",
)


def list_products(
    *,
    search: str = "",
    category_id: int | None = None,
    subcategory_id: int | None = None,
) -> QuerySet[Product]:
    """Productos filtrados por texto y categoría.

    ``search`` busca en el nombre y en el número de producto, sin distinguir
    mayúsculas. Los productos fuera de catálogo se incluyen: el catálogo es
    histórico y cada fila indica su estado con ``is_discontinued``.
    """
    queryset = Product.objects.select_related(*PRODUCT_RELATIONS)
    if search:
        queryset = queryset.filter(Q(name__icontains=search) | Q(product_number__icontains=search))
    if category_id is not None:
        queryset = queryset.filter(product_subcategory__category_id=category_id)
    if subcategory_id is not None:
        queryset = queryset.filter(product_subcategory_id=subcategory_id)
    return queryset.order_by("product_id")


def get_product(product_id: int) -> Product | None:
    """Devuelve un producto con su categoría y unidades, o ``None``."""
    return Product.objects.select_related(*PRODUCT_RELATIONS).filter(product_id=product_id).first()


def list_categories() -> QuerySet[ProductCategory]:
    """Categorías con sus subcategorías, ordenadas por nombre."""
    return ProductCategory.objects.prefetch_related("subcategories").order_by("name")
