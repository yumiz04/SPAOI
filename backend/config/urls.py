"""Rutas raíz del proyecto."""

from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("apps.accounts.urls")),
    path("api/agent/", include("apps.assistant.urls")),
    path("api/documents/", include("apps.documents.urls")),
    path("api/rules/", include("apps.reasoning.urls")),
    path("api/dashboard/", include("apps.dashboard.urls")),
    path("api/risks/", include("apps.risk.urls")),
    path("api/forecasts/", include("apps.forecasting.urls")),
    path("api/", include("apps.catalog.urls")),
    path("api/", include("apps.inventory.urls")),
    path("api/", include("apps.sales.urls")),
    path("api/", include("apps.purchasing.urls")),
    path("api/", include("apps.suppliers.urls")),
    path("api/", include("apps.lots.urls")),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
]
