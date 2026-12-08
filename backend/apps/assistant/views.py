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
            "El agente consulta datos con herramientas de solo lectura; `data.items` trae "
            "el resultado de cada llamada `{herramienta, ok, data, filtros, fuente, error}`, "
            "`tools_used` sus nombres y `sources` las fuentes citables. La conversación aún "
            "no se persiste (H18)."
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
