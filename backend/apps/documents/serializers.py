from __future__ import annotations

from pathlib import PurePath

from django.conf import settings
from rest_framework import serializers

from apps.documents.extraction import SUPPORTED_EXTENSIONS, ExtractionError, extract_text
from apps.documents.models import Documento

PREVIEW_LENGTH = 300


class DocumentSerializer(serializers.ModelSerializer):
    """Versión de un documento RAG."""

    name = serializers.CharField(source="nombre")
    file_name = serializers.CharField(source="nombre_archivo")
    file_type = serializers.CharField(source="tipo")
    status = serializers.CharField(source="estado")
    is_current = serializers.BooleanField(source="vigente")
    size_bytes = serializers.IntegerField(source="tamano_bytes")
    embedding_provider = serializers.CharField(source="proveedor_embeddings")
    chunk_count = serializers.IntegerField(source="total_fragmentos")
    uploaded_by = serializers.SerializerMethodField()
    uploaded_at = serializers.DateTimeField(source="fecha_carga")
    indexed_at = serializers.DateTimeField(source="fecha_indexacion", allow_null=True)

    class Meta:
        model = Documento
        fields = (
            "id",
            "name",
            "file_name",
            "file_type",
            "version",
            "status",
            "is_current",
            "size_bytes",
            "sha256",
            "embedding_provider",
            "chunk_count",
            "error",
            "uploaded_by",
            "uploaded_at",
            "indexed_at",
        )

    def get_uploaded_by(self, obj: Documento) -> str | None:
        return obj.cargado_por.get_username() if obj.cargado_por else None


class ChunkPreviewSerializer(serializers.Serializer):
    order = serializers.IntegerField(source="orden")
    page = serializers.IntegerField(source="pagina", allow_null=True)
    content = serializers.SerializerMethodField()

    def get_content(self, obj) -> str:
        text = obj.contenido
        return text if len(text) <= PREVIEW_LENGTH else f"{text[: PREVIEW_LENGTH - 1]}…"


class DocumentDetailSerializer(DocumentSerializer):
    """Detalle con los primeros fragmentos para revisar la extracción."""

    chunks_preview = ChunkPreviewSerializer(many=True, source="vista_previa")

    class Meta(DocumentSerializer.Meta):
        fields = (*DocumentSerializer.Meta.fields, "chunks_preview")


class DocumentUploadSerializer(serializers.Serializer):
    """Archivo multipart y nombre opcional del documento (§10.2: formato y tamaño)."""

    file = serializers.FileField(allow_empty_file=False)
    name = serializers.CharField(max_length=150, required=False, allow_blank=True)

    def validate_file(self, upload):
        extension = PurePath(upload.name).suffix.lower().lstrip(".")
        if extension not in SUPPORTED_EXTENSIONS:
            raise serializers.ValidationError(
                f"Formato no admitido. Usa {', '.join(SUPPORTED_EXTENSIONS)}.",
                code="unsupported_format",
            )
        limit = settings.DOCUMENT_MAX_UPLOAD_MB * 1024 * 1024
        if upload.size > limit:
            raise serializers.ValidationError(
                f"El archivo supera el tamaño máximo de {settings.DOCUMENT_MAX_UPLOAD_MB} MB.",
                code="file_too_large",
            )
        data = upload.read()
        try:
            text = extract_text(data, extension)
        except ExtractionError as exc:
            raise serializers.ValidationError(str(exc), code="unreadable_file") from exc
        upload.extracted = (extension, data, text)
        return upload

    def validate(self, attrs):
        upload = attrs["file"]
        name = (attrs.get("name") or "").strip() or PurePath(upload.name).stem.strip()
        if not name:
            raise serializers.ValidationError({"name": "Indica un nombre para el documento."})
        attrs["name"] = name[:150]
        return attrs


class DocumentQuerySerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Documento.Estado.values, required=False)
    is_current = serializers.BooleanField(required=False, allow_null=True, default=None)
    q = serializers.CharField(max_length=100, required=False, allow_blank=True)
