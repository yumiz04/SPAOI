import pytest
from django.db import IntegrityError, transaction

from apps.alerts.models import Alerta

pytestmark = pytest.mark.django_db


def crear_alerta(**overrides):
    data = {
        "product_id": 1,
        "location_id": 1,
        "tipo": Alerta.Tipo.DESABASTO,
        "severidad": Alerta.Severidad.ALTA,
        "mensaje": "Cobertura por debajo del umbral.",
    }
    data.update(overrides)
    return Alerta.objects.create(**data)


def test_alerta_valida_se_guarda_con_estado_pendiente():
    alerta = crear_alerta()
    assert alerta.estado == Alerta.Estado.PENDIENTE


@pytest.mark.parametrize(
    "campo, valor",
    [
        ("tipo", "inventado"),
        ("severidad", "extrema"),
        ("estado", "archivada"),
    ],
)
def test_estados_invalidos_son_rechazados(campo, valor):
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_alerta(**{campo: valor})


def test_severidad_critica_es_valida():
    alerta = crear_alerta(severidad=Alerta.Severidad.CRITICA)
    assert alerta.severidad == "critica"
