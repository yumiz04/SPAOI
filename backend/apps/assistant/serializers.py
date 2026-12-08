from rest_framework import serializers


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
