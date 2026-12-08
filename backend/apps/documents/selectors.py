"""Lecturas de documentos RAG (H19)."""

from __future__ import annotations

from django.db.models import QuerySet
from django.http import Http404

from apps.documents.models import Documento, FragmentoDocumento

# Fragmentos que se muestran en el detalle para revisar la extracción.
PREVIEW_CHUNKS = 3


def list_documents(
    *, estado: str | None = None, vigente: bool | None = None, q: str | None = None
) -> QuerySet[Documento]:
    """Versiones de documentos, de la más reciente a la más antigua (sin el texto)."""
    queryset = Documento.objects.select_related("cargado_por").defer("texto")
    if estado:
        queryset = queryset.filter(estado=estado)
    if vigente is not None:
        queryset = queryset.filter(vigente=vigente)
    if q:
        queryset = queryset.filter(nombre__icontains=q)
    return queryset.order_by("-fecha_carga", "-id")


def get_document(document_id: int) -> Documento:
    documento = Documento.objects.select_related("cargado_por").filter(pk=document_id).first()
    if documento is None:
        raise Http404
    return documento


def preview_chunks(documento: Documento, limit: int = PREVIEW_CHUNKS) -> list[FragmentoDocumento]:
    """Primeros fragmentos del documento, sin el vector."""
    return list(documento.fragmentos.defer("embedding").order_by("orden")[:limit])
