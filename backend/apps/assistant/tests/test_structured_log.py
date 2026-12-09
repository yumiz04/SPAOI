"""Log de la salida estructurada del agente (``AGENT_LOG_STRUCTURED``)."""

from __future__ import annotations

import logging

import pytest
from langchain_core.messages import AIMessage

from apps.assistant.services import STRUCTURED_LOG_ROWS, AgentService, _trimmed

from .fakes import scripted_provider, tool_call

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

QUESTION = "¿Qué bicicletas Mountain hay?"
ANSWER = "Encontré varias bicicletas Mountain."


def _chat(caplog) -> list[str]:
    provider = scripted_provider(
        tool_call("buscar_productos", {"texto": "Mountain"}),
        AIMessage(content=ANSWER),
    )
    with caplog.at_level(logging.INFO, logger="apps.assistant.services"):
        AgentService(provider=provider).chat(message=QUESTION)
    return [record.getMessage() for record in caplog.records]


def test_structured_output_is_not_logged_when_disabled(settings, caplog):
    settings.AGENT_LOG_STRUCTURED = False

    messages = _chat(caplog)

    assert not any("Agente ·" in message for message in messages)


def test_structured_output_is_logged_when_enabled(settings, caplog):
    settings.AGENT_LOG_STRUCTURED = True

    messages = _chat(caplog)

    tool = next(m for m in messages if m.startswith("Agente · herramienta 1/1: buscar_productos"))
    assert '"texto": "Mountain"' in tool
    for field in ('"ok": true', '"filtros"', '"fuente": "AdventureWorks · production.product"'):
        assert field in tool
    assert '"resultados"' in tool

    final = next(m for m in messages if m.startswith("Agente · respuesta estructurada"))
    assert '"tools_used": [\n    "buscar_productos"\n  ]' in final
    assert '"sources"' in final and '"motivo_fin": "respuesta"' in final


def test_logged_result_keeps_only_a_few_short_rows():
    rows = [{"producto_id": n, "descripcion": "x" * 500} for n in range(1, 11)]
    result = {"ok": True, "data": {"total": 10, "resultados": rows}, "filtros": {}, "fuente": "F"}

    trimmed = _trimmed(result)

    shown = trimmed["data"]["resultados"]
    assert [row["producto_id"] for row in shown[:-1]] == list(range(1, STRUCTURED_LOG_ROWS + 1))
    assert shown[-1] == f"… {10 - STRUCTURED_LOG_ROWS} filas más (omitidas en el log)"
    assert len(shown[0]["descripcion"]) <= 200
    assert trimmed["data"]["total"] == 10
    assert result["data"]["resultados"] is rows  # el resultado original no cambia


def test_structured_log_omits_the_user_message_and_the_answer(settings, caplog):
    settings.AGENT_LOG_STRUCTURED = True

    logged = "\n".join(m for m in _chat(caplog) if "Agente ·" in m)

    assert QUESTION not in logged
    assert ANSWER not in logged
