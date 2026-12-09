"""Pruebas de H26: grafo de estados del agente, límites, reintentos y salidas."""

from __future__ import annotations

import httpx
import pytest
from langchain_core.messages import AIMessage

from apps.assistant.graph import NODES, AgentLimits, build_agent_graph, is_transient
from apps.assistant.services import AgentService, run_agent

from .fakes import FlakyChatModel, ScriptedChatModel, scripted_provider, tool_call

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

NO_WAIT = {"espera_reintento": 0.0}


def _model(*script: AIMessage) -> ScriptedChatModel:
    return ScriptedChatModel(script=list(script))


def _answer(text: str = "Listo.", tokens: int = 0) -> AIMessage:
    usage = {"input_tokens": tokens, "output_tokens": 0, "total_tokens": tokens}
    return AIMessage(content=text, usage_metadata=usage if tokens else None)


def test_graph_has_the_specified_nodes():
    graph = build_agent_graph(_model(), interpret=lambda text: "prompt", limits=AgentLimits())

    nodes = set(graph.get_graph().nodes) - {"__start__", "__end__"}

    assert nodes == set(NODES)


def test_normal_path_interprets_plans_executes_validates_and_answers():
    model = _model(
        tool_call("consultar_proveedores", {"texto": "Bike"}), _answer("Hay proveedores.")
    )
    trace = run_agent(model, "Proveedores con Bike", AgentLimits(**NO_WAIT))

    assert trace.answer == "Hay proveedores."
    assert trace.motivo_fin == "respuesta"
    assert trace.iteraciones == 2
    assert [call.herramienta for call in trace.calls] == ["consultar_proveedores"]
    # ``interpretar`` arma el prompt del sistema que recibe cada planificación.
    assert model.received[0][0].type == "system"


def test_interpret_node_receives_the_user_message():
    received: list[str] = []

    def interpret(text: str) -> str:
        received.append(text)
        return "prompt"

    graph = build_agent_graph(_model(_answer()), interpret=interpret, limits=AgentLimits())
    graph.invoke({"messages": [("user", "¿Existencias del 870?")]})

    assert received == ["¿Existencias del 870?"]


def test_iteration_limit_stops_with_an_explicit_message():
    model = _model(
        tool_call("consultar_proveedores", {"texto": "A"}),
        tool_call("consultar_proveedores", {"texto": "B"}),
        tool_call("consultar_proveedores", {"texto": "C"}),
    )

    trace = run_agent(model, "Proveedores", AgentLimits(max_iteraciones=2, **NO_WAIT))

    assert trace.motivo_fin == "limite_iteraciones"
    assert len(model.received) == 2
    assert "número máximo de pasos" in trace.answer
    assert "resultados obtenidos" in trace.answer
    assert len(trace.calls) == 2


def test_tool_limit_does_not_run_calls_beyond_the_budget():
    burst = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "consultar_proveedores",
                "args": {"texto": t},
                "id": f"c{t}",
                "type": "tool_call",
            }
            for t in ("A", "B", "C")
        ],
    )

    trace = run_agent(_model(burst), "Proveedores", AgentLimits(max_herramientas=2, **NO_WAIT))

    assert trace.motivo_fin == "limite_herramientas"
    assert trace.calls == []
    assert "No se obtuvieron resultados" in trace.answer


def test_token_budget_stops_further_planning():
    model = _model(
        AIMessage(
            content="",
            tool_calls=tool_call("consultar_proveedores", {}).tool_calls,
            usage_metadata={"input_tokens": 900, "output_tokens": 200, "total_tokens": 1100},
        ),
        _answer("No debería llegar aquí."),
    )

    trace = run_agent(model, "Proveedores", AgentLimits(max_tokens=1000, **NO_WAIT))

    assert trace.motivo_fin == "limite_tokens"
    assert trace.tokens == 1100
    assert len(model.received) == 1


def test_a_final_answer_is_kept_even_over_the_token_budget():
    trace = run_agent(_model(_answer("Hola.", tokens=5000)), "Hola", AgentLimits(max_tokens=10))

    assert trace.motivo_fin == "respuesta"
    assert trace.answer == "Hola."


def test_time_limit_is_checked_before_calling_the_model():
    model = _model(_answer())

    trace = run_agent(model, "Hola", AgentLimits(max_segundos=0, **NO_WAIT))

    assert trace.motivo_fin == "limite_tiempo"
    assert model.received == []
    assert "tiempo máximo" in trace.answer


def test_repeated_identical_calls_end_the_loop():
    model = _model(*[tool_call("consultar_proveedores", {"texto": "Bike"}) for _ in range(5)])

    trace = run_agent(model, "Proveedores", AgentLimits(**NO_WAIT))

    assert trace.motivo_fin == "llamadas_repetidas"
    assert len(model.received) == 2


def test_transient_provider_failures_are_retried():
    model = FlakyChatModel(script=[_answer("Respondido.")], failures=1)

    trace = run_agent(model, "Hola", AgentLimits(reintentos=1, **NO_WAIT))

    assert trace.answer == "Respondido."
    assert trace.reintentos == 1


def test_retries_are_bounded():
    model = FlakyChatModel(script=[_answer()], failures=3)

    with pytest.raises(TimeoutError):
        run_agent(model, "Hola", AgentLimits(reintentos=2, **NO_WAIT))


def test_non_transient_failures_are_not_retried():
    model = FlakyChatModel(script=[_answer()], failures=1, transient=False)

    with pytest.raises(ValueError):
        run_agent(model, "Hola", AgentLimits(reintentos=3, **NO_WAIT))
    assert model.failures == 0
    assert model.received == []


def test_transient_errors_are_recognized():
    assert is_transient(TimeoutError())
    assert is_transient(httpx.ConnectError("sin conexión"))
    assert not is_transient(ValueError())

    class ServerError(Exception):
        status_code = 503

    assert is_transient(ServerError())


def test_chat_returns_the_limit_message_instead_of_failing(settings):
    settings.AGENT_MAX_ITERATIONS = 1
    provider = scripted_provider(
        tool_call("consultar_proveedores", {"texto": "Bike"}), _answer("No llega.")
    )

    result = AgentService(provider=provider).chat(message="Proveedores")

    assert "número máximo de pasos" in result.answer
    assert result.tools_used == ["consultar_proveedores"]


def test_limits_come_from_settings(settings):
    settings.AGENT_MAX_ITERATIONS = 3
    settings.AGENT_MAX_TOOL_CALLS = 4
    settings.AGENT_TOKEN_BUDGET = 500
    settings.AGENT_TIMEOUT_SECONDS = 9.5
    settings.AGENT_LLM_RETRIES = 0

    limits = AgentLimits.from_settings()

    assert (limits.max_iteraciones, limits.max_herramientas, limits.max_tokens) == (3, 4, 500)
    assert (limits.max_segundos, limits.reintentos) == (9.5, 0)
    assert limits.recursion_limit > limits.max_iteraciones * 3
