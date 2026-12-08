"""Pruebas de H24: GET /api/forecasts/, comandos y herramienta consultar_pronostico."""

from __future__ import annotations

from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from apps.assistant.tools import run_tool
from apps.forecasting.models import Pronostico
from apps.forecasting.services import generate_forecasts

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

URL = "/api/forecasts/"


def test_anonymous_cannot_read_forecasts(client):
    response = client.get(URL)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_list_is_empty_before_generating(auth_client):
    response = auth_client.get(URL)

    assert response.status_code == 200
    assert response.json() == {"count": 0, "next": None, "previous": None, "results": []}


def test_list_returns_latest_forecast_per_method_and_window(auth_client):
    generate_forecasts(product_id=870, window=2, persist=True)
    generate_forecasts(product_id=870, window=2, horizon_days=60, persist=True)
    generate_forecasts(product_id=870, method="ingenuo", persist=True)

    response = auth_client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 2
    rows = {(row["method"], row["window"]): row for row in body["results"]}
    moving = rows[("promedio_movil", 2)]
    assert moving["horizon_days"] == 60  # el más reciente
    assert moving["estimated_demand"] == "9.00"
    assert moving["kind"] == "pronostico"
    assert moving["product"] == {
        "id": 870,
        "product_number": "WB-H098",
        "name": "Water Bottle - 30 oz.",
    }
    assert moving["location_id"] is None
    assert moving["cutoff_date"] == "2014-06-30"
    assert moving["period"] == "mes"
    assert moving["daily_demand"] == 0.15
    assert moving["months_used"] == [
        {"month": "2014-04", "units": 3, "days": 30},
        {"month": "2014-06", "units": 6, "days": 30},
    ]
    assert moving["history"][-1] == {"month": "2014-06", "units": 6}
    assert moving["evaluation"] is None
    assert moving["notes"]
    assert rows[("ingenuo", None)]["estimated_demand"] == "6.00"


def test_list_filters_and_validates(auth_client):
    generate_forecasts(product_id=870, window=2, persist=True)
    generate_forecasts(product_id=870, method="ingenuo", persist=True)

    assert auth_client.get(URL, {"method": "ingenuo"}).json()["count"] == 1
    assert auth_client.get(URL, {"product_id": 870}).json()["count"] == 2
    assert auth_client.get(URL, {"product_id": 1}).json()["count"] == 0
    invalid = auth_client.get(URL, {"method": "arima", "product_id": 0})
    assert invalid.status_code == 400
    assert set(invalid.json()["error"]["details"]) == {"method", "product_id"}


def test_list_exposes_the_holdout_evaluation(auth_client):
    generate_forecasts(window=1, holdout=1, persist=True)

    evaluation = auth_client.get(URL).json()["results"][0]["evaluation"]

    assert evaluation["holdout_months"] == 1
    assert evaluation["method"]["mae"] == 3.0
    assert evaluation["naive"]["wape"] == 0.5
    assert evaluation["beats_naive"] is True


def test_generate_command_persists_unless_dry_run():
    out = StringIO()
    call_command("generate_forecasts", "--window", "2", "--dry-run", stdout=out)
    assert "1 pronósticos" in out.getvalue()
    assert not Pronostico.objects.exists()

    call_command("generate_forecasts", "--window", "2", stdout=StringIO())
    assert Pronostico.objects.count() == 1

    with pytest.raises(CommandError):
        call_command("generate_forecasts", "--horizon", "0", stdout=StringIO())


def test_evaluate_command_prints_the_comparison():
    out = StringIO()

    call_command("evaluate_forecasts", "--holdout", "1", "--windows", "1", stdout=out)

    assert "MAE" in out.getvalue()
    assert "promedio_movil" in out.getvalue()


def test_agent_tool_forecasts_without_persisting():
    result = run_tool("consultar_pronostico", {"producto_id": 870, "ventana_meses": 2}).model_dump()

    assert result["ok"] is True
    assert "Pronóstico SPAOI" in result["fuente"]
    rows = result["data"]["resultados"]
    assert rows[0]["product"]["id"] == 870
    assert rows[0]["estimated_demand"] == 4.5
    assert rows[0]["reason_not_generated"] is None
    assert not Pronostico.objects.exists()


def test_agent_tool_explains_when_no_forecast_is_possible():
    result = run_tool("consultar_pronostico", {"producto_id": 870}).model_dump()

    assert result["ok"] is True
    assert result["data"]["total"] == 0
    row = result["data"]["resultados"][0]
    assert row["estimated_demand"] is None
    assert row["reason_not_generated"].startswith("Historial de 2 meses")


def test_agent_tool_validates_arguments():
    invalid = run_tool("consultar_pronostico", {"horizonte_dias": 365}).model_dump()

    assert invalid["ok"] is False
