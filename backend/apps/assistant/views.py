from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.assistant.serializers import ChatRequestSerializer, ChatResponseSerializer
from apps.assistant.services import AgentService


class AgentChatView(APIView):
    """Envía un mensaje al agente y devuelve su respuesta."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        request=ChatRequestSerializer,
        responses={200: ChatResponseSerializer},
        description=(
            "Envía un mensaje al agente conversacional. Requiere sesión y token CSRF. "
            "En H15 no se persiste la conversación ni se ejecutan herramientas."
        ),
    )
    def post(self, request):
        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = AgentService().chat(
            message=serializer.validated_data["message"],
            conversation_id=serializer.validated_data.get("conversation_id"),
        )
        return Response(ChatResponseSerializer(result).data)
