"""Construcción del proveedor LLM a partir de `LLM_PROVIDER`."""

from __future__ import annotations

from django.conf import settings

from apps.assistant.exceptions import ProviderConfigurationError
from apps.assistant.providers.base import LangChainProvider, LLMProvider
from apps.assistant.providers.fake import FakeChatModel

SUPPORTED_PROVIDERS = ("gemini", "ollama", "openrouter", "fake")


def build_provider(name: str | None = None) -> LLMProvider:
    """Devuelve el proveedor ``name`` o, sin él, el de `settings.LLM_PROVIDER`.

    ``name`` permite a la evaluación del agente (H28) comparar proveedores sin
    cambiar la configuración. Las importaciones de cada integración son
    perezosas: un proveedor mal configurado no debe impedir que el resto de la
    aplicación arranque.
    """
    name = (name or settings.LLM_PROVIDER).strip().lower()

    if name == "fake":
        return LangChainProvider(
            name="fake",
            model="fake",
            chat_model=FakeChatModel(use_tools=settings.FAKE_LLM_TOOLS),
        )

    if name == "gemini":
        if not settings.GEMINI_API_KEY:
            raise ProviderConfigurationError("Falta GEMINI_API_KEY para el proveedor gemini.")
        from langchain_google_genai import ChatGoogleGenerativeAI

        return LangChainProvider(
            name="gemini",
            model=settings.GEMINI_MODEL,
            chat_model=ChatGoogleGenerativeAI(
                model=settings.GEMINI_MODEL,
                google_api_key=settings.GEMINI_API_KEY,
                temperature=settings.LLM_TEMPERATURE,
                max_output_tokens=settings.LLM_MAX_TOKENS,
            ),
        )

    if name == "openrouter":
        if not settings.OPENROUTER_API_KEY:
            raise ProviderConfigurationError(
                "Falta OPENROUTER_API_KEY para el proveedor openrouter."
            )
        from langchain_openai import ChatOpenAI

        return LangChainProvider(
            name="openrouter",
            model=settings.OPENROUTER_MODEL,
            chat_model=ChatOpenAI(
                model=settings.OPENROUTER_MODEL,
                api_key=settings.OPENROUTER_API_KEY,
                base_url=settings.OPENROUTER_BASE_URL,
                temperature=settings.LLM_TEMPERATURE,
                max_tokens=settings.LLM_MAX_TOKENS,
                timeout=60,
            ),
        )

    if name == "ollama":
        from langchain_ollama import ChatOllama

        label = settings.OLLAMA_MODEL
        if settings.OLLAMA_REASONING is False:
            # La configuración cambia el comportamiento: los reportes deben distinguirla.
            label = f"{label} (sin razonamiento)"
        return LangChainProvider(
            name="ollama",
            model=label,
            chat_model=ChatOllama(
                model=settings.OLLAMA_MODEL,
                base_url=settings.OLLAMA_BASE_URL,
                temperature=settings.LLM_TEMPERATURE,
                num_predict=settings.LLM_MAX_TOKENS,
                reasoning=settings.OLLAMA_REASONING,
            ),
        )

    raise ProviderConfigurationError(
        f"LLM_PROVIDER no soportado: {name}. Valores válidos: {', '.join(SUPPORTED_PROVIDERS)}."
    )
