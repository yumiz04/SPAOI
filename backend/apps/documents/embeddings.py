"""Proveedores de embeddings intercambiables con ``EMBEDDING_PROVIDER`` (H19).

- ``local``: vectores deterministas por *hashing* de raíces de palabras (sin
  palabras vacías) y bigramas. No usa red, claves ni modelos descargados; sirve
  para desarrollo y pruebas y captura coincidencias léxicas, no sinónimos.
- ``ollama``: modelo de embeddings servido por Ollama (``OLLAMA_EMBEDDING_MODEL``).
  Los modelos entrenados con prefijos de tarea (``nomic-embed-text``) los reciben:
  ``search_document:`` al indexar y ``search_query:`` al buscar.
- ``gemini``: API de Gemini (``GEMINI_EMBEDDING_MODEL``) con 768 dimensiones.

Todos devuelven vectores normalizados de ``EMBEDDING_DIMENSIONS``. Las claves
sólo se leen de la configuración del backend.
"""

from __future__ import annotations

import hashlib
import math
import re
import unicodedata
from collections import Counter
from typing import Protocol

from django.conf import settings

from apps.documents.models import EMBEDDING_DIMENSIONS

SUPPORTED_PROVIDERS = ("local", "ollama", "gemini")

# Prefijos de tarea (documento, consulta) de los modelos de Ollama que los exigen.
# Sin ellos ``nomic-embed-text`` separa peor una pregunta relevante de una ajena.
OLLAMA_TASK_PREFIXES: dict[str, tuple[str, str]] = {
    "nomic-embed-text": ("search_document: ", "search_query: "),
}

_WORD = re.compile(r"[a-z0-9]+")


class EmbeddingConfigurationError(Exception):
    """El proveedor configurado no existe o le falta configuración."""


class EmbeddingError(Exception):
    """El proveedor no pudo generar embeddings válidos."""


class EmbeddingProvider(Protocol):
    name: str

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        raise EmbeddingError("El texto no contiene términos indexables.")
    return [value / norm for value in vector]


def _checked(vectors: list[list[float]], expected: int) -> list[list[float]]:
    if len(vectors) != expected:
        raise EmbeddingError("El proveedor devolvió un número distinto de vectores.")
    for vector in vectors:
        if len(vector) != EMBEDDING_DIMENSIONS:
            raise EmbeddingError(
                f"El proveedor devolvió vectores de {len(vector)} dimensiones; "
                f"se esperaban {EMBEDDING_DIMENSIONS}."
            )
    return [_normalize([float(value) for value in vector]) for vector in vectors]


# Palabras vacías (español e inglés) que no distinguen un tema de otro.
STOPWORDS = frozenset(
    """
    a al algo algun alguna algunas alguno algunos ante antes aqui asi aun bajo bien cada como
    con contra cual cuales cuando cuanto cuantos cuantas de del desde donde dos el ella ellas
    ellos en entre era eran es esa esas ese eso esos esta estan estas este esto estos fue fueron
    ha han hasta hay la las le les lo los mas me mi mientras muy no nos o otra otras otro otros
    para pero poco por porque que quien quienes se sea segun ser si sin sobre solo son su sus
    tambien tan tanto te tiene tienen todo todos tu un una unas uno unos usted ya y
    an and are as at be by for from how in is it of on or that the this to was what when which
    who with
    """.split()
)

# Longitud de la raíz: une variantes como «caducidad» / «caducar» o «alerta» / «alertas».
STEM_LENGTH = 5


def terms(text: str) -> list[str]:
    """Raíces sin acentos ni palabras vacías, más bigramas de raíces consecutivas."""
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(char for char in plain if not unicodedata.combining(char))
    stems = [
        word[:STEM_LENGTH]
        for word in _WORD.findall(plain)
        if len(word) > 1 and word not in STOPWORDS
    ]
    return stems + [f"{a} {b}" for a, b in zip(stems, stems[1:], strict=False)]


class LocalHashingEmbeddings:
    """Bolsa de términos con *feature hashing* y frecuencia logarítmica."""

    name = "local"

    def _embed(self, text: str) -> list[float]:
        vector = [0.0] * EMBEDDING_DIMENSIONS
        for term, count in Counter(terms(text)).items():
            digest = hashlib.blake2b(term.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "big") % EMBEDDING_DIMENSIONS
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign * (1.0 + math.log(count))
        return _normalize(vector)

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed(text)


class _LangChainEmbeddings:
    """Adapta un modelo de embeddings de LangChain y valida su salida."""

    def __init__(
        self,
        name: str,
        model,
        document_kwargs=None,
        query_kwargs=None,
        prefixes: tuple[str, str] = ("", ""),
    ) -> None:
        self.name = name
        self._model = model
        self._document_kwargs = document_kwargs or {}
        self._query_kwargs = query_kwargs or {}
        self._document_prefix, self._query_prefix = prefixes

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        texts = [f"{self._document_prefix}{text}" for text in texts]
        try:
            vectors = self._model.embed_documents(texts, **self._document_kwargs)
        except Exception as exc:  # noqa: BLE001 - se informa sin detalles del proveedor
            raise EmbeddingError(f"El proveedor {self.name} no respondió.") from exc
        return _checked(vectors, len(texts))

    def embed_query(self, text: str) -> list[float]:
        try:
            vector = self._model.embed_query(f"{self._query_prefix}{text}", **self._query_kwargs)
        except Exception as exc:  # noqa: BLE001
            raise EmbeddingError(f"El proveedor {self.name} no respondió.") from exc
        return _checked([vector], 1)[0]


def _ollama() -> EmbeddingProvider:
    from langchain_ollama import OllamaEmbeddings

    model = OllamaEmbeddings(
        model=settings.OLLAMA_EMBEDDING_MODEL, base_url=settings.OLLAMA_BASE_URL
    )
    base_name = settings.OLLAMA_EMBEDDING_MODEL.split(":", 1)[0]
    return _LangChainEmbeddings(
        "ollama", model, prefixes=OLLAMA_TASK_PREFIXES.get(base_name, ("", ""))
    )


def _gemini() -> EmbeddingProvider:
    if not settings.GEMINI_API_KEY:
        raise EmbeddingConfigurationError("EMBEDDING_PROVIDER=gemini requiere GEMINI_API_KEY.")
    from langchain_google_genai import GoogleGenerativeAIEmbeddings

    model = GoogleGenerativeAIEmbeddings(
        model=settings.GEMINI_EMBEDDING_MODEL, google_api_key=settings.GEMINI_API_KEY
    )
    return _LangChainEmbeddings(
        "gemini",
        model,
        document_kwargs={
            "task_type": "RETRIEVAL_DOCUMENT",
            "output_dimensionality": EMBEDDING_DIMENSIONS,
        },
        query_kwargs={
            "task_type": "RETRIEVAL_QUERY",
            "output_dimensionality": EMBEDDING_DIMENSIONS,
        },
    )


def build_embedding_provider(name: str | None = None) -> EmbeddingProvider:
    """Proveedor configurado en ``EMBEDDING_PROVIDER`` (o el indicado)."""
    name = (name or settings.EMBEDDING_PROVIDER).strip().lower()
    if name == "local":
        return LocalHashingEmbeddings()
    if name == "ollama":
        return _ollama()
    if name == "gemini":
        return _gemini()
    raise EmbeddingConfigurationError(
        f"EMBEDDING_PROVIDER={name!r} no es válido; usa {', '.join(SUPPORTED_PROVIDERS)}."
    )
