"""Lógica del agente conversacional.

Un único agente LangGraph (``langchain.agents.create_agent``) con las
herramientas de consulta operativa de ``apps.assistant.tools``. El LLM decide
qué herramienta llamar; las herramientas validan sus argumentos, consultan los
selectores de dominio y devuelven ``{ok, data, filtros, fuente, error}``. La
respuesta incluye los resultados (``data.items``), las herramientas usadas y
las fuentes citables.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from django.utils import timezone
from langchain.agents import create_agent
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from apps.assistant.exceptions import AgentUnavailable, ProviderConfigurationError
from apps.assistant.prompts import SYSTEM_PROMPT
from apps.assistant.providers.base import LLMProvider, extract_text
from apps.assistant.providers.factory import build_provider
from apps.assistant.tools import build_tools

logger = logging.getLogger(__name__)

# Pasos máximos del grafo (llamadas al modelo + herramientas) por mensaje.
MAX_AGENT_STEPS = 12


@dataclass(frozen=True)
class ChatResult:
    """Respuesta normalizada que consume la vista."""

    conversation_id: UUID
    answer: str
    created_at: datetime
    data: dict[str, Any] = field(default_factory=lambda: {"items": []})
    tools_used: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


@dataclass
class _Trace:
    answer: str
    items: list[dict[str, Any]] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


class AgentService:
    """Coordina el prompt, el proveedor LLM, las herramientas y la respuesta."""

    def __init__(self, provider: LLMProvider | None = None) -> None:
        self._provider = provider

    def chat(self, *, message: str, conversation_id: UUID | None = None) -> ChatResult:
        try:
            provider = self._provider or build_provider()
        except ProviderConfigurationError as exc:
            logger.error("Proveedor LLM mal configurado: %s", exc)
            raise AgentUnavailable() from exc

        chat_model = getattr(provider, "chat_model", None)
        try:
            if isinstance(chat_model, BaseChatModel):
                trace = self._run_agent(chat_model, message)
            else:
                trace = _Trace(answer=provider.reply(self._plain_messages(message)))
        except Exception as exc:  # noqa: BLE001 - el detalle nunca llega al usuario
            logger.error(
                "Fallo del agente con el proveedor %s (%s).",
                provider.name,
                type(exc).__name__,
            )
            raise AgentUnavailable() from exc

        if not trace.answer or not trace.answer.strip():
            logger.error("El proveedor LLM %s devolvió una respuesta vacía.", provider.name)
            raise AgentUnavailable()

        # La persistencia de la conversación llega en H18.
        return ChatResult(
            conversation_id=conversation_id or uuid4(),
            answer=trace.answer,
            created_at=timezone.now(),
            data={"items": trace.items},
            tools_used=trace.tools_used,
            sources=trace.sources,
        )

    @staticmethod
    def _plain_messages(message: str) -> list[BaseMessage]:
        return [SystemMessage(content=SYSTEM_PROMPT), HumanMessage(content=message)]

    @staticmethod
    def _run_agent(chat_model: BaseChatModel, message: str) -> _Trace:
        agent = create_agent(model=chat_model, tools=build_tools(), system_prompt=SYSTEM_PROMPT)
        state = agent.invoke(
            {"messages": [HumanMessage(content=message)]},
            {"recursion_limit": MAX_AGENT_STEPS},
        )
        return _trace_from_messages(state["messages"])


def _trace_from_messages(messages: list[BaseMessage]) -> _Trace:
    """Respuesta final y resultados de herramientas de una ejecución del agente."""
    final = next((m for m in reversed(messages) if isinstance(m, AIMessage)), None)
    trace = _Trace(answer=extract_text(final) if final is not None else "")
    for msg in messages:
        if not isinstance(msg, ToolMessage):
            continue
        name = msg.name or "herramienta"
        if name not in trace.tools_used:
            trace.tools_used.append(name)
        try:
            result = json.loads(msg.content) if isinstance(msg.content, str) else None
        except json.JSONDecodeError:
            result = None
        if not isinstance(result, dict):
            # Un error que la capa de herramientas no pudo estructurar.
            result = {"ok": False, "data": None, "filtros": {}, "fuente": None, "error": None}
        trace.items.append({"herramienta": name, **result})
        source = result.get("fuente")
        if result.get("ok") and source and source not in trace.sources:
            trace.sources.append(source)
    return trace
