from decimal import Decimal

import pytest
from django.db import IntegrityError, transaction

from apps.risk.models import ConfiguracionRiesgo, EvaluacionRiesgo

pytestmark = pytest.mark.django_db


def crear_configuracion(**overrides):
    data = {
        "cobertura_baja": Decimal("10.00"),
        "cobertura_critica": Decimal("5.00"),
        "variabilidad_alta": Decimal("0.50"),
    }
    data.update(overrides)
    return ConfiguracionRiesgo.objects.create(**data)


def crear_evaluacion(**overrides):
    data = {
        "product_id": 1,
        "location_id": 1,
        "score": Decimal("72.50"),
        "nivel": EvaluacionRiesgo.Nivel.ALTO,
        "explicacion": "Cobertura baja con tiempo de entrega largo.",
    }
    data.update(overrides)
    return EvaluacionRiesgo.objects.create(**data)


def test_configuracion_valida_es_activa_por_defecto():
    configuracion = crear_configuracion()
    assert configuracion.activo is True


def test_cobertura_critica_no_puede_superar_la_baja():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_configuracion(cobertura_baja=Decimal("3"), cobertura_critica=Decimal("5"))


@pytest.mark.parametrize(
    "campo",
    ["cobertura_baja", "cobertura_critica", "variabilidad_alta"],
)
def test_umbrales_negativos_son_rechazados(campo):
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_configuracion(**{campo: Decimal("-1")})


def test_solo_puede_existir_una_configuracion_activa():
    crear_configuracion()
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_configuracion()


def test_se_pueden_conservar_configuraciones_inactivas():
    crear_configuracion()
    crear_configuracion(activo=False)
    assert ConfiguracionRiesgo.objects.filter(activo=False).count() == 1


def test_evaluacion_valida_se_guarda():
    evaluacion = crear_evaluacion()
    assert evaluacion.score == Decimal("72.50")
    assert evaluacion.nivel == "alto"


@pytest.mark.parametrize("score", [Decimal("-0.01"), Decimal("100.01")])
def test_score_fuera_de_rango_es_rechazado(score):
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_evaluacion(score=score)


def test_nivel_invalido_es_rechazado():
    with pytest.raises(IntegrityError):
        with transaction.atomic():
            crear_evaluacion(nivel="otro")
