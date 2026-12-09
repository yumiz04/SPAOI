"""Grafo de estados del agente (H26).

Un único agente modelado como ``StateGraph`` de LangGraph con cinco nodos:

- ``interpretar``: arma el prompt del sistema con la pista de intención (H22).
- ``planificar``: el LLM decide si llama herramientas o responde; reintenta
  fallos transitorios del proveedor.
- ``ejecutar_herramienta``: ejecuta las llamadas pedidas con ``run_tool``, que
  valida argumentos y devuelve ``{ok, data, filtros, fuente, error}``.
- ``validar``: revisa los resultados y los límites, y decide si se vuelve a
  planificar o se cierra.
- ``responder``: fija el motivo de salida; si se agotó un límite, redacta un
  aviso determinista en lugar de pedirle al LLM otra respuesta.

Límites por mensaje (``AgentLimits``): llamadas al LLM, llamadas a
herramientas, tokens consumidos y tiempo. El tiempo se comprueba antes de cada
llamada al LLM y antes de ejecutar herramientas: no corta una llamada en curso.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Annotated, Any, Literal, TypedDict

import httpx
from django.conf import settings
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from apps.assistant.tools import build_tools
from apps.assistant.tools.registry import run_tool

logger = logging.getLogger(__name__)

NODES = ("interpretar", "planificar", "ejecutar_herramienta", "validar", "responder")

# Motivos de salida del grafo. ``respuesta`` es la salida normal.
EXIT_REASONS = (
    "respuesta",
    "limite_iteraciones",
    "limite_herramientas",
    "limite_tokens",
    "limite_tiempo",
    "llamadas_repetidas",
)

_LIMIT_MESSAGES = {
    "limite_iteraciones": "se alcanzó el número máximo de pasos de razonamiento",
    "limite_herramientas": "se alcanzó el número máximo de consultas a herramientas",
    "limite_tokens": "se alcanzó el presupuesto de tokens por mensaje",
    "limite_tiempo": "se alcanzó el tiempo máximo por mensaje",
    "llamadas_repetidas": "el agente repitió consultas que ya había hecho",
}

# Códigos HTTP de fallos transitorios del proveedor que vale la pena reintentar.
_TRANSIENT_STATUS = {500, 502, 503, 504}


@dataclass(frozen=True)
class AgentLimits:
    """Límites de una ejecución del agente para un mensaje."""

    max_iteraciones: int = 6
    max_herramientas: int = 8
    max_tokens: int = 40_000
    max_segundos: float = 300.0
    reintentos: int = 1
    espera_reintento: float = 1.0

    @classmethod
    def from_settings(cls) -> AgentLimits:
        return cls(
            max_iteraciones=settings.AGENT_MAX_ITERATIONS,
            max_herramientas=settings.AGENT_MAX_TOOL_CALLS,
            max_tokens=settings.AGENT_TOKEN_BUDGET,
            max_segundos=settings.AGENT_TIMEOUT_SECONDS,
            reintentos=settings.AGENT_LLM_RETRIES,
        )

    @property
    def recursion_limit(self) -> int:
        # Red de seguridad de LangGraph: cada iteración recorre como mucho
        # planificar → ejecutar_herramienta → validar, más interpretar y responder.
        return self.max_iteraciones * 3 + 5


class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    system_prompt: str
    inicio: float
    iteraciones: int
    herramientas: int
    tokens: int
    reintentos: int
    motivo_fin: str | None


def is_transient(exc: Exception) -> bool:
    """Fallo del proveedor que puede desaparecer al reintentar (red, tiempo, 5xx)."""
    if isinstance(exc, TimeoutError | ConnectionError | httpx.TransportError):
        return True
    return getattr(exc, "status_code", None) in _TRANSIENT_STATUS


def limit_message(reason: str, *, with_results: bool) -> str:
    """Aviso al usuario cuando el grafo sale por un límite."""
    detail = _LIMIT_MESSAGES[reason]
    partial = (
        " Abajo se muestran los resultados obtenidos hasta ese momento."
        if with_results
        else " No se obtuvieron resultados."
    )
    return (
        f"No pude completar la respuesta: {detail}.{partial} "
        "Prueba con una pregunta más concreta (producto, periodo o ubicación)."
    )


def _tokens(message: AIMessage) -> int:
    usage = message.usage_metadata or {}
    return int(usage.get("total_tokens") or 0)


def _call_key(call: dict[str, Any]) -> tuple[str, str]:
    return call.get("name") or "", repr(sorted((call.get("args") or {}).items()))


def build_agent_graph(
    chat_model: BaseChatModel,
    *,
    interpret: Callable[[str], str],
    limits: AgentLimits,
    sleep: Callable[[float], None] = time.sleep,
):
    """Compila el grafo del agente para ``chat_model``.

    ``interpret`` recibe el mensaje del usuario y devuelve el prompt del sistema.
    """
    model = chat_model.bind_tools(build_tools())

    def interpretar(state: AgentState) -> AgentState:
        question = next(
            (m for m in reversed(state["messages"]) if isinstance(m, HumanMessage)), None
        )
        text = question.content if question is not None else ""
        return {
            "system_prompt": interpret(text if isinstance(text, str) else str(text)),
            "inicio": time.monotonic(),
            "iteraciones": 0,
            "herramientas": 0,
            "tokens": 0,
            "reintentos": 0,
            "motivo_fin": None,
        }

    def planificar(state: AgentState) -> AgentState:
        if time.monotonic() - state["inicio"] >= limits.max_segundos:
            return {"motivo_fin": "limite_tiempo"}
        messages = [SystemMessage(content=state["system_prompt"]), *state["messages"]]
        retries = state.get("reintentos", 0)
        attempt = 0
        while True:
            try:
                reply = model.invoke(messages)
                break
            except Exception as exc:
                if attempt >= limits.reintentos or not is_transient(exc):
                    raise
                attempt += 1
                retries += 1
                logger.warning(
                    "Fallo transitorio del LLM (%s); reintento %s de %s.",
                    type(exc).__name__,
                    attempt,
                    limits.reintentos,
                )
                sleep(limits.espera_reintento * attempt)
        return {
            "messages": [reply],
            "iteraciones": state.get("iteraciones", 0) + 1,
            "tokens": state.get("tokens", 0) + _tokens(reply),
            "reintentos": retries,
        }

    def ejecutar_herramienta(state: AgentState) -> AgentState:
        last = state["messages"][-1]
        calls = last.tool_calls if isinstance(last, AIMessage) else []
        results: list[ToolMessage] = []
        for call in calls:
            started = time.perf_counter()
            result = run_tool(call["name"], call.get("args"))
            results.append(
                ToolMessage(
                    content=result.to_json(),
                    name=call["name"],
                    tool_call_id=call["id"],
                    artifact={"duracion_ms": round((time.perf_counter() - started) * 1000)},
                )
            )
        return {"messages": results, "herramientas": state.get("herramientas", 0) + len(calls)}

    def validar(state: AgentState) -> AgentState:
        requested = [m for m in state["messages"] if isinstance(m, AIMessage) and m.tool_calls]
        latest = {_call_key(call) for call in requested[-1].tool_calls} if requested else set()
        earlier = {_call_key(call) for m in requested[:-1] for call in m.tool_calls}
        if latest and latest <= earlier:
            return {"motivo_fin": "llamadas_repetidas"}
        return {"motivo_fin": _exceeded(state)}

    def responder(state: AgentState) -> AgentState:
        reason = state.get("motivo_fin") or "respuesta"
        if reason == "respuesta":
            return {"motivo_fin": reason}
        with_results = any(isinstance(m, ToolMessage) for m in state["messages"])
        logger.warning("El agente terminó por %s.", reason)
        return {
            "motivo_fin": reason,
            "messages": [AIMessage(content=limit_message(reason, with_results=with_results))],
        }

    def _exceeded(state: AgentState) -> str | None:
        if state.get("iteraciones", 0) >= limits.max_iteraciones:
            return "limite_iteraciones"
        if state.get("herramientas", 0) >= limits.max_herramientas:
            return "limite_herramientas"
        if state.get("tokens", 0) >= limits.max_tokens:
            return "limite_tokens"
        if time.monotonic() - state["inicio"] >= limits.max_segundos:
            return "limite_tiempo"
        return None

    def after_planning(state: AgentState) -> Literal["ejecutar_herramienta", "responder"]:
        if state.get("motivo_fin"):
            return "responder"
        last = state["messages"][-1]
        if not (isinstance(last, AIMessage) and last.tool_calls):
            return "responder"
        pending = state.get("herramientas", 0) + len(last.tool_calls)
        if pending > limits.max_herramientas:
            return "responder"
        return "ejecutar_herramienta"

    def after_validation(state: AgentState) -> Literal["planificar", "responder"]:
        return "responder" if state.get("motivo_fin") else "planificar"

    def mark_tool_limit(state: AgentState) -> AgentState:
        # La planificación pidió más herramientas de las permitidas: no se ejecutan.
        last = state["messages"][-1]
        if state.get("motivo_fin") or not (isinstance(last, AIMessage) and last.tool_calls):
            return responder(state)
        return responder({**state, "motivo_fin": "limite_herramientas"})

    graph = StateGraph(AgentState)
    graph.add_node("interpretar", interpretar)
    graph.add_node("planificar", planificar)
    graph.add_node("ejecutar_herramienta", ejecutar_herramienta)
    graph.add_node("validar", validar)
    graph.add_node("responder", mark_tool_limit)
    graph.add_edge(START, "interpretar")
    graph.add_edge("interpretar", "planificar")
    graph.add_conditional_edges("planificar", after_planning)
    graph.add_edge("ejecutar_herramienta", "validar")
    graph.add_conditional_edges("validar", after_validation)
    graph.add_edge("responder", END)
    return graph.compile()
