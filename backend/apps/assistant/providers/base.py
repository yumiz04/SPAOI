"""Interfaz común de los proveedores LLM.

Los adaptadores envuelven un modelo de chat de LangChain y devuelven texto
plano. El resto del módulo no conoce qué proveedor está detrás.
"""

from __future__ import annotations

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


def extract_text(message: BaseMessage) -> str:
    """Extrae texto de una respuesta de LangChain.

    Algunos proveedores devuelven una cadena y otros una lista de bloques de
    contenido; ambos casos se normalizan a texto plano.
    """
    content = message.content
    if isinstance(content, str):
        return content.strip()

    parts: list[str] = []
    for block in content:
        if isinstance(block, str):
            parts.append(block)
        elif isinstance(block, dict):
            text = block.get("text")
            if isinstance(text, str):
                parts.append(text)
    return "\n".join(part.strip() for part in parts if part.strip()).strip()


@dataclass(frozen=True)
class LangChainProvider:
    """Adaptador genérico sobre un `BaseChatModel` de LangChain."""

    name: str
    model: str
    chat_model: BaseChatModel

    def reply(self, messages: Sequence[BaseMessage]) -> str:
        response = self.chat_model.invoke(list(messages))
        return extract_text(response)
