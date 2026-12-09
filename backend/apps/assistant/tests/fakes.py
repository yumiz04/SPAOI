"""Modelo de chat guionizado para probar el agente sin una API real."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from itertools import count
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult
from pydantic import Field

from apps.assistant.providers.base import LangChainProvider

_ids = count(1)


def tool_call(name: str, args: dict[str, Any]) -> AIMessage:
    """Turno del modelo que pide ejecutar una herramienta."""
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": args, "id": f"call_{next(_ids)}", "type": "tool_call"}],
    )


class ScriptedChatModel(BaseChatModel):
    """Devuelve los turnos del guion en orden y guarda lo que recibió en cada uno."""

    script: list[AIMessage]
    received: list[list[BaseMessage]] = Field(default_factory=list)
    bound_tools: list[str] = Field(default_factory=list)

    @property
    def _llm_type(self) -> str:
        return "spaoi-scripted"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Callable | Any],
        **kwargs: Any,
    ) -> ScriptedChatModel:
        self.bound_tools = [getattr(tool, "name", str(tool)) for tool in tools]
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        turn = len(self.received)
        self.received.append(list(messages))
        message = self.script[turn] if turn < len(self.script) else AIMessage(content="Fin.")
        return ChatResult(generations=[ChatGeneration(message=message)])


class FlakyChatModel(ScriptedChatModel):
    """Falla ``failures`` veces (transitorio o no) antes de seguir el guion."""

    failures: int = 0
    transient: bool = True

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        if self.failures > 0:
            self.failures -= 1
            raise TimeoutError("lento") if self.transient else ValueError("respuesta inválida")
        return super()._generate(messages, stop, run_manager, **kwargs)


def scripted_provider(*script: AIMessage) -> LangChainProvider:
    return LangChainProvider(
        name="guion", model="guion", chat_model=ScriptedChatModel(script=list(script))
    )
