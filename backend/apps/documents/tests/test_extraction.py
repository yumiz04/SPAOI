"""Extracción de texto y fragmentación (H19)."""

from __future__ import annotations

import pytest

from apps.documents.extraction import (
    CHUNK_OVERLAP,
    CHUNK_SIZE,
    PAGE_MARK,
    ExtractionError,
    chunk_text,
    extract_text,
)

from .helpers import make_pdf


def test_extracts_utf8_text_and_normalizes_whitespace():
    data = "﻿Política de caducidad\r\n\r\n\r\n\r\nLotes próximos   \r\n".encode()

    assert extract_text(data, "txt") == "Política de caducidad\n\nLotes próximos"


def test_falls_back_to_cp1252():
    assert extract_text("Política".encode("cp1252"), "md") == "Política"


@pytest.mark.parametrize("data", [b"", b"   \n\n", b"---\n***"])
def test_empty_text_is_rejected(data):
    with pytest.raises(ExtractionError, match="vacío"):
        extract_text(data, "txt")


def test_binary_file_with_text_extension_is_rejected():
    with pytest.raises(ExtractionError, match="no es de texto"):
        extract_text(b"\x89PNG\r\n\x1a\n\x00\x00", "txt")


def test_pdf_pages_are_separated():
    text = extract_text(make_pdf(["Politica de caducidad", "Stock minimo"]), "pdf")

    assert text.split(PAGE_MARK) == ["Politica de caducidad", "Stock minimo"]


def test_invalid_pdf_is_rejected():
    with pytest.raises(ExtractionError, match="PDF válido"):
        extract_text(b"esto no es un pdf", "pdf")


def test_corrupt_pdf_is_rejected():
    with pytest.raises(ExtractionError, match="PDF válido"):
        extract_text(b"%PDF-1.4\nbasura sin estructura", "pdf")


def test_pdf_without_text_is_rejected():
    with pytest.raises(ExtractionError, match="texto extraíble"):
        extract_text(make_pdf([""]), "pdf")


def test_unknown_format_is_rejected():
    with pytest.raises(ExtractionError):
        extract_text(b"hola", "docx")


def test_short_text_is_one_chunk():
    chunks = chunk_text("Uno.\n\nDos.")

    assert [(c.orden, c.contenido, c.pagina) for c in chunks] == [(1, "Uno.\n\nDos.", None)]


def test_chunks_respect_size_and_paragraphs():
    paragraphs = [f"Párrafo {index}. " + "palabra " * 40 for index in range(30)]
    text = "\n\n".join(p.strip() for p in paragraphs)

    chunks = chunk_text(text)

    assert len(chunks) > 1
    assert all(len(chunk.contenido) <= CHUNK_SIZE for chunk in chunks)
    assert [chunk.orden for chunk in chunks] == list(range(1, len(chunks) + 1))
    for index in range(30):
        assert any(f"Párrafo {index}." in chunk.contenido for chunk in chunks)


def test_consecutive_chunks_overlap():
    text = "\n\n".join(f"Regla {index}: " + "dato " * 50 for index in range(10))

    chunks = chunk_text(text)

    for previous, current in zip(chunks, chunks[1:], strict=False):
        tail = previous.contenido[-CHUNK_OVERLAP // 2 :]
        assert tail.strip()[-20:] in current.contenido


def test_long_paragraph_without_breaks_is_split():
    text = "palabra " * 600

    chunks = chunk_text(text, size=500, overlap=50)

    assert len(chunks) > 1
    assert all(len(chunk.contenido) <= 500 for chunk in chunks)


def test_paged_text_keeps_page_numbers_and_never_crosses_pages():
    text = PAGE_MARK.join(["Página uno.", "", "Página tres."])

    chunks = chunk_text(text, paged=True)

    assert [(c.contenido, c.pagina) for c in chunks] == [
        ("Página uno.", 1),
        ("Página tres.", 3),
    ]


def test_overlap_must_be_smaller_than_size():
    with pytest.raises(ValueError):
        chunk_text("texto", size=100, overlap=100)
