"""Pruebas de H23: endpoints /api/risks/ y herramienta evaluar_riesgo_desabasto."""

from __future__ import annotations

from io import StringIO

import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.roles import ADMINISTRADOR, ANALISTA, ENCARGADO
from apps.accounts.tests.helpers import create_user, csrf_token, login
from apps.assistant.tools import run_tool
from apps.risk.models import EvaluacionRiesgo

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

LIST_URL = "/api/risks/"
EVALUATE_URL = "/api/risks/evaluate/"


def client_with_role(role: str) -> APIClient:
    call_command("setup_roles", stdout=StringIO())
    user = create_user(f"usuario_{role}")
    user.groups.add(Group.objects.get(name=role))
    client = APIClient()
    client.force_login(user)
    return client


def test_anonymous_cannot_use_the_risk_api(client):
    for response in (client.get(LIST_URL), client.post(EVALUATE_URL, {}, format="json")):
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "not_authenticated"


def test_list_is_empty_before_any_evaluation(auth_client):
    response = auth_client.get(LIST_URL)

    assert response.status_code == 200
    assert response.json() == {"count": 0, "next": None, "previous": None, "results": []}


def test_analista_cannot_evaluate():
    response = client_with_role(ANALISTA).post(EVALUATE_URL, {}, format="json")

    assert response.status_code == 403
    assert not EvaluacionRiesgo.objects.exists()


@pytest.mark.parametrize("role", [ADMINISTRADOR, ENCARGADO])
def test_authorized_roles_evaluate_and_persist(role):
    response = client_with_role(role).post(EVALUATE_URL, {}, format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["reference_date"] == "2014-06-30"
    assert body["persisted"] is True
    assert body["evaluated"] == 1
    assert body["not_evaluated"] == 6
    assert body["by_level"] == {"alto": 0, "medio": 1, "bajo": 0}
    assert body["thresholds"] == {
        "coverage_critical_days": 7.0,
        "coverage_low_days": 30.0,
        "high_variability": 1.0,
    }
    result = body["results"][0]
    assert result["product"]["id"] == 870
    assert result["location"]["id"] == 7
    assert result["level"] == "medio"
    assert result["score"] == 50.0
    assert result["id"] == EvaluacionRiesgo.objects.get().pk
    assert result["variables"]["coverage_days"] == 3528.0
    assert result["activated_rules"][0]["rule"].startswith("Si la cobertura es ")
    assert {row["product"]["id"] for row in body["not_evaluated_results"]} == {1, 776, 853}
    assert all(row["missing_data"] for row in body["not_evaluated_results"])


def test_evaluate_without_persist_returns_200_and_stores_nothing():
    client = client_with_role(ENCARGADO)

    response = client.post(EVALUATE_URL, {"persist": False}, format="json")

    assert response.status_code == 200
    assert response.json()["persisted"] is False
    assert not EvaluacionRiesgo.objects.exists()


def test_evaluate_rejects_invalid_parameters():
    client = client_with_role(ENCARGADO)

    response = client.post(EVALUATE_URL, {"limit": 0, "reference_date": "ayer"}, format="json")

    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == {"limit", "reference_date"}


def test_evaluate_requires_csrf_token_with_session_login():
    call_command("setup_roles", stdout=StringIO())
    user = create_user("encargado_csrf")
    user.groups.add(Group.objects.get(name=ENCARGADO))
    client = APIClient(enforce_csrf_checks=True)
    token = csrf_token(client)
    assert login(client, user, token).status_code == 200

    missing = client.post(EVALUATE_URL, {"persist": False}, format="json")
    with_token = client.post(
        EVALUATE_URL,
        {"persist": False},
        format="json",
        HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value,
    )

    assert missing.status_code == 403
    assert with_token.status_code == 200


def test_list_shows_stored_evaluation_with_its_explanation(auth_client):
    client_with_role(ADMINISTRADOR).post(EVALUATE_URL, {}, format="json")

    response = auth_client.get(LIST_URL)

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    row = body["results"][0]
    assert row["product"]["id"] == 870
    assert row["location"]["id"] == 7
    assert row["level"] == "medio"
    assert row["score"] == "50.00"
    assert row["reference_date"] == "2014-06-30"
    assert row["explanation"].startswith("Riesgo medio")
    assert row["variables"]["lead_time_days"] == 45.0
    assert set(row["memberships"]) == {"cobertura", "tiempo_entrega", "variabilidad"}
    assert row["activated_rules"]
    assert row["missing_data"] == []
    assert row["notes"]


def test_list_filters_by_level_and_validates_parameters(auth_client):
    client_with_role(ADMINISTRADOR).post(EVALUATE_URL, {}, format="json")

    assert auth_client.get(LIST_URL, {"level": "medio"}).json()["count"] == 1
    assert auth_client.get(LIST_URL, {"level": "alto"}).json()["count"] == 0
    assert auth_client.get(LIST_URL, {"product_id": 1}).json()["count"] == 0
    invalid = auth_client.get(LIST_URL, {"level": "extremo", "product_id": "x"})
    assert invalid.status_code == 400


def test_agent_tool_evaluates_without_persisting():
    result = run_tool("evaluar_riesgo_desabasto", {}).model_dump()

    assert result["ok"] is True
    assert "Motor difuso" in result["fuente"]
    assert result["data"]["total"] == 1
    rows = result["data"]["resultados"]
    assert [row["product"]["id"] for row in rows] == [870]
    assert rows[0]["level"] == "medio"
    assert "memberships" not in rows[0]
    assert not EvaluacionRiesgo.objects.exists()


def test_agent_tool_filters_by_level_and_validates_arguments():
    assert (
        run_tool("evaluar_riesgo_desabasto", {"nivel": "alto"}).model_dump()["data"]["total"] == 0
    )
    invalid = run_tool("evaluar_riesgo_desabasto", {"nivel": "extremo"}).model_dump()
    assert invalid["ok"] is False
