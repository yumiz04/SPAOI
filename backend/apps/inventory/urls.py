from django.urls import path

from apps.inventory.views import InventoryListView, LocationListView, MovementListView

urlpatterns = [
    path("inventory/", InventoryListView.as_view(), name="inventory-list"),
    path("locations/", LocationListView.as_view(), name="location-list"),
    path("movements/", MovementListView.as_view(), name="movement-list"),
]
