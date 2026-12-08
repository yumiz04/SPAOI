from rest_framework import serializers

from apps.assistant.models import Mensaje
from apps.assistant.selectors import message_tools_and_sources


class ChatRequestSerializer(serializers.Serializer):
    """Mensaje del usuario y conversación opcional (§12.1)."""

    conversation_id = serializers.UUIDField(required=False, allow_null=True)
    message = serializers.CharField(max_length=4000, trim_whitespace=True)


class ChatResponseSerializer(serializers.Serializer):
    """Contrato de respuesta del chat (§12.1)."""

    conversation_id = serializers.UUIDField()
    answer = serializers.CharField()
    data = serializers.JSONField()
    tools_used = serializers.ListField(child=serializers.CharField())
    sources = serializers.ListField(child=serializers.CharField())
    created_at = serializers.DateTimeField()


class ConversationSummarySerializer(serializers.Serializer):
    """Elemento del historial de conversaciones (H18)."""

    id = serializers.UUIDField()
    title = serializers.CharField(source="titulo")
    created_at = serializers.DateTimeField()


class ConversationMessageSerializer(serializers.Serializer):
    """Mensaje de una conversación; ``tools_used`` y ``sources`` sólo en el asistente."""

    id = serializers.IntegerField()
    role = serializers.ChoiceField(source="rol", choices=["user", "assistant"])
    content = serializers.CharField(source="contenido")
    created_at = serializers.DateTimeField()
    tools_used = serializers.ListField(child=serializers.CharField(), required=False)
    sources = serializers.ListField(child=serializers.CharField(), required=False)

    def to_representation(self, instance):
        data = {
            "id": instance.id,
            "role": instance.rol,
            "content": instance.contenido,
            "created_at": serializers.DateTimeField().to_representation(instance.created_at),
        }
        if instance.rol == Mensaje.Rol.ASISTENTE:
            data["tools_used"], data["sources"] = message_tools_and_sources(instance)
        return data


class ConversationDetailSerializer(ConversationSummarySerializer):
    """Conversación con sus mensajes en orden cronológico."""

    messages = ConversationMessageSerializer(source="mensajes", many=True)
