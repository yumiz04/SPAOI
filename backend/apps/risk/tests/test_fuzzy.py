"""Escenarios del sistema difuso (H23, §13.3): reglas, monotonía, sensibilidad y consistencia."""

from __future__ import annotations

from itertools import product

import pytest

from apps.risk.fuzzy import (
    COVERAGE_MAX,
    RISK_TERMS,
    RULES,
    SPEC_RULES,
    RiskInferenceSystem,
    Thresholds,
    consequent_for,
    inference_system,
)
from apps.risk.services import level_for

SYSTEM = inference_system(Thresholds())

# Valores con pertenencia 1 a un único término (umbrales por defecto: 7, 30 y 1.0).
PURE = {
    "cobertura": {"baja": 3, "media": 30, "alta": 120},
    "tiempo_entrega": {"corto": 2, "medio": 17, "largo": 60},
    "variabilidad": {"baja": 0.1, "media": 0.6, "alta": 2.0},
}

COVERAGES = [0, 3, 7, 12, 20, 30, 45, 60, 90, 180]
LEAD_TIMES = [0, 3, 8, 15, 17, 22, 30, 45, 60, 120]
CVS = [0, 0.2, 0.4, 0.6, 0.8, 1.0, 1.5, 3]


def score(cobertura: float, tiempo: float, cv: float) -> float:
    return SYSTEM.infer(cobertura, tiempo, cv).score


# --- Reglas -------------------------------------------------------------------------


def test_rule_base_covers_all_27_combinations_and_includes_the_spec_rules():
    combos = {(r.cobertura, r.tiempo_entrega, r.variabilidad) for r in RULES}
    assert len(RULES) == len(combos) == 27
    by_antecedent = {(r.cobertura, r.tiempo_entrega, r.variabilidad): r for r in RULES}
    for coverage, lead_time, cv, risk in SPEC_RULES:
        rule = by_antecedent[(coverage, lead_time, cv)]
        assert rule.riesgo == risk
        assert rule.de_especificacion is True
    assert sum(r.de_especificacion for r in RULES) == len(SPEC_RULES)


def test_consequent_scale_is_monotonic():
    terms = [consequent_for(points) for points in range(9)]
    assert [RISK_TERMS.index(t) for t in terms] == sorted(RISK_TERMS.index(t) for t in terms)


@pytest.mark.parametrize(
    ("cobertura", "tiempo", "cv", "expected_level"),
    [
        ("baja", "largo", "alta", "alto"),  # muy alto
        ("baja", "medio", "media", "alto"),
        ("baja", "medio", "alta", "alto"),
        ("baja", "corto", "baja", "medio"),
        ("media", "largo", "alta", "alto"),
        ("media", "corto", "baja", "bajo"),
        ("alta", "largo", "alta", "medio"),
        ("alta", "corto", "baja", "bajo"),  # muy bajo
    ],
)
def test_spec_scenarios_give_the_expected_level(cobertura, tiempo, cv, expected_level):
    result = SYSTEM.infer(
        PURE["cobertura"][cobertura], PURE["tiempo_entrega"][tiempo], PURE["variabilidad"][cv]
    )

    assert level_for(result.score) == expected_level
    # Con valores puros solo se activa la regla de la especificación.
    assert len(result.reglas) == 1
    assert result.reglas[0].de_especificacion is True
    assert result.reglas[0].activacion == 1


def test_extreme_scenarios_reach_the_ends_of_the_scale():
    assert score(0, 120, 3) == pytest.approx(90)
    assert score(180, 0, 0) == pytest.approx(10)


# --- Monotonía ----------------------------------------------------------------------


def test_risk_never_decreases_when_lead_time_grows():
    for coverage, cv in product(COVERAGES, CVS):
        scores = [score(coverage, lead_time, cv) for lead_time in LEAD_TIMES]
        assert scores == sorted(scores), (coverage, cv, scores)


def test_risk_never_decreases_when_variability_grows():
    for coverage, lead_time in product(COVERAGES, LEAD_TIMES):
        scores = [score(coverage, lead_time, cv) for cv in CVS]
        assert scores == sorted(scores), (coverage, lead_time, scores)


def test_risk_never_increases_when_coverage_grows():
    for lead_time, cv in product(LEAD_TIMES, CVS):
        scores = [score(coverage, lead_time, cv) for coverage in COVERAGES]
        assert scores == sorted(scores, reverse=True), (lead_time, cv, scores)


# --- Sensibilidad -------------------------------------------------------------------


def test_coverage_is_the_most_influential_variable():
    base = (30, 17, 0.6)
    swing_coverage = score(3, 17, 0.6) - score(120, 17, 0.6)
    swing_lead_time = score(30, 60, 0.6) - score(30, 2, 0.6)
    swing_cv = score(30, 17, 2.0) - score(30, 17, 0.1)

    assert score(*base) == pytest.approx(50)
    assert swing_coverage > swing_lead_time > 0
    assert swing_coverage > swing_cv > 0


def test_small_input_changes_produce_small_output_changes():
    for coverage, lead_time, cv in product(COVERAGES[:-1], LEAD_TIMES[:-1], CVS[:-1]):
        here = score(coverage, lead_time, cv)
        assert abs(score(coverage + 1, lead_time, cv) - here) <= 5
        assert abs(score(coverage, lead_time + 1, cv) - here) <= 5
        assert abs(score(coverage, lead_time, cv + 0.05) - here) <= 5


def test_inputs_beyond_the_universe_are_clipped():
    assert score(COVERAGE_MAX * 10, 17, 0.6) == score(COVERAGE_MAX, 17, 0.6)
    assert score(30, 1000, 0.6) == score(30, 120, 0.6)
    assert score(30, 17, 50) == score(30, 17, 3)


def test_thresholds_shift_the_coverage_memberships():
    strict = RiskInferenceSystem(Thresholds(cobertura_critica=15, cobertura_baja=60))

    assert strict.infer(30, 17, 0.6).score > score(30, 17, 0.6)


# --- Consistencia y explicabilidad --------------------------------------------------


def test_same_inputs_always_give_the_same_result():
    first = SYSTEM.infer(12.5, 22, 0.75)
    again = SYSTEM.infer(12.5, 22, 0.75)
    fresh = RiskInferenceSystem(Thresholds()).infer(12.5, 22, 0.75)

    assert first == again == fresh


def test_input_partitions_sum_to_one():
    for name, values in (
        ("cobertura", COVERAGES),
        ("tiempo_entrega", LEAD_TIMES),
        ("variabilidad", CVS),
    ):
        for value in values:
            assert sum(SYSTEM.memberships(name, value).values()) == pytest.approx(1), (name, value)


def test_result_explains_memberships_and_activated_rules():
    result = SYSTEM.infer(12, 22, 0.5)

    assert set(result.pertenencias) == {"cobertura", "tiempo_entrega", "variabilidad"}
    assert sum(rule.activacion for rule in result.reglas) == pytest.approx(1, abs=1e-3)
    activations = [rule.activacion for rule in result.reglas]
    assert activations == sorted(activations, reverse=True)
    assert result.reglas[0].regla.startswith("Si la cobertura es ")
    assert sum(result.activacion_salida.values()) == pytest.approx(1, abs=1e-3)
