"""Pruebas de H24: métodos de pronóstico y métricas, sin base de datos."""

from __future__ import annotations

import math
from datetime import date

import pytest

from apps.forecasting.methods import (
    MOVING_AVERAGE,
    NAIVE,
    MonthlyPoint,
    daily_rate,
    days_in_month,
    error_metrics,
    holdout_pairs,
    window_for,
)


def series(*units: int, start: date = date(2014, 1, 1)) -> list[MonthlyPoint]:
    points = []
    year, month = start.year, start.month
    for value in units:
        points.append(MonthlyPoint(date(year, month, 1), value))
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return points


def test_days_in_month_handles_leap_years():
    assert days_in_month(date(2012, 2, 1)) == 29
    assert days_in_month(date(2014, 2, 1)) == 28
    assert days_in_month(date(2014, 1, 1)) == 31


def test_moving_average_divides_units_by_the_days_of_the_window():
    history = series(310, 280, 310, 600)  # ene, feb, mar, abr 2014

    assert daily_rate(history, MOVING_AVERAGE, 3) == pytest.approx((280 + 310 + 600) / 89)
    assert daily_rate(history, MOVING_AVERAGE, 1) == pytest.approx(20)


def test_naive_uses_only_the_last_month():
    history = series(310, 280, 310, 600)

    assert window_for(NAIVE, 6) == 1
    assert daily_rate(history, NAIVE, None) == pytest.approx(600 / 30)


def test_rate_requires_enough_history_and_a_valid_window():
    with pytest.raises(ValueError):
        daily_rate(series(10, 20), MOVING_AVERAGE, 3)
    with pytest.raises(ValueError):
        window_for(MOVING_AVERAGE, 0)


def test_error_metrics():
    metrics = error_metrics([(10, 8), (0, 2), (20, 26)])

    assert metrics.n == 3
    assert metrics.mae == pytest.approx(10 / 3)
    assert metrics.rmse == pytest.approx(math.sqrt((4 + 4 + 36) / 3))
    assert metrics.wape == pytest.approx(10 / 30)
    assert metrics.real_total == 30
    assert metrics.estimado_total == 36


def test_wape_is_not_available_when_actual_demand_is_zero():
    assert error_metrics([(0, 1), (0, 0)]).wape is None
    with pytest.raises(ValueError):
        error_metrics([])


def test_holdout_only_uses_months_before_the_reserved_period():
    # El valor atípico del periodo reservado no puede influir en la estimación.
    history = series(31, 28, 31, 30, 3100, start=date(2013, 1, 1))  # ene–may 2013

    pairs = holdout_pairs(history, MOVING_AVERAGE, 2, holdout=2)

    rate = (31 + 30) / (31 + 30)  # marzo y abril
    assert pairs == [(30, pytest.approx(rate * 30)), (3100, pytest.approx(rate * 31))]


def test_holdout_without_enough_training_history_is_not_available():
    history = series(10, 20, 30)

    assert holdout_pairs(history, MOVING_AVERAGE, 3, holdout=1) is None
    assert holdout_pairs(history, NAIVE, None, holdout=3) is None
    assert holdout_pairs(history, NAIVE, None, holdout=2) == [
        (20, pytest.approx(10 / 31 * 28)),
        (30, pytest.approx(10 / 31 * 31)),
    ]
