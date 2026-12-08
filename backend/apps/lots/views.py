"""Vistas de lotes.

La lectura está disponible para cualquier usuario con sesión. La escritura
(POST/PUT/PATCH/DELETE) exige el rol ``administrador`` mediante ``HasRole``: el
permiso se resuelve en ``get_permissions`` según el método, porque la misma
vista atiende lectura y alta.

Las vistas no calculan nada: validan parámetros, delegan en el selector y en los
serializers y, como ``app_lote`` no tiene clave foránea hacia AdventureWorks,
hidratan producto y ubicación una sola vez por página.
"""

from __future__ import annotations

from collections.abc import Iterable

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from apps.accounts.permissions import HasRole
from apps.accounts.roles import ADMINISTRADOR
from apps.catalog.selectors import products_by_ids
from apps.inventory.selectors import locations_by_ids
from apps.lots.models import Lote
from apps.lots.selectors import list_lotes
from apps.lots.serializers import LoteQuerySerializer, LoteSerializer, LoteWriteSerializer

WRITE_METHODS = ("POST", "PUT", "PATCH", "DELETE")


class LoteHydrationMixin:
    """Añade producto y ubicación a los lotes con dos consultas por página."""

    def _hydrate(self, lotes: Iterable[Lote]) -> None:
        lotes = list(lotes)
        self._products = products_by_ids({lote.product_id for lote in lotes})
        self._locations = locations_by_ids({lote.location_id for lote in lotes})

    def get_serializer_context(self) -> dict:
        context = super().get_serializer_context()
        context["products"] = getattr(self, "_products", {})
        context["locations"] = getattr(self, "_locations", {})
        return context


class LoteListView(LoteHydrationMixin, generics.ListCreateAPIView):
    """Lista paginada de lotes y alta de lotes (sólo administrador)."""

    serializer_class = LoteSerializer
    permission_classes = [IsAuthenticated]
    allowed_roles = (ADMINISTRADOR,)

    def get_permissions(self):
        if self.request.method in WRITE_METHODS:
            return [IsAuthenticated(), HasRole()]
        return [IsAuthenticated()]

    @extend_schema(
        parameters=[LoteQuerySerializer],
        description=(
            "Lotes registrados, ordenados por caducidad ascendente (los más urgentes "
            "primero; los lotes sin caducidad quedan al final). `days_to_expiry` y "
            "`expiry_status` son cálculos con el umbral `EXPIRY_ALERT_DAYS`: un lote "
            "sin fecha registrada devuelve `null` y `sin_caducidad`, nunca una fecha "
            "inferida. `product` y `location` son referencias lógicas a AdventureWorks."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        request=LoteWriteSerializer,
        responses={201: LoteSerializer},
        description=(
            "Registra un lote. Exige el rol administrador. `product_id` y "
            "`location_id` deben existir en AdventureWorks; `expires_at` es opcional "
            "y no se infiere."
        ),
    )
    def post(self, request, *args, **kwargs):
        return super().post(request, *args, **kwargs)

    def get_queryset(self):
        params = LoteQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        return list_lotes(**params.validated_data)

    def paginate_queryset(self, queryset):
        page = super().paginate_queryset(queryset)
        if page is not None:
            self._hydrate(page)
        return page

    def create(self, request, *args, **kwargs):
        write = LoteWriteSerializer(data=request.data)
        write.is_valid(raise_exception=True)
        lote = write.save()
        self._hydrate([lote])
        serializer = LoteSerializer(lote, context=self.get_serializer_context())
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class LoteDetailView(LoteHydrationMixin, generics.RetrieveUpdateDestroyAPIView):
    """Detalle, edición y borrado de un lote."""

    queryset = Lote.objects.all()
    serializer_class = LoteSerializer
    permission_classes = [IsAuthenticated]
    allowed_roles = (ADMINISTRADOR,)

    def get_permissions(self):
        if self.request.method in WRITE_METHODS:
            return [IsAuthenticated(), HasRole()]
        return [IsAuthenticated()]

    @extend_schema(
        responses={200: LoteSerializer},
        description=(
            "Detalle de un lote con su producto, ubicación, cantidad restante y "
            "estado de caducidad calculado. Un lote sin caducidad devuelve "
            '`expires_at: null` y `expiry_status: "sin_caducidad"`.'
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    @extend_schema(
        request=LoteWriteSerializer,
        responses={200: LoteSerializer},
        description=(
            "Edita un lote. Exige el rol administrador. Los campos omitidos en "
            "PATCH conservan su valor actual."
        ),
    )
    def patch(self, request, *args, **kwargs):
        return super().patch(request, *args, **kwargs)

    @extend_schema(
        request=LoteWriteSerializer,
        responses={200: LoteSerializer},
        description="Reemplaza un lote. Exige el rol administrador.",
    )
    def put(self, request, *args, **kwargs):
        return super().put(request, *args, **kwargs)

    @extend_schema(
        responses={204: None},
        description="Borra un lote. Exige el rol administrador.",
    )
    def delete(self, request, *args, **kwargs):
        return super().delete(request, *args, **kwargs)

    def get_object(self):
        lote = super().get_object()
        self._hydrate([lote])
        return lote

    def update(self, request, *args, **kwargs):
        partial = kwargs.pop("partial", False)
        instance = self.get_object()
        write = LoteWriteSerializer(instance, data=request.data, partial=partial)
        write.is_valid(raise_exception=True)
        lote = write.save()
        self._hydrate([lote])
        serializer = LoteSerializer(lote, context=self.get_serializer_context())
        return Response(serializer.data)
