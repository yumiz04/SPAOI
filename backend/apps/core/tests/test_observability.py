"""Logs estructurados y medición de rendimiento (H29)."""

from __future__ import annotations

import json
import logging
from io import StringIO

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client

from apps.accounts.tests.helpers import create_user
from apps.core.management.commands import measure_performance
from apps.core.observability import (
    REQUEST_ID_HEADER,
    JsonFormatter,
    RequestIdFilter,
    request_id_var,
)

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def _request_logs(caplog) -> list[logging.LogRecord]:
    return [r for r in caplog.records if r.name == "apps.core.requests"]


def test_each_request_is_logged_with_its_route_pattern(caplog):
    client = Client()
    user = create_user("analista")
    client.force_login(user)

    with caplog.at_level(logging.INFO, logger="apps.core.requests"):
        response = client.get("/api/products/870/?search=secreto")

    record = _request_logs(caplog)[-1]
    assert record.metodo == "GET"
    # Patrón de la ruta: ni el identificador concreto ni la query string.
    assert record.ruta == "api/products/<int:product_id>/"
    assert record.estado == response.status_code
    assert record.duracion_ms >= 0
    assert record.usuario_id == user.pk
    assert record.request_id == response[REQUEST_ID_HEADER]
    assert "secreto" not in caplog.text


def test_anonymous_requests_are_logged_without_user(caplog):
    with caplog.at_level(logging.INFO, logger="apps.core.requests"):
        Client().get("/api/products/")

    record = _request_logs(caplog)[-1]
    assert record.estado == 401 or record.estado == 403
    assert record.usuario_id is None


def test_a_safe_incoming_request_id_is_kept_and_a_bad_one_replaced():
    client = Client()

    kept = client.get("/api/auth/csrf/", HTTP_X_REQUEST_ID="demo-1234-abcd")
    replaced = client.get("/api/auth/csrf/", HTTP_X_REQUEST_ID="<script>alert(1)</script>")

    assert kept[REQUEST_ID_HEADER] == "demo-1234-abcd"
    assert replaced[REQUEST_ID_HEADER] != "<script>alert(1)</script>"
    assert len(replaced[REQUEST_ID_HEADER]) == 32


def test_logs_inside_a_request_carry_its_id(caplog):
    with caplog.at_level(logging.INFO):
        response = Client().get("/api/auth/csrf/")

    ids = {getattr(r, "request_id", None) for r in caplog.records}
    assert response[REQUEST_ID_HEADER] in ids


def test_json_formatter_writes_one_line_with_known_fields_only():
    record = logging.LogRecord("apps.x", logging.INFO, __file__, 1, "Hola %s", ("mundo",), None)
    record.ruta = "api/products/"
    record.estado = 200
    record.cookie = "no-debe-salir"
    token = request_id_var.set("abc123abc")
    try:
        RequestIdFilter().filter(record)
    finally:
        request_id_var.reset(token)

    line = JsonFormatter().format(record)

    payload = json.loads(line)
    assert "\n" not in line
    assert payload["mensaje"] == "Hola mundo"
    assert payload["nivel"] == "INFO"
    assert payload["ruta"] == "api/products/"
    assert payload["request_id"] == "abc123abc"
    assert "cookie" not in payload


def test_json_formatter_reports_only_the_exception_type():
    try:
        raise ValueError("detalle con datos del usuario")
    except ValueError:
        import sys

        record = logging.LogRecord("x", logging.ERROR, __file__, 1, "Falló", (), sys.exc_info())

    payload = json.loads(JsonFormatter().format(record))

    assert payload["excepcion"] == "ValueError"
    assert "detalle con datos" not in json.dumps(payload)


def test_percentile_uses_the_nearest_rank():
    values = [float(v) for v in range(1, 101)]

    assert measure_performance.percentile(values, 95) == 95.0
    assert measure_performance.percentile([7.0], 95) == 7.0


def test_measure_performance_reports_p95_and_leaves_no_trace(monkeypatch, tmp_path):
    monkeypatch.setattr(measure_performance, "API_REQUESTS", (("CSRF", "/api/auth/csrf/"),))
    monkeypatch.setattr(
        measure_performance, "TOOL_QUERIES", (("consultar_proveedores", {"texto": "Bike"}),)
    )
    output = tmp_path / "rendimiento.md"
    out = StringIO()

    call_command("measure_performance", repeticiones=2, markdown=str(output), stdout=out)

    report = output.read_text(encoding="utf-8")
    assert "| CSRF |" in report
    assert "| consultar_proveedores |" in report
    assert "p95" in report
    assert not get_user_model().objects.filter(username="medicion-rendimiento").exists()
