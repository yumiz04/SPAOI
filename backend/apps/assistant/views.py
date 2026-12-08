from drf_spectacular.utils import extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assistant.selectors import get_conversation, get_conversation_detail, list_conversations
from apps.assistant.serializers import (
    ChatRequestSerializer,
    ChatResponseSerializer,
    ConversationDetailSerializer,
    ConversationSummarySerializer,
)
from apps.assistant.services import AgentService


class AgentChatView(APIView):
    """Envía un mensaje al agente y devuelve su respuesta."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=ChatRequestSerializer,
        responses={200: ChatResponseSerializer},
        description=(
            "Envía un mensaje al agente conversacional. Requiere sesión y token CSRF. "
            "El agente consulta datos con herramientas de solo lectura; `data.items` trae "
            "el resultado de cada llamada `{herramienta, ok, data, filtros, fuente, error}`, "
            "`tools_used` sus nombres y `sources` las fuentes citables. Sin `conversation_id` "
            "se crea una conversación nueva; con él, el mensaje se agrega a esa conversación, "
            "que debe pertenecer al usuario (si no, `404 not_found`). Cada respuesta se "
            "registra con la auditoría de sus llamadas a herramientas (H18)."
        ),
    )
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        conversation_id = serializer.validated_data.get("conversation_id")
        conversation = get_conversation(request.user, conversation_id) if conversation_id else None
        result = AgentService().chat(
            message=serializer.validated_data["message"],
            user=request.user,
            conversation=conversation,
        )
        return Response(ChatResponseSerializer(result).data)


class ConversationListView(generics.ListAPIView):
    """Historial de conversaciones del usuario autenticado."""

    serializer_class = ConversationSummarySerializer
    permission_classes = [IsAuthenticated]

    @extend_schema(
        description=(
            "Conversaciones del usuario autenticado, de la más reciente a la más antigua. "
            "Nunca incluye conversaciones de otras personas."
        ),
    )
    def get(self, request, *args, **kwargs):
        return super().get(request, *args, **kwargs)

    def get_queryset(self):
        return list_conversations(self.request.user)


class ConversationDetailView(APIView):
    """Conversación del usuario con sus mensajes."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        responses={200: ConversationDetailSerializer},
        description=(
            "Mensajes de una conversación del usuario en orden cronológico. Los del asistente "
            "incluyen `tools_used` y `sources`. `404 not_found` si no existe o pertenece a "
            "otro usuario."
        ),
    )
    def get(self, request, conversation_id):
        conversation = get_conversation_detail(request.user, conversation_id)
        return Response(ConversationDetailSerializer(conversation).data)
