"""Proveedor determinista para pruebas y demostraciones sin cuota."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from typing import Any

from langchain_core.callbacks import CallbackManagerForLLMRun
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult

FAKE_ANSWER = (
    "Respuesta simulada del proveedor `fake`. "
    "No interpreta la pregunta ni consulta herramientas: configura un proveedor real "
    "en `LLM_PROVIDER` para obtener datos operativos."
)


# Herramienta que usa el modo con herramientas: busca el texto del usuario en el catálogo.
FAKE_TOOL = "buscar_productos"
_FAKE_TOOL_CALL_ID = "fake-busqueda"
_PUNCTUATION = re.compile(r"[¿?¡!.,;:]+")


class FakeChatModel(BaseChatModel):
    """Modelo de chat determinista.

    Por defecto siempre devuelve la misma respuesta y nunca llama herramientas
    (línea base de la evaluación, H28). Con ``use_tools`` (``FAKE_LLM_TOOLS=true``)
    busca el mensaje del usuario con ``buscar_productos`` y resume el resultado:
    permite probar de extremo a extremo que el agente ejecuta una herramienta y
    responde con datos sin depender de un LLM real (§14.4, H29).
    """

    use_tools: bool = False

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
        if not self.use_tools:
            return ChatResult(generations=[ChatGeneration(message=AIMessage(content=FAKE_ANSWER))])
        result = next((m for m in reversed(messages) if isinstance(m, ToolMessage)), None)
        message = _summary(result) if result is not None else _search(messages)
        return ChatResult(generations=[ChatGeneration(message=message)])


def _search(messages: list[BaseMessage]) -> AIMessage:
    question = next((m for m in reversed(messages) if isinstance(m, HumanMessage)), None)
    text = question.content if question is not None and isinstance(question.content, str) else ""
    term = _PUNCTUATION.sub(" ", text).strip()[:100] or "producto"
    return AIMessage(
        content="",
        tool_calls=[
            {
                "name": FAKE_TOOL,
                "args": {"texto": term},
                "id": _FAKE_TOOL_CALL_ID,
                "type": "tool_call",
            }
        ],
    )


def _summary(message: ToolMessage) -> AIMessage:
    """Resume el resultado de la herramienta sin añadir datos propios."""
    try:
        result = json.loads(message.content) if isinstance(message.content, str) else {}
    except json.JSONDecodeError:
        result = {}
    if not result.get("ok"):
        return AIMessage(content="No fue posible obtener el dato: la consulta falló.")
    data = result.get("data") or {}
    names = [str(row.get("name")) for row in data.get("resultados", [])[:3] if row.get("name")]
    if not data.get("total"):
        return AIMessage(content="No encontré productos que coincidan con la búsqueda.")
    listed = "; ".join(names)
    return AIMessage(
        content=(
            f"Encontré {data['total']} productos en el catálogo (dato histórico). "
            f"Primeros resultados: {listed}. Fuente: {result.get('fuente')}."
        )
    )
