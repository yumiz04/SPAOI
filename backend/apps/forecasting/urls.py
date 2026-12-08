from django.urls import path

from apps.forecasting.views import ForecastListView

urlpatterns = [
    path("", ForecastListView.as_view(), name="forecast-list"),
]
