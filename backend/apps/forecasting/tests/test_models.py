from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from apps.forecasting.models import Pronostico

pytestmark = pytest.mark.django_db


def crear_pronostico(**overrides):
    data = {
        "product_id": 1,
        "location_id": 1,
        "horizonte": 30,
        "demanda_estimada": Decimal("12.50"),
        "metodo": Pronostico.Metodo.PROMEDIO_MOVIL,
        "ventana": 3,
    }
    data.update(overrides)
    return Pronostico.objects.create(**data)


def test_pronostico_valido_se_guarda():
    pronostico = crear_pronostico()
    assert pronostico.pk is not None
    assert pronostico.metodo == "promedio_movil"


def test_horizonte_debe_ser_positivo():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_pronostico(horizonte=0)


def test_demanda_estimada_no_puede_ser_negativa():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_pronostico(demanda_estimada=Decimal("-1"))


def test_metodo_invalido_es_rechazado():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_pronostico(metodo="regresion")


def test_ventana_es_opcional_pero_positiva_si_existe():
    assert crear_pronostico(metodo=Pronostico.Metodo.INGENUO, ventana=None).ventana is None
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_pronostico(ventana=0)
