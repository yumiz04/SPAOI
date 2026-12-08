"""Pruebas de H23: cálculo de entradas, salida explicable y persistencia."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from apps.risk import services
from apps.risk.models import ConfiguracionRiesgo, EvaluacionRiesgo
from apps.risk.services import evaluate_risk, level_for

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


@pytest.mark.parametrize(
    ("score", "level"),
    [(0, "bajo"), (34.99, "bajo"), (35, "medio"), (69.99, "medio"), (70, "alto"), (100, "alto")],
)
def test_level_follows_the_spec_ranges(score, level):
    assert level_for(score) == level


def test_evaluation_uses_last_sale_date_and_a_twelve_week_window():
    report = evaluate_risk()

    assert report.fecha_referencia == date(2014, 6, 30)
    assert report.ventana == {"inicio": "2014-04-08", "fin": "2014-06-30", "semanas": 12}
    assert report.persistido is False


def test_product_with_sales_is_evaluated_with_explainable_output():
    report = evaluate_risk()

    # Extracto de AdventureWorks: solo el producto 870 tiene ventas en la ventana.
    assert [(a.product_id, a.location_id) for a in report.evaluaciones] == [(870, 7)]
    assessment = report.evaluaciones[0]
    assert assessment.score == pytest.approx(50)
    assert assessment.nivel == "medio"
    variables = assessment.variables
    assert variables["existencia"] == 252
    assert variables["ventas_semanales"] == [0] * 11 + [6]
    assert variables["cobertura_dias"] == 3528.0
    assert variables["tiempo_entrega_dias"] == 45.0
    assert variables["fuente_tiempo_entrega"] == "proveedores"
    assert variables["proveedores"] == 1
    assert variables["coeficiente_variacion"] == pytest.approx(3.3166, abs=1e-4)
    assert assessment.datos_faltantes == []
    # Valores fuera del universo se recortan y se explica.
    assert any("Cobertura mayor" in note for note in assessment.notas)
    assert any("Coeficiente de variación mayor" in note for note in assessment.notas)
    assert set(assessment.pertenencias) == {"cobertura", "tiempo_entrega", "variabilidad"}
    assert assessment.reglas_activadas
    assert assessment.explicacion.startswith("Riesgo medio (50.00/100)")
    assert assessment.fecha is not None


def test_products_without_sales_are_not_evaluated_and_explain_why():
    report = evaluate_risk()

    skipped = {(a.product_id, a.location_id): a for a in report.no_evaluadas}
    assert set(skipped) == {(1, 1), (1, 6), (1, 50), (776, 7), (776, 60), (853, 7)}
    for assessment in skipped.values():
        assert assessment.score is None
        assert assessment.variables["cobertura_dias"] is None
        assert assessment.variables["coeficiente_variacion"] is None
        assert any("cobertura es indefinida" in text for text in assessment.datos_faltantes)
    assert skipped[(776, 7)].variables["fuente_tiempo_entrega"] == "fabricacion"


def test_reference_date_without_sales_evaluates_nothing():
    report = evaluate_risk(reference_date=date(2000, 1, 1))

    assert report.evaluaciones == []
    assert len(report.no_evaluadas) == 7


def test_filters_restrict_the_rows():
    report = evaluate_risk(product_id=1, location_id=6)

    assert [(a.product_id, a.location_id) for a in report.no_evaluadas] == [(1, 6)]
    assert report.evaluaciones == []


def test_persist_stores_the_explanation_detail():
    report = evaluate_risk(persist=True)

    stored = EvaluacionRiesgo.objects.get()
    assert report.evaluaciones[0].evaluation_id == stored.pk
    assert (stored.product_id, stored.location_id) == (870, 7)
    assert stored.score == Decimal("50.00")
    assert stored.nivel == "medio"
    assert stored.explicacion == report.evaluaciones[0].explicacion
    detail = stored.detalle
    assert detail["fecha_referencia"] == "2014-06-30"
    assert detail["umbrales"] == {
        "cobertura_critica": 7.0,
        "cobertura_baja": 30.0,
        "variabilidad_alta": 1.0,
    }
    assert detail["variables"]["cobertura_dias"] == 3528.0
    assert detail["reglas_activadas"][0]["regla"].startswith("Si la cobertura es ")
    assert detail["datos_faltantes"] == []


def test_without_persist_nothing_is_stored():
    evaluate_risk()

    assert not EvaluacionRiesgo.objects.exists()


def test_active_configuration_thresholds_are_used():
    ConfiguracionRiesgo.objects.create(
        cobertura_critica=Decimal("10"),
        cobertura_baja=Decimal("45"),
        variabilidad_alta=Decimal("2.5"),
    )

    report = evaluate_risk()

    assert report.umbrales.cobertura_critica == 10
    assert report.umbrales.cobertura_baja == 45
    assert report.umbrales.variabilidad_alta == 2.5


def test_manufactured_product_uses_days_to_manufacture(monkeypatch):
    def fake_weekly(product_ids, *, end, weeks):
        return {pid: [5] * weeks for pid in product_ids}

    monkeypatch.setattr(services, "weekly_units_sold", fake_weekly)

    report = evaluate_risk(product_id=776, location_id=7)

    assert len(report.evaluaciones) == 1
    assessment = report.evaluaciones[0]
    assert assessment.variables["fuente_tiempo_entrega"] == "fabricacion"
    assert assessment.variables["coeficiente_variacion"] == 0
    assert any("días de fabricación" in note for note in assessment.notas)
