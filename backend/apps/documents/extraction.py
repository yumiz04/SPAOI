"""Extracción de texto y fragmentación de documentos (H19)."""

from __future__ import annotations

import io
import logging
import re
from dataclasses import dataclass

logger = logging.getLogger(__name__)

# Formatos admitidos por extensión de archivo.
SUPPORTED_EXTENSIONS = ("txt", "md", "pdf")

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150

# Separador de páginas en el texto guardado de un PDF: permite saber de qué
# página sale cada fragmento al reindexar sin volver a leer el archivo.
PAGE_MARK = "\f"

_HAS_WORD = re.compile(r"\w")


class ExtractionError(Exception):
    """El archivo no tiene el formato declarado o no contiene texto."""


@dataclass(frozen=True)
class Chunk:
    orden: int
    contenido: str
    pagina: int | None


def _decode(data: bytes) -> str:
    if b"\x00" in data:
        raise ExtractionError("El archivo no es de texto.")
    for encoding in ("utf-8-sig", "cp1252"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ExtractionError("No se pudo leer el texto: usa UTF-8.")


def _pdf_text(data: bytes) -> str:
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    if not data.startswith(b"%PDF"):
        raise ExtractionError("El archivo no es un PDF válido.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise ExtractionError("El PDF está protegido con contraseña.")
        pages = [(page.extract_text() or "") for page in reader.pages]
    except ExtractionError:
        raise
    except (PdfReadError, ValueError, KeyError, TypeError) as exc:
        logger.info("PDF ilegible (%s).", type(exc).__name__)
        raise ExtractionError("El archivo no es un PDF válido.") from exc
    return PAGE_MARK.join(page.replace(PAGE_MARK, " ") for page in pages)


def extract_text(data: bytes, extension: str) -> str:
    """Texto normalizado del archivo; ``ExtractionError`` si no hay texto útil."""
    if extension == "pdf":
        text = _pdf_text(data)
    elif extension in ("txt", "md"):
        text = _decode(data).replace(PAGE_MARK, "\n")
    else:
        raise ExtractionError("Formato no admitido.")

    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join(line.rstrip() for line in text.split("\n"))
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not _HAS_WORD.search(text):
        if extension == "pdf":
            raise ExtractionError("El PDF no tiene texto extraíble (¿es una imagen escaneada?).")
        raise ExtractionError("El documento está vacío.")
    return text


def _split_long(paragraph: str, size: int) -> list[str]:
    """Corta un párrafo más largo que ``size`` por oraciones o, si no hay, por espacios."""
    pieces: list[str] = []
    current = ""
    for sentence in re.split(r"(?<=[.!?;:])\s+", paragraph):
        while len(sentence) > size:
            cut = sentence.rfind(" ", 0, size)
            cut = cut if cut > size // 2 else size
            if current:
                pieces.append(current)
                current = ""
            pieces.append(sentence[:cut].strip())
            sentence = sentence[cut:].strip()
        candidate = f"{current} {sentence}".strip()
        if len(candidate) > size and current:
            pieces.append(current)
            current = sentence
        else:
            current = candidate
    if current:
        pieces.append(current)
    return [piece for piece in pieces if piece]


def _tail(text: str, overlap: int) -> str:
    if len(text) <= overlap:
        return text
    start = text.find(" ", len(text) - overlap)
    return text[start + 1 :] if start != -1 else text[-overlap:]


def _chunk_page(text: str, size: int, overlap: int) -> list[str]:
    paragraphs: list[str] = []
    for block in re.split(r"\n\s*\n", text):
        block = block.strip()
        if block:
            paragraphs.extend(_split_long(block, size) if len(block) > size else [block])

    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= size:
            current = candidate
            continue
        chunks.append(current)
        # Solapamiento: el final del fragmento anterior abre el siguiente.
        carry = _tail(current, overlap)
        current = (
            f"{carry}\n\n{paragraph}" if len(carry) + len(paragraph) + 2 <= size else paragraph
        )
    if current:
        chunks.append(current)
    return chunks


def chunk_text(
    text: str, *, paged: bool = False, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP
) -> list[Chunk]:
    """Fragmentos de como máximo ``size`` caracteres que respetan párrafos.

    Con ``paged`` (PDF) los fragmentos no cruzan páginas y guardan su número,
    para poder citar la página.
    """
    if overlap >= size:
        raise ValueError("El solapamiento debe ser menor que el tamaño del fragmento.")
    pages = text.split(PAGE_MARK) if paged else [text]
    result: list[Chunk] = []
    for number, page in enumerate(pages, start=1):
        for content in _chunk_page(page, size, overlap):
            if _HAS_WORD.search(content):
                result.append(
                    Chunk(
                        orden=len(result) + 1, contenido=content, pagina=number if paged else None
                    )
                )
    return result
