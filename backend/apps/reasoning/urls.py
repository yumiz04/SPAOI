from django.urls import path

from apps.reasoning.views import FindingListView, RuleListView

urlpatterns = [
    path("", RuleListView.as_view(), name="rule-list"),
    path("findings/", FindingListView.as_view(), name="rule-finding-list"),
]
