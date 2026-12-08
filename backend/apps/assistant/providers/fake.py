"""Proveedor determinista para pruebas y demostraciones sin cuota."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage
from langchain_core.outputs import ChatGeneration, ChatResult

FAKE_ANSWER = (
    "Respuesta simulada del proveedor `fake`. "
    "No interpreta la pregunta ni consulta herramientas: configura un proveedor real "
    "en `LLM_PROVIDER` para obtener datos operativos."
)


class FakeChatModel(BaseChatModel):
    """Modelo de chat que siempre devuelve la misma respuesta."""

    @property
    def _llm_type(self) -> str:
        return "spaoi-fake"

    def bind_tools(
        self,
        tools: Sequence[dict[str, Any] | type | Callable | Any],
        **kwargs: Any,
    ) -> FakeChatModel:
        """Acepta las herramientas del agente pero nunca las llama."""
        return self

    def _generate(
        self,
        messages: list[BaseMessage],
        stop: list[str] | None = None,
        run_manager: CallbackManagerForLLMRun | None = None,
        **kwargs: Any,
    ) -> ChatResult:
        return ChatResult(generations=[ChatGeneration(message=AIMessage(content=FAKE_ANSWER))])
