from django.urls import path

from apps.documents.views import DocumentDetailView, DocumentListCreateView, DocumentReindexView

urlpatterns = [
    path("", DocumentListCreateView.as_view(), name="document-list"),
    path("<int:document_id>/", DocumentDetailView.as_view(), name="document-detail"),
    path("<int:document_id>/reindex/", DocumentReindexView.as_view(), name="document-reindex"),
]
