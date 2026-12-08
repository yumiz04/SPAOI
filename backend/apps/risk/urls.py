from django.urls import path

from apps.risk.views import RiskEvaluateView, RiskListView

urlpatterns = [
    path("", RiskListView.as_view(), name="risk-list"),
    path("evaluate/", RiskEvaluateView.as_view(), name="risk-evaluate"),
]
