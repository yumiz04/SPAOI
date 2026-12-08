"""Lógica del agente conversacional."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from django.utils import timezone
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage

from apps.assistant.exceptions import AgentUnavailable, ProviderConfigurationError
from apps.assistant.prompts import SYSTEM_PROMPT
from apps.assistant.providers.base import LLMProvider
from apps.assistant.providers.factory import build_provider

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ChatResult:
    """Respuesta normalizada que consume la vista."""

    conversation_id: UUID
    answer: str
    created_at: datetime
    data: dict[str, Any] = field(default_factory=lambda: {"items": []})
    tools_used: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


class AgentService:
    """Coordina el prompt, el proveedor LLM y la respuesta estructurada."""

    def __init__(self, provider: LLMProvider | None = None) -> None:
        self._provider = provider

    def chat(self, *, message: str, conversation_id: UUID | None = None) -> ChatResult:
        try:
            provider = self._provider or build_provider()
        except ProviderConfigurationError as exc:
            logger.error("Proveedor LLM mal configurado: %s", exc)
            raise AgentUnavailable() from exc

        messages: list[BaseMessage] = [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=message),
        ]

        try:
            answer = provider.reply(messages)
        except Exception as exc:  # noqa: BLE001 - el detalle nunca llega al usuario
            logger.error(
                "Fallo del proveedor LLM %s (%s).",
                provider.name,
                type(exc).__name__,
            )
            raise AgentUnavailable() from exc

        if not answer or not answer.strip():
            logger.error("El proveedor LLM %s devolvió una respuesta vacía.", provider.name)
            raise AgentUnavailable()

        # En H15 no hay herramientas ni persistencia: H17 y H18 los añaden.
        return ChatResult(
            conversation_id=conversation_id or uuid4(),
            answer=answer,
            created_at=timezone.now(),
        )
