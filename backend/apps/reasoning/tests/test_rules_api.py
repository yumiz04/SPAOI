"""Pruebas de H21: API del motor de reglas y herramienta del agente."""

from __future__ import annotations

import pytest

from apps.assistant.tools import run_tool

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def test_anonymous_cannot_use_the_rules_api(client):
    for url in ("/api/rules/", "/api/rules/findings/"):
        response = client.get(url)
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "not_authenticated"


def test_rule_catalog_lists_documented_rules(auth_client):
    response = auth_client.get("/api/rules/")

    assert response.status_code == 200
    body = response.json()
    assert [rule["codigo"] for rule in body] == [
        "lote_vencido",
        "existencia_bajo_minimo",
        "orden_compra_atrasada",
    ]
    assert set(body[0]) == {
        "codigo",
        "nombre",
        "descripcion",
        "criterio_severidad",
        "entidad",
        "filtra_ubicacion",
    }


def test_findings_return_paginated_envelope_with_evaluation_context(auth_client):
    response = auth_client.get("/api/rules/findings/", {"fecha_referencia": "2014-08-20"})

    assert response.status_code == 200
    body = response.json()
    assert list(body) == [
        "count",
        "next",
        "previous",
        "fecha_referencia",
        "resumen",
        "notas",
        "results",
    ]
    assert body["count"] == 1
    assert body["fecha_referencia"] == "2014-08-20"
    assert [row["hallazgos"] for row in body["resumen"]] == [0, 1, 0]
    assert body["results"][0] == {
        "regla": "existencia_bajo_minimo",
        "severidad": "critica",
        "entidad": "producto",
        "entidad_id": "853",
        "product_id": 853,
        "location_id": None,
        "mensaje": (
            "Women's Tights, M tiene 0 unidades en total, por debajo de su nivel de seguridad de 4."
        ),
        "datos": {
            "producto": "Women's Tights, M",
            "existencia_total": 0,
            "nivel_seguridad": 4,
            "faltante": 4,
            "punto_reorden": 3,
        },
    }


def test_findings_filter_by_rule(auth_client):
    response = auth_client.get(
        "/api/rules/findings/", {"regla": "lote_vencido", "fecha_referencia": "2014-08-20"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 0
    assert [row["regla"] for row in body["resumen"]] == ["lote_vencido"]


@pytest.mark.parametrize(
    "params",
    [
        {"regla": "inventada"},
        {"severidad": "urgente"},
        {"fecha_referencia": "20-08-2014"},
        {"product_id": "0"},
    ],
)
def test_invalid_parameters_return_400(auth_client, params):
    response = auth_client.get("/api/rules/findings/", params)

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "validation_error"


def test_agent_tool_reuses_the_engine():
    result = run_tool("evaluar_reglas_negocio", {"fecha_referencia": "2014-08-20"}).model_dump(
        mode="json"
    )

    assert result["ok"] is True
    data = result["data"]
    assert data["total"] == 1
    assert data["fecha_referencia"] == "2014-08-20"
    assert data["resultados"][0]["regla"] == "existencia_bajo_minimo"
    assert any("cálculo" in nota for nota in data["notas"])
    assert result["fuente"].startswith("Motor de reglas SPAOI")


def test_agent_tool_rejects_unknown_rules():
    result = run_tool("evaluar_reglas_negocio", {"regla": "borrar_todo"})

    assert result.ok is False
    assert result.data is None
