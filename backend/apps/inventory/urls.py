from django.urls import path

from apps.inventory.views import InventoryListView, MovementListView

urlpatterns = [
    path("inventory/", InventoryListView.as_view(), name="inventory-list"),
    path("movements/", MovementListView.as_view(), name="movement-list"),
]
