"""Pruebas de H17: el agente usa herramientas, pide aclaraciones e informa fallos."""

from __future__ import annotations

import json

import pytest
from langchain_core.messages import AIMessage, ToolMessage

from apps.accounts.tests.helpers import login
from apps.assistant.services import AgentService
from apps.assistant.tools import TOOLS_BY_NAME
from apps.assistant.tools.registry import FAILURE_MESSAGE, MISSING_DATA_HINT

from .fakes import scripted_provider, tool_call

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def _tool_messages(provider) -> list[ToolMessage]:
    last_turn = provider.chat_model.received[-1]
    return [message for message in last_turn if isinstance(message, ToolMessage)]


def test_agent_binds_the_operational_tools():
    provider = scripted_provider(AIMessage(content="Hola."))

    AgentService(provider=provider).chat(message="Hola")

    assert set(provider.chat_model.bound_tools) == set(TOOLS_BY_NAME)


def test_agent_calls_tools_and_returns_structured_results():
    provider = scripted_provider(
        tool_call("buscar_productos", {"texto": "Mountain-100 Black, 42"}),
        tool_call("consultar_existencias", {"producto_id": 776}),
        AIMessage(content="Hay 194 unidades del producto 776 en 2 ubicaciones."),
    )

    result = AgentService(provider=provider).chat(message="¿Cuántas Mountain-100 Black 42 hay?")

    assert result.answer == "Hay 194 unidades del producto 776 en 2 ubicaciones."
    assert result.tools_used == ["buscar_productos", "consultar_existencias"]
    assert result.sources == [
        "AdventureWorks · production.product",
        "AdventureWorks · production.productinventory",
    ]
    stock = result.data["items"][1]
    assert stock["herramienta"] == "consultar_existencias"
    assert stock["ok"] is True
    assert stock["filtros"] == {"producto_id": 776, "limite": 20}
    assert stock["data"]["total_unidades"] == 194

    # El modelo recibió el resultado estructurado de la herramienta.
    content = json.loads(_tool_messages(provider)[-1].content)
    assert set(content) == {"ok", "data", "filtros", "fuente", "error"}


def test_missing_data_reaches_the_model_as_a_clarification_request():
    provider = scripted_provider(
        tool_call("consultar_movimientos", {"producto_id": 870}),
        AIMessage(content="¿Qué periodo quieres consultar?"),
    )

    result = AgentService(provider=provider).chat(message="Movimientos de la botella")

    content = json.loads(_tool_messages(provider)[0].content)
    assert content["ok"] is False
    assert content["error"].startswith(MISSING_DATA_HINT)
    assert "fecha_desde" in content["error"]
    assert result.answer == "¿Qué periodo quieres consultar?"
    assert result.sources == []
    assert result.data["items"][0]["ok"] is False


def test_empty_results_are_explicit():
    provider = scripted_provider(
        tool_call("consultar_existencias", {"producto_id": 999}),
        AIMessage(content="No hay existencias registradas para el producto 999."),
    )

    result = AgentService(provider=provider).chat(message="Existencias del 999")

    item = result.data["items"][0]
    assert item["ok"] is True
    assert item["data"]["total"] == 0
    assert any("no devolvió resultados" in nota for nota in item["data"]["notas"])


def test_tool_failure_is_reported_to_the_model(monkeypatch):
    spec = TOOLS_BY_NAME["consultar_proveedores"]

    def explode(args):
        raise RuntimeError("detalle interno")

    monkeypatch.setitem(
        TOOLS_BY_NAME,
        "consultar_proveedores",
        type(spec)(spec.name, spec.description, spec.schema, explode, spec.fuente),
    )
    provider = scripted_provider(
        tool_call("consultar_proveedores", {"texto": "green"}),
        AIMessage(content="No fue posible obtener los proveedores."),
    )

    result = AgentService(provider=provider).chat(message="Proveedores Green")

    content = json.loads(_tool_messages(provider)[0].content)
    assert content == {
        "ok": False,
        "data": None,
        "filtros": {"texto": "green", "limite": 20},
        "fuente": spec.fuente,
        "error": FAILURE_MESSAGE,
    }
    assert "detalle interno" not in json.dumps(result.data)
    assert result.sources == []


def test_invalid_argument_types_from_the_model_are_structured():
    provider = scripted_provider(
        tool_call("consultar_existencias", {"producto_id": "setecientos"}),
        AIMessage(content="¿Qué producto?"),
    )

    result = AgentService(provider=provider).chat(message="Existencias")

    item = result.data["items"][0]
    assert item["ok"] is False
    assert item["error"].startswith(MISSING_DATA_HINT)


def test_runaway_tool_loop_is_cut_and_reported():
    # El modelo repite la misma consulta sin fin: el grafo la corta (H26) y lo dice.
    loop = [tool_call("consultar_proveedores", {}) for _ in range(20)]
    provider = scripted_provider(*loop)

    result = AgentService(provider=provider).chat(message="Proveedores")

    assert "repitió consultas" in result.answer
    assert len(provider.chat_model.received) == 2


def test_chat_endpoint_returns_tools_and_sources(client, user, monkeypatch):
    provider = scripted_provider(
        tool_call("consultar_proveedores", {"texto": "Green Lake"}),
        AIMessage(content="Green Lake Bike Company declara 45 días de entrega."),
    )
    monkeypatch.setattr("apps.assistant.services.build_provider", lambda: provider)
    token = login(client, user).json()["csrfToken"]

    response = client.post(
        "/api/agent/chat/",
        {"message": "¿Qué lead time tiene Green Lake?"},
        format="json",
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 200
    body = response.json()
    assert body["tools_used"] == ["consultar_proveedores"]
    assert body["sources"] == ["AdventureWorks · purchasing.vendor, purchasing.productvendor"]
    assert body["data"]["items"][0]["data"]["resultados"][0]["name"] == "Green Lake Bike Company"
