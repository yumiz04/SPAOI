"""Vistas de documentos RAG: sólo el rol administrador (H19)."""

from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import HasRole
from apps.accounts.roles import ADMINISTRADOR
from apps.documents.selectors import get_document, list_documents, preview_chunks
from apps.documents.serializers import (
    DocumentDetailSerializer,
    DocumentQuerySerializer,
    DocumentSerializer,
    DocumentUploadSerializer,
)
from apps.documents.services import register_document, reindex_document


class AdminOnlyMixin:
    permission_classes = [IsAuthenticated, HasRole]
    allowed_roles = (ADMINISTRADOR,)


def _detail(documento):
    documento.vista_previa = preview_chunks(documento)
    return DocumentDetailSerializer(documento).data


class DocumentListCreateView(AdminOnlyMixin, generics.ListAPIView):
    serializer_class = DocumentSerializer
    parser_classes = [MultiPartParser]

    @extend_schema(
        parameters=[DocumentQuerySerializer],
        description=(
            "Versiones de documentos RAG, de la más reciente a la más antigua. "
            "`is_current` filtra la versión vigente de cada nombre."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        params = DocumentQuerySerializer(data=self.request.query_params)
        params.is_valid(raise_exception=True)
        data = params.validated_data
        return list_documents(
            estado=data.get("status"), vigente=data.get("is_current"), q=data.get("q")
        )

    @extend_schema(
        request={"multipart/form-data": DocumentUploadSerializer},
        responses={201: DocumentDetailSerializer},
        description=(
            "Carga un documento (`txt`, `md` o `pdf`, hasta `DOCUMENT_MAX_UPLOAD_MB`) como nueva "
            "versión de `name` (por defecto, el nombre del archivo). Extrae el texto, lo "
            "fragmenta y genera embeddings con `EMBEDDING_PROVIDER`. Si el proveedor falla, "
            "la versión queda con `status=error` y puede reindexarse."
        ),
    )
    def post(self, request):
        serializer = DocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        upload = serializer.validated_data["file"]
        extension, data, text = upload.extracted
        documento = register_document(
            nombre=serializer.validated_data["name"],
            nombre_archivo=upload.name[:255],
            tipo=extension,
            data=data,
            texto=text,
            user=request.user,
        )
        return Response(_detail(documento), status=status.HTTP_201_CREATED)


class DocumentDetailView(AdminOnlyMixin, APIView):
    @extend_schema(
        responses={200: DocumentDetailSerializer},
        description="Versión de un documento con sus primeros fragmentos.",
    )
    def get(self, request, document_id: int):
        return Response(_detail(get_document(document_id)))


class DocumentReindexView(AdminOnlyMixin, APIView):
    @extend_schema(
        request=None,
        responses={200: DocumentDetailSerializer},
        description=(
            "Vuelve a fragmentar e indexar el texto guardado con el proveedor actual. "
            "`503 indexing_unavailable` si el proveedor falla; entonces no cambia nada."
        ),
    )
    def post(self, request, document_id: int):
        documento = reindex_document(get_document(document_id))
        return Response(_detail(documento))
