"""Pruebas de H11: generación de alertas de caducidad."""

from __future__ import annotations

from datetime import timedelta
from io import StringIO

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.utils import timezone

from apps.alerts.models import Alerta
from apps.alerts.services import generate_expiry_alerts
from apps.lots.models import Lote

pytestmark = pytest.mark.django_db


def create_lote(**overrides) -> Lote:
    now = timezone.now()
    data = {
        "product_id": 776,
        "location_id": 7,
        "codigo_lote": "L-001",
        "fecha_ingreso": now - timedelta(days=20),
        "fecha_caducidad": now + timedelta(days=5),
        "cantidad": 10,
    }
    data.update(overrides)
    return Lote.objects.create(**data)


def days_from_now(days: int):
    return timezone.now() + timedelta(days=days)


def test_lot_without_expiry_never_generates_alert():
    create_lote(fecha_caducidad=None)

    result = generate_expiry_alerts()

    assert result.lots_evaluated == 0
    assert result.created == 0
    assert Alerta.objects.count() == 0


def test_expiring_lot_creates_pending_alert():
    create_lote(fecha_caducidad=days_from_now(5))

    result = generate_expiry_alerts()

    alert = Alerta.objects.get()
    assert result.created == 1
    assert alert.product_id == 776
    assert alert.location_id == 7
    assert alert.tipo == Alerta.Tipo.CADUCIDAD
    assert alert.estado == Alerta.Estado.PENDIENTE
    assert alert.severidad == Alerta.Severidad.ALTA
    assert "L-001" in alert.mensaje
    assert "en 5 días" in alert.mensaje
    assert "10 unidades" in alert.mensaje


def test_expired_lot_is_critical():
    create_lote(fecha_caducidad=days_from_now(-1))

    generate_expiry_alerts()

    alert = Alerta.objects.get()
    assert alert.severidad == Alerta.Severidad.CRITICA
    assert "caducó" in alert.mensaje


@pytest.mark.parametrize(
    "days,severity",
    [
        (0, Alerta.Severidad.CRITICA),
        (1, Alerta.Severidad.ALTA),
        (10, Alerta.Severidad.ALTA),
        (11, Alerta.Severidad.MEDIA),
        (30, Alerta.Severidad.MEDIA),
    ],
)
def test_severity_scale(days, severity):
    create_lote(fecha_caducidad=days_from_now(days))

    generate_expiry_alerts()

    assert Alerta.objects.get().severidad == severity


def test_lot_beyond_default_threshold_is_ignored():
    create_lote(fecha_caducidad=days_from_now(31))

    result = generate_expiry_alerts()

    assert result.lots_evaluated == 0
    assert Alerta.objects.count() == 0


def test_custom_threshold_extends_coverage():
    create_lote(fecha_caducidad=days_from_now(45))

    result = generate_expiry_alerts(days=60)

    assert result.threshold_days == 60
    assert result.created == 1
    assert "en 45 días" in Alerta.objects.get().mensaje


def test_negative_threshold_is_rejected():
    with pytest.raises(ValueError):
        generate_expiry_alerts(days=-1)


def test_lot_without_remaining_quantity_is_ignored():
    create_lote(cantidad=0, fecha_caducidad=days_from_now(2))

    result = generate_expiry_alerts()

    assert result.lots_evaluated == 0
    assert Alerta.objects.count() == 0


def test_generation_is_idempotent():
    create_lote(fecha_caducidad=days_from_now(5))

    first = generate_expiry_alerts()
    second = generate_expiry_alerts()

    assert first.created == 1
    assert second.created == 0
    assert second.unchanged == 1
    assert Alerta.objects.count() == 1


def test_message_and_severity_update_when_lot_changes():
    lote = create_lote(cantidad=10, fecha_caducidad=days_from_now(5))
    generate_expiry_alerts()

    lote.cantidad = 2
    lote.fecha_caducidad = days_from_now(1)
    lote.save()

    result = generate_expiry_alerts()

    alert = Alerta.objects.get()
    assert result.updated == 1
    assert alert.severidad == Alerta.Severidad.ALTA
    assert "2 unidades" in alert.mensaje


def test_one_alert_per_product_and_location_describes_most_urgent_lot():
    create_lote(codigo_lote="L-TARDE", fecha_caducidad=days_from_now(10))
    create_lote(codigo_lote="L-PRONTO", fecha_caducidad=days_from_now(2))

    result = generate_expiry_alerts()

    alert = Alerta.objects.get()
    assert result.created == 1
    assert "L-PRONTO" in alert.mensaje
    assert "Hay 2 lotes" in alert.mensaje
    assert alert.severidad == Alerta.Severidad.ALTA


def test_same_lot_code_in_other_location_creates_separate_alert():
    create_lote(location_id=7)
    create_lote(location_id=60)

    result = generate_expiry_alerts()

    assert result.created == 2
    assert set(Alerta.objects.values_list("location_id", flat=True)) == {7, 60}


def test_resolved_alert_is_not_modified_and_new_pending_is_created():
    resolved = Alerta.objects.create(
        product_id=776,
        location_id=7,
        tipo=Alerta.Tipo.CADUCIDAD,
        severidad=Alerta.Severidad.BAJA,
        mensaje="Alerta cerrada manualmente.",
        estado=Alerta.Estado.RESUELTA,
    )
    create_lote(fecha_caducidad=days_from_now(4))

    result = generate_expiry_alerts()

    resolved.refresh_from_db()
    assert resolved.estado == Alerta.Estado.RESUELTA
    assert resolved.mensaje == "Alerta cerrada manualmente."
    assert result.created == 1
    assert Alerta.objects.filter(estado=Alerta.Estado.PENDIENTE).count() == 1


def test_alerts_of_other_types_are_untouched():
    other = Alerta.objects.create(
        product_id=1,
        location_id=1,
        tipo=Alerta.Tipo.DESABASTO,
        severidad=Alerta.Severidad.ALTA,
        mensaje="Cobertura insuficiente.",
    )
    create_lote(fecha_caducidad=days_from_now(3))

    generate_expiry_alerts()

    other.refresh_from_db()
    assert other.mensaje == "Cobertura insuficiente."
    assert Alerta.objects.filter(tipo=Alerta.Tipo.CADUCIDAD).count() == 1


def test_command_generates_alerts_and_reports_result():
    create_lote(fecha_caducidad=days_from_now(5))
    out = StringIO()

    call_command("generate_expiry_alerts", stdout=out)

    assert Alerta.objects.count() == 1
    assert "1 alertas creadas" in out.getvalue()


def test_command_accepts_custom_days():
    create_lote(fecha_caducidad=days_from_now(50))

    call_command("generate_expiry_alerts", days=60, stdout=StringIO())

    assert Alerta.objects.count() == 1


def test_command_rejects_negative_days():
    with pytest.raises(CommandError):
        call_command("generate_expiry_alerts", days=-1)
