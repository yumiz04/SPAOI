from django.urls import path

from apps.sales.views import SalesListView, SalesTrendView

urlpatterns = [
    path("sales/", SalesListView.as_view(), name="sales-list"),
    path("sales/trend/", SalesTrendView.as_view(), name="sales-trend"),
]
