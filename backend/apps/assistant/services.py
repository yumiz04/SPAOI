"""Lógica del agente conversacional.

Un único agente modelado como grafo de estados de LangGraph
(``apps.assistant.graph``, H26) con las herramientas de consulta operativa de
``apps.assistant.tools``. El LLM decide qué herramienta llamar; las herramientas
validan sus argumentos, consultan los selectores de dominio y devuelven
``{ok, data, filtros, fuente, error}``. El grafo aplica los límites de
iteraciones, herramientas, tokens y tiempo y reintenta fallos transitorios. La
respuesta incluye los resultados (``data.items``), las herramientas usadas y
las fuentes citables.

Con un usuario, cada respuesta exitosa se registra (H18) en una sola
transacción: la conversación (nueva o existente), el mensaje del usuario, el
del asistente y un ``EventoAgente`` por llamada a herramienta con argumentos y
resultado resumidos y su duración. Las respuestas fallidas no se guardan; sólo
se registran en el log sin detalles.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID, uuid4

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from apps.assistant.audit import bounded, summarize_arguments, summarize_result
from apps.assistant.exceptions import AgentUnavailable, ProviderConfigurationError
from apps.assistant.graph import AgentLimits, build_agent_graph
from apps.assistant.models import Conversacion, EventoAgente, Mensaje
from apps.assistant.prompts import SYSTEM_PROMPT
from apps.assistant.providers.base import LLMProvider, extract_text
from apps.assistant.providers.factory import build_provider
from apps.reasoning.services import routing_hint

logger = logging.getLogger(__name__)

# Longitud del título derivado del primer mensaje.
TITLE_LENGTH = 80


@dataclass(frozen=True)
class ChatResult:
    """Respuesta normalizada que consume la vista."""

    conversation_id: UUID
    answer: str
    created_at: datetime
    data: dict[str, Any] = field(default_factory=lambda: {"items": []})
    tools_used: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class ToolCall:
    """Llamada a una herramienta: argumentos pedidos por el modelo y resultado."""

    herramienta: str
    argumentos: Any
    resultado: dict[str, Any]
    duracion_ms: int


@dataclass
class AgentTrace:
    """Resultado de una ejecución del agente."""

    answer: str
    items: list[dict[str, Any]] = field(default_factory=list)
    calls: list[ToolCall] = field(default_factory=list)
    tools_used: list[str] = field(default_factory=list)
    sources: list[str] = field(default_factory=list)
    # Motivo de salida del grafo (``graph.EXIT_REASONS``) y consumo de la ejecución.
    motivo_fin: str = "respuesta"
    iteraciones: int = 0
    tokens: int = 0
    reintentos: int = 0


class AgentService:
    """Coordina el prompt, el proveedor LLM, las herramientas y la respuesta."""

    def __init__(self, provider: LLMProvider | None = None) -> None:
        self._provider = provider

    def chat(
        self,
        *,
        message: str,
        user: Any | None = None,
        conversation: Conversacion | None = None,
    ) -> ChatResult:
        """Responde ``message``; con ``user`` registra el intercambio.

        ``conversation`` debe pertenecer a ``user`` (la vista la obtiene con
        ``selectors.get_conversation``); sin ella se crea una nueva. Sin usuario
        no se persiste nada (uso en pruebas unitarias del servicio).
        """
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
                trace = AgentTrace(answer=provider.reply(self._plain_messages(message)))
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

        if user is None:
            conversation_id: UUID = conversation.id if conversation else uuid4()
            created_at = timezone.now()
        else:
            conversation, reply = _record_exchange(user, conversation, message, trace)
            conversation_id, created_at = conversation.id, reply.created_at

        return ChatResult(
            conversation_id=conversation_id,
            answer=trace.answer,
            created_at=created_at,
            data={"items": trace.items},
            tools_used=trace.tools_used,
            sources=trace.sources,
        )

    @staticmethod
    def _plain_messages(message: str) -> list[BaseMessage]:
        return [SystemMessage(content=system_prompt_for(message)), HumanMessage(content=message)]

    @staticmethod
    def _run_agent(chat_model: BaseChatModel, message: str) -> AgentTrace:
        return run_agent(chat_model, message)


def run_agent(
    chat_model: BaseChatModel, message: str, limits: AgentLimits | None = None
) -> AgentTrace:
    """Ejecuta el grafo del agente sobre ``message`` sin persistir nada.

    Devuelve la respuesta y cada llamada a herramienta con sus argumentos y su
    resultado estructurado. Lo usan el chat y la evaluación del agente (H28).
    """
    limits = limits or AgentLimits.from_settings()
    graph = build_agent_graph(chat_model, interpret=system_prompt_for, limits=limits)
    state = graph.invoke(
        {"messages": [HumanMessage(content=message)]},
        {"recursion_limit": limits.recursion_limit},
    )
    trace = _trace_from_messages(state["messages"])
    trace.motivo_fin = state.get("motivo_fin") or "respuesta"
    trace.iteraciones = state.get("iteraciones", 0)
    trace.tokens = state.get("tokens", 0)
    trace.reintentos = state.get("reintentos", 0)
    logger.info(
        "Agente: salida %s tras %s iteraciones, %s herramientas, %s tokens y %s reintentos.",
        trace.motivo_fin,
        trace.iteraciones,
        len(trace.calls),
        trace.tokens,
        trace.reintentos,
    )
    if settings.AGENT_LOG_STRUCTURED:
        _log_structured(trace)
    return trace


# Filas de ``data.resultados`` que se escriben en el log estructurado.
STRUCTURED_LOG_ROWS = 3


def _trimmed(result: dict[str, Any]) -> dict[str, Any]:
    """Resultado de herramienta acotado para el log: pocas filas y textos cortos."""
    data = result.get("data")
    if not isinstance(data, dict):
        return bounded(result)
    rows = data.get("resultados")
    shown: Any = rows
    if isinstance(rows, list):
        shown = [bounded(row) for row in rows[:STRUCTURED_LOG_ROWS]]
        if len(rows) > STRUCTURED_LOG_ROWS:
            shown.append(f"… {len(rows) - STRUCTURED_LOG_ROWS} filas más (omitidas en el log)")
    rest = bounded({key: value for key, value in data.items() if key != "resultados"})
    head = bounded({key: value for key, value in result.items() if key != "data"})
    return {**head, "data": {**rest, "resultados": shown}}


def _as_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, default=str)


def _log_structured(trace: AgentTrace) -> None:
    """Salida estructurada de la ejecución: cada herramienta y la respuesta final.

    No incluye el mensaje del usuario ni el texto de la respuesta: solo los
    argumentos que generó el modelo, los resultados de las herramientas y los
    campos estructurados que recibe el frontend.
    """
    for number, call in enumerate(trace.calls, start=1):
        logger.info(
            "Agente · herramienta %s/%s: %s (%s ms)\nargumentos = %s\nresultado = %s",
            number,
            len(trace.calls),
            call.herramienta,
            call.duracion_ms,
            _as_json(summarize_arguments(call.argumentos)),
            _as_json(_trimmed(call.resultado)),
        )
    logger.info(
        "Agente · respuesta estructurada = %s",
        _as_json(
            {
                "motivo_fin": trace.motivo_fin,
                "tools_used": trace.tools_used,
                "sources": trace.sources,
                "items": [
                    {
                        "herramienta": item.get("herramienta"),
                        "ok": item.get("ok"),
                        "total": (item.get("data") or {}).get("total"),
                        "error": item.get("error"),
                    }
                    for item in trace.items
                ],
                "answer_caracteres": len(trace.answer),
                "tokens": trace.tokens,
            }
        ),
    )


def system_prompt_for(message: str) -> str:
    """Prompt del sistema más la pista bayesiana de intención (H22), si es confiable.

    La pista solo orienta la elección de herramientas: el prompt sigue exigiendo
    obtener los datos con ellas. Si el clasificador falla, se responde sin pista.
    """
    try:
        hint = routing_hint(message)
    except Exception as exc:  # noqa: BLE001 - la pista es opcional
        logger.warning("Clasificador de intención no disponible (%s).", type(exc).__name__)
        return SYSTEM_PROMPT
    return f"{SYSTEM_PROMPT}\n{hint}" if hint else SYSTEM_PROMPT


def _title_from(message: str) -> str:
    line = message.strip().splitlines()[0].strip() if message.strip() else ""
    return line if len(line) <= TITLE_LENGTH else f"{line[: TITLE_LENGTH - 1]}…"


@transaction.atomic
def _record_exchange(
    user: Any, conversation: Conversacion | None, message: str, trace: AgentTrace
) -> tuple[Conversacion, Mensaje]:
    """Guarda el turno del usuario, la respuesta y la auditoría de herramientas."""
    if conversation is None:
        conversation = Conversacion.objects.create(usuario=user, titulo=_title_from(message))
    Mensaje.objects.create(conversacion=conversation, rol=Mensaje.Rol.USUARIO, contenido=message)
    reply = Mensaje.objects.create(
        conversacion=conversation, rol=Mensaje.Rol.ASISTENTE, contenido=trace.answer
    )
    EventoAgente.objects.bulk_create(
        EventoAgente(
            mensaje=reply,
            orden=index,
            herramienta=call.herramienta[:60],
            argumentos_resumidos=summarize_arguments(call.argumentos),
            resultado_resumido=summarize_result(call.resultado),
            ok=bool(call.resultado.get("ok")),
            fuente=str(call.resultado.get("fuente") or "")[:200],
            duracion_ms=call.duracion_ms,
        )
        for index, call in enumerate(trace.calls, start=1)
    )
    logger.info(
        "Conversación %s: respuesta registrada con %s llamadas a herramientas.",
        conversation.id,
        len(trace.calls),
    )
    return conversation, reply


def _duration_ms(message: ToolMessage) -> int:
    artifact = message.artifact if isinstance(message.artifact, dict) else {}
    value = artifact.get("duracion_ms")
    # Sin artefacto, LangChain rechazó los argumentos antes de ejecutar la herramienta.
    return max(int(value), 0) if isinstance(value, int | float) else 0


def _trace_from_messages(messages: list[BaseMessage]) -> AgentTrace:
    """Respuesta final y resultados de herramientas de una ejecución del agente."""
    final = next((m for m in reversed(messages) if isinstance(m, AIMessage)), None)
    trace = AgentTrace(answer=extract_text(final) if final is not None else "")
    requested = {
        call["id"]: call.get("args")
        for msg in messages
        if isinstance(msg, AIMessage)
        for call in msg.tool_calls
        if call.get("id")
    }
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
        trace.calls.append(
            ToolCall(
                herramienta=name,
                argumentos=requested.get(msg.tool_call_id),
                resultado=result,
                duracion_ms=_duration_ms(msg),
            )
        )
        source = result.get("fuente")
        if result.get("ok") and source and source not in trace.sources:
            trace.sources.append(source)
    return trace
