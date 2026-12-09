"""Interfaz común de los proveedores LLM.

Los adaptadores envuelven un modelo de chat de LangChain y devuelven texto
plano. El resto del módulo no conoce qué proveedor está detrás.
"""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage


class LLMProvider(Protocol):
    """Contrato que cumple todo proveedor LLM.

    Los proveedores de LangChain exponen además ``chat_model``; con él, el
    agente puede usar herramientas. Un proveedor sin ``chat_model`` sólo
    responde texto.
    """

    name: str
    model: str

    def reply(self, messages: Sequence[BaseMessage]) -> str:
        """Devuelve la respuesta del modelo para la conversación dada."""
        ...


_THINK_BLOCK = re.compile(r"<think>.*?</think>", re.DOTALL)
_THINK_END = "</think>"


def strip_reasoning(text: str) -> str:
    """Quita el razonamiento que algunos modelos dejan dentro de la respuesta.

    qwen3 con el razonamiento desactivado en Ollama sigue razonando, pero sin la
    etiqueta de apertura: el texto llega como ``razonamiento…</think>respuesta``.
    Ese razonamiento no es para el usuario y no debe evaluarse como respuesta.
    """
    text = _THINK_BLOCK.sub("", text)
    if _THINK_END in text:
        text = text.rsplit(_THINK_END, 1)[1]
    return text.strip()


def extract_text(message: BaseMessage) -> str:
    """Extrae texto de una respuesta de LangChain.

    Algunos proveedores devuelven una cadena y otros una lista de bloques de
    contenido; ambos casos se normalizan a texto plano.
    """
    content = message.content
    if isinstance(content, str):
        return strip_reasoning(content)

    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict):
            text = block.get("text")
            if isinstance(text, str):
                parts.append(text)
    return strip_reasoning("\n".join(part.strip() for part in parts if part.strip()))


@dataclass(frozen=True)
class LangChainProvider:
    """Adaptador genérico sobre un `BaseChatModel` de LangChain."""

    name: str
    model: str
    chat_model: BaseChatModel

    def reply(self, messages: Sequence[BaseMessage]) -> str:
        response = self.chat_model.invoke(list(messages))
        return extract_text(response)
