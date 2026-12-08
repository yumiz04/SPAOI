"""Lecturas del historial de conversaciones (H18), siempre acotadas al usuario."""

from __future__ import annotations

from uuid import UUID

from django.db.models import Prefetch, QuerySet
from django.http import Http404

from apps.assistant.models import Conversacion, EventoAgente, Mensaje


def list_conversations(user) -> QuerySet[Conversacion]:
    """Conversaciones del usuario, de la más reciente a la más antigua."""
    return Conversacion.objects.filter(usuario=user).order_by("-created_at", "-id")


def get_conversation(user, conversation_id: UUID) -> Conversacion:
    """Conversación del usuario; ``Http404`` si no existe o es de otra persona."""
    conversation = Conversacion.objects.filter(usuario=user, id=conversation_id).first()
    if conversation is None:
        raise Http404
    return conversation


def get_conversation_detail(user, conversation_id: UUID) -> Conversacion:
    """Conversación con sus mensajes y los eventos de cada mensaje precargados."""
    conversation = get_conversation(user, conversation_id)
    messages = Mensaje.objects.order_by("created_at", "id").prefetch_related(
        Prefetch("eventos", queryset=EventoAgente.objects.order_by("orden"))
    )
    return (
        Conversacion.objects.filter(pk=conversation.pk)
        .prefetch_related(Prefetch("mensajes", queryset=messages))
        .get()
    )


def message_tools_and_sources(message: Mensaje) -> tuple[list[str], list[str]]:
    """Herramientas usadas y fuentes citables de un mensaje del asistente."""
    tools: list[str] = []
    sources: list[str] = []
    for event in message.eventos.all():
        if event.herramienta not in tools:
            tools.append(event.herramienta)
        if event.ok and event.fuente and event.fuente not in sources:
            sources.append(event.fuente)
    return tools, sources
