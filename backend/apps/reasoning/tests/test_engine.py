"""Pruebas de H21: motor de reglas y servicio de evaluación."""

from __future__ import annotations

from datetime import UTC, date, datetime

import pytest

from apps.lots.models import Lote
from apps.reasoning.engine import Finding, Rule, RuleContext, RuleEngine, UnknownRule
from apps.reasoning.services import ENGINE, evaluate_rules

AS_OF = date(2014, 8, 20)


def fixed_rule(codigo: str, *findings: Finding, filtra_ubicacion: bool = True) -> Rule:
    return Rule(
        codigo=codigo,
        nombre=codigo,
        descripcion="Regla de prueba.",
        criterio_severidad="Fija.",
        entidad="prueba",
        filtra_ubicacion=filtra_ubicacion,
        evaluar=lambda context: list(findings),
    )


def finding(regla: str, severidad: str, entidad_id: str) -> Finding:
    return Finding(
        regla=regla, severidad=severidad, entidad="prueba", entidad_id=entidad_id, mensaje="-"
    )


def test_engine_registers_the_three_documented_rules():
    assert [rule.codigo for rule in ENGINE.rules] == [
        "lote_vencido",
        "existencia_bajo_minimo",
        "orden_compra_atrasada",
    ]
    for rule in ENGINE.rules:
        assert rule.descripcion and rule.criterio_severidad


def test_engine_rejects_duplicate_codes_and_unknown_rules():
    with pytest.raises(ValueError):
        RuleEngine([fixed_rule("a"), fixed_rule("a")])
    with pytest.raises(UnknownRule):
        RuleEngine([fixed_rule("a")]).evaluate(RuleContext(as_of=AS_OF), ["b"])


def test_findings_are_sorted_by_severity_then_rule_and_entity():
    engine = RuleEngine(
        [
            fixed_rule("b", finding("b", "media", "1"), finding("b", "critica", "2")),
            fixed_rule("a", finding("a", "alta", "9"), finding("a", "critica", "3")),
        ]
    )

    evaluation = engine.evaluate(RuleContext(as_of=AS_OF))

    assert [(f.severidad, f.regla, f.entidad_id) for f in evaluation.hallazgos] == [
        ("critica", "a", "3"),
        ("critica", "b", "2"),
        ("alta", "a", "9"),
        ("media", "b", "1"),
    ]


def test_a_failing_rule_does_not_stop_the_others(caplog):
    def broken(context):
        raise RuntimeError("detalle interno")

    engine = RuleEngine(
        [
            Rule("rota", "Rota", "-", "-", "prueba", True, broken),
            fixed_rule("ok", finding("ok", "alta", "1")),
        ]
    )

    evaluation = engine.evaluate(RuleContext(as_of=AS_OF))

    errors = {outcome.regla.codigo: outcome.error for outcome in evaluation.resultados}
    assert errors == {"rota": "No fue posible evaluar la regla.", "ok": None}
    assert [f.regla for f in evaluation.hallazgos] == ["ok"]
    assert "detalle interno" not in caplog.text


def test_empty_selection_evaluates_no_rule():
    engine = RuleEngine([fixed_rule("a", finding("a", "alta", "1"))])

    assert engine.evaluate(RuleContext(as_of=AS_OF), []).hallazgos == []


@pytest.mark.django_db(databases=["default", "aw"])
def test_service_filters_by_severity_and_summarises_each_rule():
    Lote.objects.create(
        product_id=870,
        location_id=7,
        codigo_lote="L-1",
        fecha_ingreso=datetime(2014, 1, 1, tzinfo=UTC),
        fecha_caducidad=datetime(2014, 8, 1, tzinfo=UTC),
        cantidad=3,
    )

    report = evaluate_rules(fecha_referencia=AS_OF, severidad="critica")

    assert report.fecha_referencia == AS_OF
    assert [(f.regla, f.entidad_id) for f in report.hallazgos] == [
        ("existencia_bajo_minimo", "853"),
        ("lote_vencido", str(Lote.objects.get().pk)),
    ]
    assert report.resumen == [
        {"regla": "lote_vencido", "nombre": "Lote vencido", "hallazgos": 1, "error": None},
        {
            "regla": "existencia_bajo_minimo",
            "nombre": "Existencia bajo mínimo",
            "hallazgos": 1,
            "error": None,
        },
        {
            "regla": "orden_compra_atrasada",
            "nombre": "Orden de compra atrasada",
            "hallazgos": 0,
            "error": None,
        },
    ]
    assert report.notas == []


@pytest.mark.django_db(databases=["default", "aw"])
def test_service_skips_rules_that_cannot_filter_by_location():
    report = evaluate_rules(fecha_referencia=AS_OF, location_id=7)

    assert [row["regla"] for row in report.resumen] == ["lote_vencido"]
    assert report.hallazgos == []
    assert report.notas == [
        "Reglas omitidas porque no se pueden acotar por ubicación: "
        "existencia_bajo_minimo, orden_compra_atrasada."
    ]


@pytest.mark.django_db(databases=["default", "aw"])
def test_service_defaults_reference_date_to_today(monkeypatch):
    monkeypatch.setattr("apps.reasoning.services.timezone.localdate", lambda: date(2020, 1, 2))

    assert evaluate_rules(reglas=["lote_vencido"]).fecha_referencia == date(2020, 1, 2)
