"""Pruebas de H25: consulta y administración de los umbrales de riesgo."""

from __future__ import annotations

from io import StringIO

import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from rest_framework.test import APIClient

from apps.accounts.roles import ADMINISTRADOR, ANALISTA, ENCARGADO
from apps.accounts.tests.helpers import create_user, csrf_token, login
from apps.risk.models import ConfiguracionRiesgo
from apps.risk.services import active_thresholds, evaluate_risk

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

URL = "/api/risks/config/"
VALID = {"coverage_critical_days": "10", "coverage_low_days": "45", "high_variability": "1.5"}


def client_with_role(role: str) -> APIClient:
    call_command("setup_roles", stdout=StringIO())
    user = create_user(f"usuario_{role}")
    user.groups.add(Group.objects.get(name=role))
    client = APIClient()
    client.force_login(user)
    return client


def test_anonymous_cannot_read_thresholds(client):
    response = client.get(URL)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_any_role_reads_the_defaults_when_nothing_is_configured(auth_client):
    response = auth_client.get(URL)

    assert response.status_code == 200
    assert response.json() == {
        "source": "predeterminado",
        "thresholds": {
            "coverage_critical_days": 7.0,
            "coverage_low_days": 30.0,
            "high_variability": 1.0,
        },
        "active": None,
        "defaults": {
            "coverage_critical_days": 7.0,
            "coverage_low_days": 30.0,
            "high_variability": 1.0,
        },
        "limits": {"coverage_max_days": 180.0, "variability_max": 3.0},
        "history": [],
    }


@pytest.mark.parametrize("role", [ENCARGADO, ANALISTA])
def test_only_administrador_changes_thresholds(role):
    response = client_with_role(role).put(URL, VALID, format="json")

    assert response.status_code == 403
    assert not ConfiguracionRiesgo.objects.exists()


def test_administrador_activates_a_new_version_and_keeps_history():
    client = client_with_role(ADMINISTRADOR)

    first = client.put(URL, VALID, format="json")
    second = client.put(
        URL,
        {"coverage_critical_days": "5", "coverage_low_days": "20", "high_variability": "2"},
        format="json",
    )

    assert first.status_code == second.status_code == 200
    body = second.json()
    assert body["source"] == "configuracion"
    assert body["thresholds"] == {
        "coverage_critical_days": 5.0,
        "coverage_low_days": 20.0,
        "high_variability": 2.0,
    }
    assert body["active"]["coverage_low_days"] == "20.00"
    assert [row["active"] for row in body["history"]] == [True, False]
    assert body["history"][1]["coverage_low_days"] == "45.00"
    assert ConfiguracionRiesgo.objects.filter(activo=True).count() == 1
    assert active_thresholds().cobertura_baja == 20


def test_new_thresholds_apply_to_the_next_evaluation():
    client_with_role(ADMINISTRADOR).put(URL, VALID, format="json")

    report = evaluate_risk()

    assert report.umbrales.cobertura_critica == 10
    assert report.umbrales.variabilidad_alta == 1.5


@pytest.mark.parametrize(
    ("payload", "fields"),
    [
        ({"coverage_critical_days": "30", "coverage_low_days": "30"}, {"coverage_low_days"}),
        ({"coverage_critical_days": "0"}, {"coverage_critical_days"}),
        ({"coverage_low_days": "180"}, {"coverage_low_days"}),
        ({"high_variability": "3.5"}, {"high_variability"}),
        ({"high_variability": "0"}, {"high_variability"}),
        ({"coverage_low_days": "abc"}, {"coverage_low_days"}),
    ],
)
def test_invalid_thresholds_are_rejected(payload, fields):
    client = client_with_role(ADMINISTRADOR)

    response = client.put(URL, {**VALID, **payload}, format="json")

    assert response.status_code == 400
    assert set(response.json()["error"]["details"]) == fields
    assert not ConfiguracionRiesgo.objects.exists()


def test_update_requires_csrf_token():
    call_command("setup_roles", stdout=StringIO())
    user = create_user("admin_csrf")
    user.groups.add(Group.objects.get(name=ADMINISTRADOR))
    client = APIClient(enforce_csrf_checks=True)
    token = csrf_token(client)
    assert login(client, user, token).status_code == 200

    missing = client.put(URL, VALID, format="json")
    with_token = client.put(
        URL, VALID, format="json", HTTP_X_CSRFTOKEN=client.cookies["csrftoken"].value
    )

    assert missing.status_code == 403
    assert with_token.status_code == 200
