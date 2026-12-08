from datetime import timedelta

import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.lots.models import Lote

pytestmark = pytest.mark.django_db


def crear_lote(**overrides):
    now = timezone.now()
    data = {
        "product_id": 1,
        "location_id": 1,
        "codigo_lote": "L-001",
        "fecha_ingreso": now,
        "fecha_caducidad": now + timedelta(days=30),
        "cantidad": 10,
    }
    data.update(overrides)
    return Lote.objects.create(**data)


def test_lote_valido_se_guarda():
    lote = crear_lote()
    assert lote.pk is not None
    assert lote.cantidad == 10


def test_cantidad_negativa_es_rechazada():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_lote(cantidad=-1)


def test_caducidad_anterior_al_ingreso_es_rechazada():
    now = timezone.now()
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_lote(fecha_ingreso=now, fecha_caducidad=now - timedelta(days=1))


def test_caducidad_es_opcional():
    lote = crear_lote(fecha_caducidad=None)
    assert lote.fecha_caducidad is None


def test_codigo_de_lote_unico_por_producto_y_ubicacion():
    crear_lote()
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_lote()
