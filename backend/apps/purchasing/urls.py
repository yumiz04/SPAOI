from django.urls import path

from apps.purchasing.views import PurchaseOrderListView

urlpatterns = [
    path("purchase-orders/", PurchaseOrderListView.as_view(), name="purchase-order-list"),
]
