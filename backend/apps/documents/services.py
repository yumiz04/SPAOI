"""Carga, versionado e indexación de documentos para RAG (H19).

Flujo (§10.2): el serializer valida formato y tamaño y extrae el texto; aquí se
registra la versión, se fragmenta el texto, se generan los embeddings con
``EMBEDDING_PROVIDER`` y se guardan los fragmentos en pgvector. La indexación es
síncrona: los documentos de políticas son pequeños y no hay cola de tareas.

La versión **vigente** de un nombre es siempre la de número más alto que está
indexada; las anteriores se conservan para trazabilidad.
"""

from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass
from typing import Any

from django.db import transaction
from django.db.models import Max
from django.utils import timezone

from apps.documents.embeddings import (
    EmbeddingConfigurationError,
    EmbeddingError,
    build_embedding_provider,
)
from apps.documents.exceptions import IndexingUnavailable
from apps.documents.extraction import Chunk, chunk_text
from apps.documents.models import Documento, FragmentoDocumento

logger = logging.getLogger(__name__)

# Lote de fragmentos por llamada al proveedor de embeddings.
EMBEDDING_BATCH = 64
INDEXING_ERROR = "No se pudieron generar los embeddings: el proveedor no está disponible."


@dataclass(frozen=True)
class _Indexed:
    provider: str
    chunks: list[Chunk]
    vectors: list[list[float]]


def _embed(documento: Documento) -> _Indexed:
    """Fragmenta y genera los embeddings sin tocar la base de datos."""
    chunks = chunk_text(documento.texto, paged=documento.tipo == Documento.Tipo.PDF)
    provider = build_embedding_provider()
    vectors: list[list[float]] = []
    for start in range(0, len(chunks), EMBEDDING_BATCH):
        batch = chunks[start : start + EMBEDDING_BATCH]
        vectors.extend(provider.embed_documents([chunk.contenido for chunk in batch]))
    return _Indexed(provider=provider.name, chunks=chunks, vectors=vectors)


def _refresh_current(nombre: str) -> None:
    """Marca como vigente la versión indexada más reciente de ``nombre``."""
    versions = Documento.objects.select_for_update().filter(nombre=nombre)
    latest = versions.filter(estado=Documento.Estado.INDEXADO).aggregate(Max("version"))
    versions.filter(vigente=True).update(vigente=False)
    if latest["version__max"] is not None:
        versions.filter(version=latest["version__max"]).update(vigente=True)


@transaction.atomic
def _store(documento: Documento, indexed: _Indexed) -> None:
    documento.fragmentos.all().delete()
    FragmentoDocumento.objects.bulk_create(
        FragmentoDocumento(
            documento=documento,
            orden=chunk.orden,
            pagina=chunk.pagina,
            contenido=chunk.contenido,
            embedding=vector,
        )
        for chunk, vector in zip(indexed.chunks, indexed.vectors, strict=True)
    )
    documento.estado = Documento.Estado.INDEXADO
    documento.proveedor_embeddings = indexed.provider
    documento.total_fragmentos = len(indexed.chunks)
    documento.error = ""
    documento.fecha_indexacion = timezone.now()
    documento.save(
        update_fields=[
            "estado",
            "proveedor_embeddings",
            "total_fragmentos",
            "error",
            "fecha_indexacion",
        ]
    )
    _refresh_current(documento.nombre)
    documento.refresh_from_db(fields=["vigente"])


def _try_embed(documento: Documento) -> _Indexed | None:
    try:
        return _embed(documento)
    except (EmbeddingConfigurationError, EmbeddingError) as exc:
        logger.error(
            "Indexación del documento %s fallida (%s): %s",
            documento.pk,
            type(exc).__name__,
            exc,
        )
        return None


def register_document(
    *,
    nombre: str,
    nombre_archivo: str,
    tipo: str,
    data: bytes,
    texto: str,
    user: Any,
) -> Documento:
    """Guarda una nueva versión de ``nombre`` y la indexa.

    Si el proveedor de embeddings falla, la versión queda en ``error`` (sin
    fragmentos) y puede reindexarse; la vigente anterior no cambia.
    """
    with transaction.atomic():
        # Bloquea las versiones del nombre para numerar sin colisiones.
        last = (
            Documento.objects.select_for_update()
            .filter(nombre=nombre)
            .aggregate(Max("version"))["version__max"]
        )
        documento = Documento.objects.create(
            nombre=nombre,
            nombre_archivo=nombre_archivo,
            tipo=tipo,
            version=(last or 0) + 1,
            tamano_bytes=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            texto=texto,
            cargado_por=user if getattr(user, "is_authenticated", False) else None,
        )

    indexed = _try_embed(documento)
    if indexed is None:
        documento.estado = Documento.Estado.ERROR
        documento.error = INDEXING_ERROR
        documento.save(update_fields=["estado", "error"])
    else:
        _store(documento, indexed)
    logger.info(
        "Documento %s v%s cargado: %s, %s fragmentos.",
        documento.pk,
        documento.version,
        documento.estado,
        documento.total_fragmentos,
    )
    return documento


def reindex_document(documento: Documento) -> Documento:
    """Vuelve a fragmentar e indexar el texto guardado con el proveedor actual.

    Es atómico: si el proveedor falla se lanza ``IndexingUnavailable`` y el
    documento conserva sus fragmentos y estado anteriores.
    """
    indexed = _try_embed(documento)
    if indexed is None:
        raise IndexingUnavailable()
    _store(documento, indexed)
    logger.info(
        "Documento %s v%s reindexado con %s: %s fragmentos.",
        documento.pk,
        documento.version,
        indexed.provider,
        documento.total_fragmentos,
    )
    return documento
