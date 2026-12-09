import pytest
from django.test import override_settings
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from apps.assistant.exceptions import ProviderConfigurationError
from apps.assistant.providers.base import extract_text
from apps.assistant.providers.factory import build_provider
from apps.assistant.providers.fake import FAKE_ANSWER, FakeChatModel


def messages():
    return [SystemMessage(content="Reglas"), HumanMessage(content="Hola")]


def test_fake_provider_is_deterministic():
    provider = build_provider()

    assert provider.name == "fake"
    assert provider.reply(messages()) == FAKE_ANSWER
    assert provider.reply(messages()) == FAKE_ANSWER


def test_fake_model_is_a_langchain_chat_model():
    response = FakeChatModel().invoke([HumanMessage(content="Hola")])

    assert response.content == FAKE_ANSWER


def test_extract_text_from_plain_content():
    assert extract_text(AIMessage(content="  respuesta  ")) == "respuesta"


def test_extract_text_from_content_blocks():
    message = AIMessage(
        content=[
            {"type": "text", "text": "primera"},
            {"type": "text", "text": "segunda"},
        ]
    )

    assert extract_text(message) == "primera\nsegunda"


def test_extract_text_drops_reasoning_left_in_the_answer():
    # qwen3 sin razonamiento en Ollama: razona igual y solo cierra la etiqueta.
    unopened = AIMessage(
        content="Okay, the user asks for 252 units.\n</think>\n\nHay 252 unidades."
    )
    wrapped = AIMessage(content="<think>razonando</think>Respuesta final.")

    assert extract_text(unopened) == "Hay 252 unidades."
    assert extract_text(wrapped) == "Respuesta final."


@override_settings(LLM_PROVIDER="desconocido")
def test_unknown_provider_raises_configuration_error():
    with pytest.raises(ProviderConfigurationError):
        build_provider()


@override_settings(LLM_PROVIDER="gemini", GEMINI_API_KEY="")
def test_gemini_without_key_raises_configuration_error():
    with pytest.raises(ProviderConfigurationError):
        build_provider()


@override_settings(LLM_PROVIDER="openrouter", OPENROUTER_API_KEY="")
def test_openrouter_without_key_raises_configuration_error():
    with pytest.raises(ProviderConfigurationError):
        build_provider()


@override_settings(LLM_PROVIDER="gemini", GEMINI_API_KEY="clave-de-prueba")
def test_gemini_provider_builds_without_network():
    provider = build_provider()

    assert provider.name == "gemini"
    assert provider.model


@override_settings(LLM_PROVIDER="openrouter", OPENROUTER_API_KEY="clave-de-prueba")
def test_openrouter_provider_builds_without_network():
    provider = build_provider()

    assert provider.name == "openrouter"
    assert provider.model


@override_settings(LLM_PROVIDER="ollama")
def test_ollama_provider_builds_without_network():
    provider = build_provider()

    assert provider.name == "ollama"
    assert provider.model


@override_settings(LLM_PROVIDER="ollama", OLLAMA_REASONING=None)
def test_ollama_keeps_the_model_reasoning_by_default():
    assert build_provider().chat_model.reasoning is None


@override_settings(LLM_PROVIDER="ollama", OLLAMA_REASONING=False)
def test_ollama_reasoning_can_be_disabled():
    provider = build_provider()

    assert provider.chat_model.reasoning is False
    assert provider.model.endswith("(sin razonamiento)")


@override_settings(LLM_PROVIDER="fake", FAKE_LLM_TOOLS=False)
def test_fake_never_calls_tools_by_default():
    provider = build_provider()

    reply = provider.chat_model.invoke([HumanMessage(content="Water Bottle")])

    assert reply.tool_calls == []
    assert reply.content == FAKE_ANSWER


@pytest.mark.django_db(databases=["default", "aw"])
@override_settings(LLM_PROVIDER="fake", FAKE_LLM_TOOLS=True)
def test_fake_with_tools_searches_the_catalog_and_reports_the_result():
    from apps.assistant.services import AgentService

    result = AgentService(provider=build_provider()).chat(message="¿Water Bottle?")

    assert result.tools_used == ["buscar_productos"]
    item = result.data["items"][0]
    assert item["filtros"]["texto"] == "Water Bottle"
    assert result.sources == ["AdventureWorks · production.product"]
    # Resume solo lo que devolvió la herramienta.
    total = item["data"]["total"]
    expected = "No encontré productos" if total == 0 else f"Encontré {total} productos"
    assert expected in result.answer
