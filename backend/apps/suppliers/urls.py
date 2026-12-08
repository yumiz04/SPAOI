from django.urls import path

from apps.suppliers.views import SupplierListView

urlpatterns = [
    path("suppliers/", SupplierListView.as_view(), name="supplier-list"),
]
