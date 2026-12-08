"""Pruebas de H11: comando ``seed_lots`` de datos de demostración."""

from __future__ import annotations

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.utils import timezone

from apps.alerts.models import Alerta
from apps.lots.models import Lote

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def run_seed(**options) -> str:
    out = StringIO()
    call_command("seed_lots", stdout=out, **options)
    return out.getvalue()


def demo_lots():
    return Lote.objects.filter(codigo_lote__startswith="DEMO-")


def test_seed_lots_creates_demo_lots_with_relative_dates():
    run_seed()

    assert demo_lots().count() == 6
    soon = Lote.objects.get(codigo_lote="DEMO-776-07-A")
    days = (soon.fecha_caducidad.date() - timezone.localdate()).days
    assert days == 5
    assert soon.cantidad == 12

    expired = Lote.objects.get(codigo_lote="DEMO-870-07-A")
    assert (expired.fecha_caducidad.date() - timezone.localdate()).days == -2


def test_seed_lots_does_not_infer_expiry_for_lot_without_date():
    run_seed()

    lot = Lote.objects.get(codigo_lote="DEMO-853-07-A")
    assert lot.fecha_caducidad is None
    assert lot.cantidad == 20


def test_seed_lots_is_idempotent_and_refreshes_dates():
    run_seed()
    first = {lote.codigo_lote: lote.fecha_ingreso for lote in demo_lots()}

    run_seed()

    assert demo_lots().count() == 6
    assert Alerta.objects.filter(tipo=Alerta.Tipo.CADUCIDAD).count() == 3
    # La fecha se recalcula respecto a hoy, no se duplica ni se conserva la anterior.
    for lote in demo_lots():
        assert lote.fecha_ingreso.date() == first[lote.codigo_lote].date()


def test_seed_lots_generates_expiry_alerts_by_default():
    run_seed()

    alerts = Alerta.objects.filter(tipo=Alerta.Tipo.CADUCIDAD, estado=Alerta.Estado.PENDIENTE)
    assert alerts.count() == 3
    critical = alerts.get(product_id=870)
    assert critical.severidad == Alerta.Severidad.CRITICA
    assert "DEMO-870-07-A" in critical.mensaje


def test_seed_lots_can_skip_alerts():
    run_seed(skip_alerts=True)

    assert demo_lots().count() == 6
    assert Alerta.objects.count() == 0


def test_reset_removes_only_demo_lots():
    manual = Lote.objects.create(
        product_id=776,
        location_id=7,
        codigo_lote="MANUAL-001",
        fecha_ingreso=timezone.now() - timedelta(days=5),
        fecha_caducidad=timezone.now() + timedelta(days=5),
        cantidad=3,
    )
    run_seed()

    run_seed(reset=True)

    assert Lote.objects.filter(pk=manual.pk).exists()
    assert demo_lots().count() == 6
