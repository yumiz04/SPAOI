import uuid
from datetime import datetime

import pytest
from django.test import override_settings

from apps.accounts.tests.helpers import login
from apps.assistant.providers.fake import FAKE_ANSWER

pytestmark = pytest.mark.django_db

CHAT_URL = "/api/agent/chat/"


def authenticate(client, user) -> str:
    response = login(client, user)
    assert response.status_code == 200
    return response.json()["csrfToken"]


def post_chat(client, token: str, payload):
    return client.post(CHAT_URL, payload, format="json", HTTP_X_CSRFTOKEN=token)


def test_anonymous_chat_returns_not_authenticated(client):
    response = client.post(CHAT_URL, {"message": "Hola"}, format="json")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_chat_without_csrf_token_is_rejected(client, user):
    login(client, user)

    response = client.post(CHAT_URL, {"message": "Hola"}, format="json")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_chat_requires_message(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {})

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert "message" in error["details"]


def test_chat_rejects_blank_message(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"message": "   "})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert "message" in response.json()["error"]["details"]


def test_chat_rejects_message_over_limit(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"message": "x" * 4001})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert "message" in response.json()["error"]["details"]


def test_chat_rejects_invalid_conversation_id(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"conversation_id": "no-es-uuid", "message": "Hola"})

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"
    assert "conversation_id" in response.json()["error"]["details"]


def test_chat_returns_contract_with_generated_conversation_id(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"message": "¿Qué productos tienen riesgo alto?"})

    assert response.status_code == 200
    payload = response.json()
    assert uuid.UUID(payload["conversation_id"])
    assert payload["answer"] == FAKE_ANSWER
    assert payload["data"] == {"items": []}
    assert payload["tools_used"] == []
    assert payload["sources"] == []
    created_at = datetime.fromisoformat(payload["created_at"].replace("Z", "+00:00"))
    assert created_at.tzinfo is not None


def test_chat_continues_an_existing_conversation(client, user):
    token = authenticate(client, user)
    first = post_chat(client, token, {"message": "Hola"}).json()

    response = post_chat(
        client,
        token,
        {"conversation_id": first["conversation_id"], "message": "¿Y ahora?"},
    )

    assert response.status_code == 200
    assert response.json()["conversation_id"] == first["conversation_id"]


def test_chat_with_unknown_conversation_id_returns_not_found(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"conversation_id": str(uuid.uuid4()), "message": "Hola"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_chat_accepts_null_conversation_id(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"conversation_id": None, "message": "Hola"})

    assert response.status_code == 200
    assert uuid.UUID(response.json()["conversation_id"])


class FailingProvider:
    name = "fallo"
    model = "fallo"

    def reply(self, messages):
        raise RuntimeError("detalle interno que no debe filtrarse")


def test_chat_maps_provider_failure_to_agent_unavailable(client, user, monkeypatch):
    token = authenticate(client, user)
    monkeypatch.setattr("apps.assistant.services.build_provider", FailingProvider)

    response = post_chat(client, token, {"message": "Hola"})

    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "agent_unavailable"
    assert error["message"] == "El asistente no está disponible en este momento."
    assert "detalle interno" not in response.content.decode()


@override_settings(LLM_PROVIDER="inexistente")
def test_chat_with_unknown_provider_returns_agent_unavailable(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"message": "Hola"})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "agent_unavailable"


@override_settings(LLM_PROVIDER="gemini", GEMINI_API_KEY="")
def test_chat_with_unconfigured_provider_returns_agent_unavailable(client, user):
    token = authenticate(client, user)

    response = post_chat(client, token, {"message": "Hola"})

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "agent_unavailable"


def test_chat_rejects_get(client, user):
    login(client, user)

    response = client.get(CHAT_URL)

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"
