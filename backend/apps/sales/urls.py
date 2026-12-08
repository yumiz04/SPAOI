from django.urls import path

from apps.sales.views import SalesListView

urlpatterns = [
    path("sales/", SalesListView.as_view(), name="sales-list"),
]
