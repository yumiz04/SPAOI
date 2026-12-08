"""Pruebas de H14: resumen consolidado del dashboard."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from apps.alerts.models import Alerta
from apps.lots.models import Lote
from apps.risk.models import EvaluacionRiesgo

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

URL = "/api/dashboard/summary/"


def kpis(body: dict) -> dict[str, dict]:
    return {kpi["key"]: kpi for kpi in body["kpis"]}


def alert(severidad: str, *, tipo: str = "caducidad", estado: str = "pendiente", product=870):
    return Alerta.objects.create(
        product_id=product,
        location_id=7,
        tipo=tipo,
        severidad=severidad,
        mensaje=f"Alerta {severidad}",
        estado=estado,
    )


def evaluation(product_id: int, location_id: int, nivel: str, score: str, days_ago: int):
    return EvaluacionRiesgo.objects.create(
        product_id=product_id,
        location_id=location_id,
        fecha=timezone.now() - timedelta(days=days_ago),
        score=Decimal(score),
        nivel=nivel,
        explicacion=f"Riesgo {nivel}",
    )


def test_anonymous_cannot_read_the_dashboard(client):
    response = client.get(URL)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_summary_consolidates_kpis_with_their_data_kind(auth_client):
    response = auth_client.get(URL)

    assert response.status_code == 200
    body = response.json()
    assert list(body) == [
        "generated_at",
        "reference_date",
        "kpis",
        "expiry_alerts",
        "high_risk",
        "pending_purchase_orders",
    ]
    values = {key: kpi["value"] for key, kpi in kpis(body).items()}
    # Extracto de AdventureWorks de apps/core/tests/aw_fixtures.py.
    assert values == {
        "units_in_stock": 1531,
        "products_in_stock": 3,
        "products_below_minimum": 1,
        "high_risk_products": None,
        "expired_lots": 0,
        "pending_alerts": 0,
        "pending_purchase_orders": 4,
    }
    for kpi in body["kpis"]:
        assert kpi["kind"] in {"historico", "calculo", "pronostico"}
        assert kpi["label"] and kpi["description"] and kpi["source"]


def test_pending_purchase_orders_panel_is_historical_and_limited(auth_client):
    body = auth_client.get(URL).json()

    panel = body["pending_purchase_orders"]
    assert panel["kind"] == "historico"
    assert panel["total"] == 4
    assert [row["id"] for row in panel["results"]] == [3931, 3852, 4007, 4009]
    assert {row["status"] for row in panel["results"]} == {1, 2}
    assert set(panel["results"][0]) >= {"vendor", "status_label", "total", "units_ordered"}


def test_expiry_alerts_panel_lists_pending_by_severity(auth_client):
    media = alert("media")
    critica = alert("critica")
    alert("alta", estado="resuelta")
    alert("alta", tipo="stock_bajo")

    body = auth_client.get(URL).json()

    panel = body["expiry_alerts"]
    assert panel["kind"] == "calculo"
    assert panel["total"] == 2
    assert panel["by_severity"] == {"baja": 0, "media": 1, "alta": 0, "critica": 1}
    assert [row["id"] for row in panel["results"]] == [critica.id, media.id]
    assert panel["results"][0]["product"] == {
        "id": 870,
        "product_number": "WB-H098",
        "name": "Water Bottle - 30 oz.",
    }
    assert panel["results"][0]["location"]["id"] == 7
    assert panel["results"][0]["severity"] == "critica"
    # El KPI cuenta todas las alertas pendientes, no solo las de caducidad.
    assert kpis(body)["pending_alerts"]["value"] == 3


def test_panels_show_at_most_five_rows_but_report_the_full_total(auth_client):
    for _ in range(7):
        alert("media")

    panel = auth_client.get(URL).json()["expiry_alerts"]

    assert panel["total"] == 7
    assert len(panel["results"]) == 5


def test_high_risk_is_unavailable_without_evaluations(auth_client):
    panel = auth_client.get(URL).json()["high_risk"]

    assert panel == {"kind": "calculo", "available": False, "total": None, "results": []}


def test_high_risk_uses_the_latest_evaluation_of_each_product_and_location(auth_client):
    evaluation(870, 7, "alto", "80.00", days_ago=5)
    evaluation(870, 7, "medio", "50.00", days_ago=1)  # la más reciente ya no es alta
    high = evaluation(776, 60, "alto", "91.50", days_ago=2)
    evaluation(1, 1, "bajo", "10.00", days_ago=1)

    body = auth_client.get(URL).json()

    panel = body["high_risk"]
    assert panel["available"] is True
    assert panel["total"] == 1
    assert [row["id"] for row in panel["results"]] == [high.id]
    row = panel["results"][0]
    assert row["score"] == "91.50"
    assert row["level"] == "alto"
    assert row["product"]["name"] == "Mountain-100 Black, 42"
    assert row["explanation"] == "Riesgo alto"
    assert kpis(body)["high_risk_products"]["value"] == 1


def test_expired_lots_kpi_counts_lots_with_units(auth_client):
    yesterday = timezone.localdate() - timedelta(days=1)
    Lote.objects.create(
        product_id=870,
        location_id=7,
        codigo_lote="VENC",
        fecha_ingreso=datetime(2014, 1, 1, tzinfo=UTC),
        fecha_caducidad=datetime.combine(yesterday, datetime.min.time(), tzinfo=UTC),
        cantidad=4,
    )

    body = auth_client.get(URL).json()

    assert kpis(body)["expired_lots"]["value"] == 1
