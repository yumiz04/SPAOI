from django.urls import path

from apps.assistant.views import AgentChatView, ConversationDetailView, ConversationListView

urlpatterns = [
    path("chat/", AgentChatView.as_view(), name="agent-chat"),
    path("conversations/", ConversationListView.as_view(), name="agent-conversations"),
    path(
        "conversations/<uuid:conversation_id>/",
        ConversationDetailView.as_view(),
        name="agent-conversation-detail",
    ),
]
