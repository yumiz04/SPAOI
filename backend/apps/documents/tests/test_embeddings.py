"""Proveedores de embeddings (H19)."""

from __future__ import annotations

import math

import pytest

from apps.documents.embeddings import (
    EmbeddingConfigurationError,
    EmbeddingError,
    LocalHashingEmbeddings,
    _LangChainEmbeddings,
    build_embedding_provider,
)
from apps.documents.models import EMBEDDING_DIMENSIONS


def _cosine(a, b):
    return sum(x * y for x, y in zip(a, b, strict=True))


def test_local_vectors_have_fixed_dimension_and_unit_norm():
    vector = LocalHashingEmbeddings().embed_query("Política de caducidad de lotes")

    assert len(vector) == EMBEDDING_DIMENSIONS
    assert math.isclose(math.sqrt(sum(v * v for v in vector)), 1.0, rel_tol=1e-9)


def test_local_vectors_are_deterministic_and_ignore_accents_and_case():
    provider = LocalHashingEmbeddings()

    assert provider.embed_query("Política de CADUCIDAD") == provider.embed_query(
        "politica de caducidad"
    )


def test_local_vectors_rank_related_text_higher():
    provider = LocalHashingEmbeddings()
    query = provider.embed_query("¿Cuántos días antes de la caducidad se genera alerta?")
    related, unrelated = provider.embed_documents(
        [
            "La alerta de caducidad se genera 30 días antes de la fecha de caducidad del lote.",
            "Los proveedores entregan las órdenes de compra según su lead time.",
        ]
    )

    assert _cosine(query, related) > _cosine(query, unrelated)


def test_local_rejects_text_without_terms():
    with pytest.raises(EmbeddingError):
        LocalHashingEmbeddings().embed_query("¿?¡!")


def test_provider_is_selected_from_settings(settings):
    settings.EMBEDDING_PROVIDER = "local"

    assert build_embedding_provider().name == "local"


def test_unknown_provider_is_a_configuration_error(settings):
    settings.EMBEDDING_PROVIDER = "inexistente"

    with pytest.raises(EmbeddingConfigurationError, match="inexistente"):
        build_embedding_provider()


def test_gemini_requires_api_key(settings):
    settings.GEMINI_API_KEY = ""

    with pytest.raises(EmbeddingConfigurationError, match="GEMINI_API_KEY"):
        build_embedding_provider("gemini")


def test_ollama_provider_builds_without_network(settings):
    settings.OLLAMA_BASE_URL = "http://ollama:11434"

    assert build_embedding_provider("ollama").name == "ollama"


@pytest.mark.parametrize("model", ["nomic-embed-text", "nomic-embed-text:latest"])
def test_nomic_receives_its_task_prefixes(settings, model):
    settings.OLLAMA_EMBEDDING_MODEL = model

    provider = build_embedding_provider("ollama")

    assert (provider._document_prefix, provider._query_prefix) == (
        "search_document: ",
        "search_query: ",
    )


def test_other_ollama_models_get_no_prefix(settings):
    settings.OLLAMA_EMBEDDING_MODEL = "mxbai-embed-large"

    provider = build_embedding_provider("ollama")

    assert (provider._document_prefix, provider._query_prefix) == ("", "")


class _FakeModel:
    def __init__(self, dimensions: int, fail: bool = False) -> None:
        self.dimensions = dimensions
        self.fail = fail
        self.kwargs = None

    def embed_documents(self, texts, **kwargs):
        if self.fail:
            raise ConnectionError("clave-secreta en el mensaje del proveedor")
        self.kwargs = kwargs
        return [[1.0] * self.dimensions for _ in texts]

    def embed_query(self, text, **kwargs):
        return self.embed_documents([text], **kwargs)[0]


def test_langchain_adapter_normalizes_and_passes_kwargs():
    model = _FakeModel(EMBEDDING_DIMENSIONS)
    provider = _LangChainEmbeddings("prueba", model, document_kwargs={"task_type": "X"})

    vectors = provider.embed_documents(["a", "b"])

    assert len(vectors) == 2
    assert math.isclose(sum(v * v for v in vectors[0]), 1.0)
    assert model.kwargs == {"task_type": "X"}


def test_langchain_adapter_adds_task_prefixes():
    class Recorder(_FakeModel):
        texts: list[str] = []

        def embed_documents(self, texts, **kwargs):
            Recorder.texts = list(texts)
            return super().embed_documents(texts, **kwargs)

    provider = _LangChainEmbeddings(
        "prueba", Recorder(EMBEDDING_DIMENSIONS), prefixes=("doc: ", "consulta: ")
    )

    provider.embed_documents(["lotes"])
    assert Recorder.texts == ["doc: lotes"]
    provider.embed_query("caducidad")
    assert Recorder.texts == ["consulta: caducidad"]


def test_langchain_adapter_rejects_wrong_dimension():
    provider = _LangChainEmbeddings("prueba", _FakeModel(384))

    with pytest.raises(EmbeddingError, match="384"):
        provider.embed_documents(["a"])


def test_langchain_adapter_hides_provider_errors():
    provider = _LangChainEmbeddings("prueba", _FakeModel(EMBEDDING_DIMENSIONS, fail=True))

    with pytest.raises(EmbeddingError) as excinfo:
        provider.embed_query("a")
    assert "clave-secreta" not in str(excinfo.value)
