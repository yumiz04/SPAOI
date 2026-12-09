"""Pruebas de H18: registro de conversaciones y auditoría de herramientas."""

from __future__ import annotations

import uuid
from dataclasses import replace

import pytest
from langchain_core.messages import AIMessage

from apps.accounts.tests.helpers import create_user, login
from apps.assistant.audit import REDACTED, summarize_arguments, summarize_result
from apps.assistant.exceptions import AgentUnavailable
from apps.assistant.models import Conversacion, EventoAgente, Mensaje
from apps.assistant.providers.base import LangChainProvider
from apps.assistant.services import TITLE_LENGTH, AgentService
from apps.assistant.tools import TOOLS_BY_NAME

from .fakes import FlakyChatModel, scripted_provider, tool_call

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

CONVERSATIONS_URL = "/api/agent/conversations/"
GREEN_LAKE_SOURCE = "AdventureWorks · purchasing.vendor, purchasing.productvendor"


def _supplier_provider():
    return scripted_provider(
        tool_call("consultar_proveedores", {"texto": "Green Lake"}),
        AIMessage(content="Green Lake Bike Company declara 45 días de entrega."),
    )


def _chat(client, user, message: str, conversation_id: str | None = None):
    token = login(client, user).json()["csrfToken"]
    payload = {"message": message}
    if conversation_id:
        payload["conversation_id"] = conversation_id
    return client.post("/api/agent/chat/", payload, format="json", HTTP_X_CSRFTOKEN=token)


# --- Persistencia -------------------------------------------------------------------------


def test_chat_persists_conversation_messages_and_tool_events(user):
    result = AgentService(provider=_supplier_provider()).chat(
        message="¿Qué lead time tiene Green Lake?\nGracias", user=user
    )

    conversation = Conversacion.objects.get(id=result.conversation_id)
    assert conversation.usuario == user
    assert conversation.titulo == "¿Qué lead time tiene Green Lake?"
    messages = list(conversation.mensajes.order_by("id"))
    assert [(m.rol, m.contenido) for m in messages] == [
        ("user", "¿Qué lead time tiene Green Lake?\nGracias"),
        ("assistant", "Green Lake Bike Company declara 45 días de entrega."),
    ]
    assert result.created_at == messages[1].created_at

    event = EventoAgente.objects.get()
    assert event.mensaje == messages[1]
    assert event.orden == 1
    assert event.herramienta == "consultar_proveedores"
    assert event.ok is True
    assert event.fuente == GREEN_LAKE_SOURCE
    assert event.argumentos_resumidos == {"texto": "Green Lake"}
    assert event.resultado_resumido == {"ok": True, "total": 1, "mostrados": 1, "truncado": False}
    assert event.duracion_ms >= 0


def test_tool_duration_is_measured(user, monkeypatch):
    import time

    from apps.assistant.tools import operational

    original = operational.consultar_proveedores

    def slow(args):
        time.sleep(0.03)
        return original(args)

    monkeypatch.setattr(
        "apps.assistant.tools.registry.TOOLS_BY_NAME",
        {
            **TOOLS_BY_NAME,
            "consultar_proveedores": replace(TOOLS_BY_NAME["consultar_proveedores"], handler=slow),
        },
    )

    AgentService(provider=_supplier_provider()).chat(message="Green Lake", user=user)

    assert EventoAgente.objects.get().duracion_ms >= 25


def test_tool_result_rows_are_not_stored(user):
    AgentService(provider=_supplier_provider()).chat(message="Green Lake", user=user)

    event = EventoAgente.objects.get()
    assert "resultados" not in event.resultado_resumido
    assert "Green Lake Bike Company" not in str(event.resultado_resumido)


def test_every_tool_call_is_recorded_in_order(user):
    provider = scripted_provider(
        tool_call("buscar_productos", {"texto": "Mountain-100 Black, 42"}),
        tool_call("consultar_existencias", {"producto_id": 776}),
        AIMessage(content="Hay existencias."),
    )

    AgentService(provider=provider).chat(message="Existencias de la Mountain-100", user=user)

    events = list(EventoAgente.objects.order_by("orden"))
    assert [(e.orden, e.herramienta) for e in events] == [
        (1, "buscar_productos"),
        (2, "consultar_existencias"),
    ]
    assert events[1].argumentos_resumidos == {"producto_id": 776}


def test_failed_and_invalid_tool_calls_are_audited(user):
    provider = scripted_provider(
        tool_call("consultar_movimientos", {"producto_id": 870}),
        tool_call("consultar_existencias", {"producto_id": "no-es-numero"}),
        AIMessage(content="Necesito el periodo."),
    )

    AgentService(provider=provider).chat(message="Movimientos de la botella", user=user)

    missing, invalid = EventoAgente.objects.order_by("orden")
    assert missing.ok is False
    assert missing.fuente == "AdventureWorks · production.transactionhistory"
    assert missing.resultado_resumido["ok"] is False
    assert "fecha_desde" in missing.resultado_resumido["error"]
    assert invalid.ok is False
    assert invalid.argumentos_resumidos == {"producto_id": "no-es-numero"}
    assert invalid.duracion_ms >= 0


def test_continuing_a_conversation_appends_messages(user):
    service = AgentService(provider=scripted_provider(AIMessage(content="Primera.")))
    first = service.chat(message="Hola", user=user)
    conversation = Conversacion.objects.get(id=first.conversation_id)

    second = AgentService(provider=scripted_provider(AIMessage(content="Segunda."))).chat(
        message="Otra pregunta", user=user, conversation=conversation
    )

    assert second.conversation_id == first.conversation_id
    assert Conversacion.objects.count() == 1
    assert conversation.mensajes.count() == 4
    assert conversation.titulo == "Hola"


def test_failed_answer_is_not_persisted(user):
    broken = FlakyChatModel(script=[AIMessage(content="No llega.")], failures=1, transient=False)
    provider = LangChainProvider(name="guion", model="guion", chat_model=broken)

    with pytest.raises(AgentUnavailable):
        AgentService(provider=provider).chat(message="Proveedores", user=user)

    assert not Conversacion.objects.exists()
    assert not Mensaje.objects.exists()
    assert not EventoAgente.objects.exists()


def test_long_first_message_is_shortened_for_the_title(user):
    result = AgentService(provider=scripted_provider(AIMessage(content="Ok."))).chat(
        message="x" * 500, user=user
    )

    title = Conversacion.objects.get(id=result.conversation_id).titulo
    assert len(title) == TITLE_LENGTH
    assert title.endswith("…")


# --- Resúmenes sin secretos ---------------------------------------------------------------


def test_arguments_summary_redacts_secret_like_keys():
    summary = summarize_arguments(
        {"texto": "Green", "api_key": "sk-123", "Password": "x", "token_acceso": "t"}
    )

    assert summary == {
        "texto": "Green",
        "api_key": REDACTED,
        "Password": REDACTED,
        "token_acceso": REDACTED,
    }


def test_arguments_summary_limits_size():
    summary = summarize_arguments({"texto": "a" * 1000, "lista": list(range(100))})

    assert len(summary["texto"]) == 200
    assert len(summary["lista"]) == 21
    assert summary["lista"][-1] == "80 elementos más"


def test_result_summary_keeps_counts_and_error_only():
    summary = summarize_result(
        {
            "ok": True,
            "data": {"total": 3, "mostrados": 2, "truncado": True, "resultados": [{"a": 1}]},
            "filtros": {"texto": "x"},
            "fuente": "AdventureWorks",
            "error": None,
        }
    )

    assert summary == {"ok": True, "total": 3, "mostrados": 2, "truncado": True}


def test_events_never_store_session_or_secret_values(user, settings):
    settings.GEMINI_API_KEY = "clave-super-secreta"
    AgentService(provider=_supplier_provider()).chat(message="Green Lake", user=user)

    stored = str(list(EventoAgente.objects.values()))
    assert "clave-super-secreta" not in stored
    assert "sessionid" not in stored


# --- API de historial ---------------------------------------------------------------------


def test_conversations_require_authentication(client):
    assert client.get(CONVERSATIONS_URL).status_code == 403
    assert client.get(f"{CONVERSATIONS_URL}{uuid.uuid4()}/").status_code == 403


def test_list_returns_only_the_users_conversations(client, user, monkeypatch):
    monkeypatch.setattr("apps.assistant.services.build_provider", _supplier_provider)
    other = create_user("otra_persona")
    AgentService(provider=scripted_provider(AIMessage(content="Ajena."))).chat(
        message="Conversación ajena", user=other
    )
    first = _chat(client, user, "Primera conversación").json()
    second = _chat(client, user, "Segunda conversación").json()

    response = client.get(CONVERSATIONS_URL)

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    assert [item["id"] for item in body["results"]] == [
        second["conversation_id"],
        first["conversation_id"],
    ]
    assert body["results"][0]["title"] == "Segunda conversación"
    assert set(body["results"][0]) == {"id", "title", "created_at"}


def test_list_is_paginated(client, user):
    for index in range(3):
        Conversacion.objects.create(usuario=user, titulo=f"C{index}")
    client.force_login(user)

    body = client.get(CONVERSATIONS_URL, {"page_size": 2}).json()

    assert body["count"] == 3
    assert len(body["results"]) == 2
    assert body["next"] is not None


def test_detail_returns_messages_with_tools_and_sources(client, user, monkeypatch):
    monkeypatch.setattr("apps.assistant.services.build_provider", _supplier_provider)
    conversation_id = _chat(client, user, "¿Qué lead time tiene Green Lake?").json()[
        "conversation_id"
    ]

    response = client.get(f"{CONVERSATIONS_URL}{conversation_id}/")

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == conversation_id
    assert body["title"] == "¿Qué lead time tiene Green Lake?"
    user_message, reply = body["messages"]
    assert user_message["role"] == "user"
    assert "tools_used" not in user_message
    assert reply["role"] == "assistant"
    assert reply["content"] == "Green Lake Bike Company declara 45 días de entrega."
    assert reply["tools_used"] == ["consultar_proveedores"]
    assert reply["sources"] == [GREEN_LAKE_SOURCE]
    assert isinstance(reply["id"], int)


def test_detail_of_another_users_conversation_is_not_found(client, user):
    other = create_user("otra_persona")
    foreign = Conversacion.objects.create(usuario=other, titulo="Ajena")
    client.force_login(user)

    response = client.get(f"{CONVERSATIONS_URL}{foreign.id}/")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_chat_cannot_write_into_another_users_conversation(client, user):
    other = create_user("otra_persona")
    foreign = Conversacion.objects.create(usuario=other, titulo="Ajena")

    response = _chat(client, user, "Hola", conversation_id=str(foreign.id))

    assert response.status_code == 404
    assert not foreign.mensajes.exists()


def test_unknown_conversation_detail_is_not_found(client, user):
    client.force_login(user)

    assert client.get(f"{CONVERSATIONS_URL}{uuid.uuid4()}/").status_code == 404


# --- Admin de Django ----------------------------------------------------------------------


@pytest.fixture
def superuser():
    return create_user("auditor", is_staff=True, is_superuser=True)


def test_admin_lists_conversations_messages_and_events(client, user, superuser):
    AgentService(provider=_supplier_provider()).chat(message="Green Lake", user=user)
    conversation = Conversacion.objects.get()
    message = Mensaje.objects.get(rol="assistant")
    event = EventoAgente.objects.get()
    client.force_login(superuser)

    pages = [
        "/admin/assistant/conversacion/",
        f"/admin/assistant/conversacion/{conversation.pk}/change/",
        "/admin/assistant/mensaje/",
        f"/admin/assistant/mensaje/{message.pk}/change/",
        "/admin/assistant/eventoagente/",
        f"/admin/assistant/eventoagente/{event.pk}/change/",
        "/admin/assistant/eventoagente/?herramienta=consultar_proveedores&ok__exact=1",
    ]
    for url in pages:
        response = client.get(url)
        assert response.status_code == 200, url
    listing = client.get("/admin/assistant/eventoagente/").content.decode()
    assert "consultar_proveedores" in listing


def test_admin_audit_is_read_only(client, user, superuser):
    AgentService(provider=_supplier_provider()).chat(message="Green Lake", user=user)
    event = EventoAgente.objects.get()
    client.force_login(superuser)

    assert client.get("/admin/assistant/eventoagente/add/").status_code == 403
    assert client.get("/admin/assistant/conversacion/add/").status_code == 403
    response = client.post(
        f"/admin/assistant/eventoagente/{event.pk}/change/", {"herramienta": "otra"}
    )
    assert response.status_code == 403
    event.refresh_from_db()
    assert event.herramienta == "consultar_proveedores"


def test_regular_staff_cannot_delete_audit_records(client, user):
    from django.contrib.auth.models import Permission

    staff = create_user("staff", is_staff=True)
    staff.user_permissions.add(*Permission.objects.filter(content_type__app_label="assistant"))
    AgentService(provider=_supplier_provider()).chat(message="Green Lake", user=user)
    event = EventoAgente.objects.get()
    client.force_login(staff)

    assert client.get(f"/admin/assistant/eventoagente/{event.pk}/delete/").status_code == 403
    assert client.get("/admin/assistant/eventoagente/").status_code == 200
