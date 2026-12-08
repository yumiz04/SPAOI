from django.urls import path

from apps.lots.views import LoteDetailView, LoteListView

urlpatterns = [
    path("lots/", LoteListView.as_view(), name="lot-list"),
    path("lots/<int:pk>/", LoteDetailView.as_view(), name="lot-detail"),
]
