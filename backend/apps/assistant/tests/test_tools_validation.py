"""Pruebas de H17: validación de argumentos, aclaraciones y fallos de herramientas."""

from __future__ import annotations

import pytest

from apps.assistant.tools import TOOLS_BY_NAME, run_tool
from apps.assistant.tools.registry import FAILURE_MESSAGE, MISSING_DATA_HINT

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


@pytest.mark.parametrize(
    "name,arguments,field",
    [
        ("consultar_movimientos", {"producto_id": 870}, "fecha_desde"),
        (
            "consultar_movimientos",
            {"fecha_desde": "2014-06-01", "fecha_hasta": "2014-06-30"},
            "producto_id",
        ),
        ("consultar_ventas", {"fecha_desde": "2014-06-01"}, "fecha_hasta"),
        ("consultar_existencias", {}, "Indica producto_id o ubicacion_id"),
        ("buscar_productos", {}, "Indica texto, producto_id o categoria_id"),
        ("consultar_lotes", {"estado_caducidad": "pronto"}, "estado_caducidad"),
        ("consultar_ordenes_compra", {"estado": 7}, "estado"),
    ],
)
def test_missing_or_invalid_data_asks_for_clarification(name, arguments, field):
    result = run_tool(name, arguments)

    assert result.ok is False
    assert result.data is None
    assert result.error.startswith(MISSING_DATA_HINT)
    assert field in result.error


@pytest.mark.parametrize(
    "arguments,message",
    [
        ({"fecha_desde": "2014-06-30", "fecha_hasta": "2014-06-01"}, "no puede ser anterior"),
        ({"fecha_desde": "2013-01-01", "fecha_hasta": "2014-06-30"}, "periodo máximo es de 366"),
    ],
)
def test_period_rules_match_the_api(arguments, message):
    result = run_tool("consultar_ventas", arguments)

    assert result.ok is False
    assert message in result.error


def test_purchase_period_dates_go_together():
    result = run_tool("consultar_ordenes_compra", {"fecha_desde": "2014-01-01"})

    assert result.ok is False
    assert "se indican juntas" in result.error


def test_unknown_arguments_are_rejected():
    result = run_tool("consultar_proveedores", {"texto": "green", "sql": "select 1"})

    assert result.ok is False
    assert "sql" in result.error


@pytest.mark.parametrize("limite", [0, 51])
def test_row_limit_is_bounded(limite):
    result = run_tool("consultar_proveedores", {"limite": limite})

    assert result.ok is False
    assert "limite" in result.error


def test_unknown_tool_is_reported():
    result = run_tool("borrar_productos", {})

    assert result.ok is False
    assert "no existe" in result.error


def test_handler_failure_is_reported_without_internal_details(monkeypatch):
    spec = TOOLS_BY_NAME["consultar_proveedores"]

    def explode(args):
        raise RuntimeError("password=secreto en la traza")

    monkeypatch.setitem(
        TOOLS_BY_NAME,
        "consultar_proveedores",
        type(spec)(spec.name, spec.description, spec.schema, explode, spec.fuente),
    )

    result = run_tool("consultar_proveedores", {"texto": "green"})

    assert result.ok is False
    assert result.error == FAILURE_MESSAGE
    assert result.filtros == {"texto": "green", "limite": 20}
    assert "secreto" not in result.to_json()
