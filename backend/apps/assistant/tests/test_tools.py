"""Pruebas de H17: herramientas de consulta operativa contra datos de AdventureWorks."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.utils import timezone

from apps.assistant.tools import TOOLS, run_tool
from apps.lots.models import Lote

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

REQUIRED_TOOLS = {
    "buscar_productos",
    "consultar_existencias",
    "consultar_movimientos",
    "consultar_ventas",
    "consultar_ordenes_compra",
    "consultar_proveedores",
    "consultar_lotes",
    "buscar_politicas_inventario",
    "evaluar_reglas_negocio",
    "evaluar_riesgo_desabasto",
    "consultar_pronostico",
}


def test_registry_exposes_the_read_only_tools():
    assert {spec.name for spec in TOOLS} == REQUIRED_TOOLS


@pytest.mark.parametrize("spec", TOOLS, ids=lambda spec: spec.name)
def test_every_result_has_the_structured_envelope(spec):
    result = run_tool(spec.name, {}).model_dump()

    assert set(result) == {"ok", "data", "filtros", "fuente", "error"}
    assert result["fuente"]


def test_buscar_productos_by_text_lists_matches_and_suggests_clarification():
    result = run_tool("buscar_productos", {"texto": "Mountain-100", "limite": 5})

    assert result.ok is True
    assert result.fuente == "AdventureWorks · production.product"
    assert result.filtros == {"texto": "Mountain-100", "limite": 5}
    assert result.data["total"] >= 1
    assert all("Mountain-100" in row["name"] for row in result.data["resultados"])
    if result.data["total"] > 1:
        assert any("pídele que elija" in nota for nota in result.data["notas"])


def test_buscar_productos_by_id():
    result = run_tool("buscar_productos", {"producto_id": 776})

    assert result.ok is True
    assert result.data["total"] == 1
    assert result.data["resultados"][0]["product_number"] == "BK-M82B-42"


def test_consultar_existencias_returns_rows_and_labelled_total():
    result = run_tool("consultar_existencias", {"producto_id": 776})

    assert result.ok is True
    assert result.data["total"] == 2
    assert [row["quantity"] for row in result.data["resultados"]] == [78, 116]
    assert result.data["total_unidades"] == 194
    assert any("total_unidades es un cálculo" in nota for nota in result.data["notas"])


def test_consultar_existencias_without_rows_reports_no_results():
    result = run_tool("consultar_existencias", {"producto_id": 999})

    assert result.ok is True
    assert result.data["total"] == 0
    assert result.data["resultados"] == []
    assert any("no devolvió resultados" in nota for nota in result.data["notas"])


def test_consultar_movimientos_limits_rows_and_marks_truncation():
    result = run_tool(
        "consultar_movimientos",
        {"producto_id": 870, "fecha_desde": "2014-06-01", "fecha_hasta": "2014-06-30", "limite": 5},
    )

    assert result.ok is True
    assert result.data["total"] == 13
    assert result.data["mostrados"] == 5
    assert result.data["truncado"] is True
    assert result.filtros["fecha_desde"] == "2014-06-01"
    assert any("no registra ubicación ni saldo" in nota for nota in result.data["notas"])


def test_consultar_ventas_by_product_and_by_month():
    period = {"fecha_desde": "2014-04-01", "fecha_hasta": "2014-06-30"}

    by_product = run_tool("consultar_ventas", period)
    by_month = run_tool("consultar_ventas", {**period, "agrupar_por": "mes"})

    assert by_product.ok and by_month.ok
    assert [row["units_sold"] for row in by_product.data["resultados"]] == [9, 5, 3]
    assert sum(row["units_sold"] for row in by_month.data["resultados"]) == 17
    assert all(set(row) == {"month", "units_sold", "orders"} for row in by_month.data["resultados"])


def test_consultar_ordenes_compra_pending_filter():
    result = run_tool("consultar_ordenes_compra", {"pendientes": True})

    assert result.ok is True
    assert result.data["total"] == 4
    assert {row["status"] for row in result.data["resultados"]} <= {1, 2}


def test_consultar_proveedores_search():
    result = run_tool("consultar_proveedores", {"texto": "Green Lake"})

    assert result.ok is True
    assert [row["name"] for row in result.data["resultados"]] == ["Green Lake Bike Company"]
    assert any("lead time declarado" in nota for nota in result.data["notas"])


def test_consultar_lotes_filters_by_expiry_and_never_infers_dates():
    today = timezone.now()
    Lote.objects.create(
        product_id=776,
        location_id=7,
        codigo_lote="T-PROXIMO",
        cantidad=5,
        fecha_ingreso=today - timedelta(days=10),
        fecha_caducidad=today + timedelta(days=3),
    )
    Lote.objects.create(product_id=853, location_id=7, codigo_lote="T-SIN", cantidad=2)

    soon = run_tool("consultar_lotes", {"estado_caducidad": "proximo"})
    without = run_tool("consultar_lotes", {"estado_caducidad": "sin_caducidad"})

    assert [row["lot_code"] for row in soon.data["resultados"]] == ["T-PROXIMO"]
    assert soon.data["resultados"][0]["product"]["name"] == "Mountain-100 Black, 42"
    assert soon.data["resultados"][0]["location"]["name"] == "Finished Goods Storage"
    assert without.data["resultados"][0]["expires_at"] is None
    assert without.data["resultados"][0]["days_to_expiry"] is None
