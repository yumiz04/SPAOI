"""Lecturas de documentos RAG (H19)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from django.conf import settings
from django.db.models import QuerySet
from django.http import Http404
from pgvector.django import CosineDistance

from apps.documents.embeddings import build_embedding_provider
from apps.documents.models import Documento, FragmentoDocumento
from apps.documents.safety import looks_like_instruction, neutralize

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


@dataclass(frozen=True)
class PolicySearch:
    """Resultado del retriever: fragmentos relevantes y avisos de cobertura."""

    fragmentos: list[dict[str, Any]]
    documentos_vigentes: int
    # Vigentes indexados con otro proveedor: no son comparables con la consulta.
    otro_proveedor: list[str] = field(default_factory=list)
    descartados_por_similitud: int = 0


def reference(nombre: str, version: int, orden: int, pagina: int | None) -> str:
    """Referencia citable de un fragmento: «documento v2 · fragmento 3 · p. 4»."""
    text = f"{nombre} v{version} · fragmento {orden}"
    return f"{text} · p. {pagina}" if pagina is not None else text


def search_policy_fragments(query: str, *, limit: int) -> PolicySearch:
    """Fragmentos de las versiones vigentes más parecidos a ``query`` (coseno).

    Sólo compara con documentos indexados con el ``EMBEDDING_PROVIDER`` actual
    y descarta los fragmentos con similitud menor que ``RAG_MIN_SIMILARITY``:
    mejor reconocer que no hay evidencia que citar un texto sin relación.
    """
    provider = build_embedding_provider()
    current = Documento.objects.filter(vigente=True, estado=Documento.Estado.INDEXADO)
    otro_proveedor = sorted(
        current.exclude(proveedor_embeddings=provider.name).values_list("nombre", flat=True)
    )
    comparables = current.filter(proveedor_embeddings=provider.name)
    total = comparables.count()
    if total == 0:
        return PolicySearch([], 0, otro_proveedor)

    vector = provider.embed_query(query)
    candidates = list(
        FragmentoDocumento.objects.filter(documento__in=comparables)
        .select_related("documento")
        .defer("embedding", "documento__texto")
        .annotate(distancia=CosineDistance("embedding", vector))
        .order_by("distancia", "documento_id", "orden")[:limit]
    )
    minimum = settings.RAG_MIN_SIMILARITY
    fragmentos = []
    descartados = 0
    for fragment in candidates:
        similarity = round(1 - float(fragment.distancia), 4)
        if similarity < minimum:
            descartados += 1
            continue
        documento = fragment.documento
        fragmentos.append(
            {
                "referencia": reference(
                    documento.nombre, documento.version, fragment.orden, fragment.pagina
                ),
                "documento": documento.nombre,
                "version": documento.version,
                "fragmento": fragment.orden,
                "pagina": fragment.pagina,
                "similitud": similarity,
                "posible_instruccion": looks_like_instruction(fragment.contenido),
                "contenido": neutralize(fragment.contenido),
            }
        )
    return PolicySearch(fragmentos, total, otro_proveedor, descartados)
