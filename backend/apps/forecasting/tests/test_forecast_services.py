"""Pruebas de H24: servicio de pronóstico con el extracto de AdventureWorks."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from apps.forecasting import services
from apps.forecasting.methods import MOVING_AVERAGE, NAIVE
from apps.forecasting.models import Pronostico
from apps.forecasting.services import compare_methods, generate_forecasts, last_complete_month

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

# Extracto (apps/core/tests/aw_fixtures.py): el producto 870 vende 3 unidades en abril
# de 2014 y 6 en junio; mayo no tiene ningún pedido registrado en el extracto.


def test_last_complete_month():
    assert last_complete_month(date(2014, 6, 30)) == date(2014, 6, 1)
    assert last_complete_month(date(2014, 6, 29)) == date(2014, 5, 1)
    assert last_complete_month(date(2014, 3, 1)) == date(2014, 2, 1)


def test_month_without_any_order_is_missing_not_zero_demand():
    report = generate_forecasts(product_id=870, window=2)

    assert report.fecha_corte == date(2014, 6, 30)
    forecast = report.pronosticos[0]
    assert forecast.historial == [
        {"mes": "2014-04", "unidades": 3},
        {"mes": "2014-06", "unidades": 6},
    ]
    assert forecast.meses_usados == [
        {"mes": "2014-04", "unidades": 3, "dias": 30},
        {"mes": "2014-06", "unidades": 6, "dias": 30},
    ]
    assert forecast.demanda_diaria == pytest.approx(0.15)
    assert forecast.demanda_estimada == pytest.approx(4.5)
    assert any("1 meses sin ningún pedido" in note for note in forecast.notas)
    assert any("Historial corto" in note for note in forecast.notas)
    assert forecast.evaluacion is None


def test_default_window_needs_three_months_of_history():
    report = generate_forecasts(product_id=870)

    assert report.pronosticos == []
    assert report.omitidos[0].motivo.startswith("Historial de 2 meses con registro")


def test_naive_forecast_uses_the_last_month_and_scales_to_the_horizon():
    report = generate_forecasts(product_id=870, method=NAIVE, horizon_days=60)

    forecast = report.pronosticos[0]
    assert forecast.ventana is None
    assert forecast.demanda_diaria == pytest.approx(0.2)
    assert forecast.demanda_estimada == pytest.approx(12)


def test_holdout_evaluation_compares_against_naive():
    report = generate_forecasts(product_id=870, window=1, holdout=1)

    evaluation = report.pronosticos[0].evaluacion
    assert evaluation["desde"] == evaluation["hasta"] == "2014-06"
    # Entrena con abril (0.1/día) y estima junio: 3 frente a 6 reales.
    assert evaluation["metodo"]["mae"] == pytest.approx(3)
    assert evaluation["metodo"]["wape"] == pytest.approx(0.5)
    assert evaluation["ingenuo"] == evaluation["metodo"]
    assert evaluation["supera_ingenuo"] is True


def test_partial_month_is_not_used():
    report = generate_forecasts(product_id=870, method=NAIVE, cutoff=date(2014, 6, 29))

    assert report.fecha_corte == date(2014, 5, 31)
    assert report.pronosticos[0].meses_usados == [{"mes": "2014-04", "unidades": 3, "dias": 30}]


def test_products_without_sales_or_unknown_are_reported():
    no_sales = generate_forecasts(product_id=1).omitidos[0]
    unknown = generate_forecasts(product_id=99999).omitidos[0]

    assert no_sales.motivo == "Sin ventas registradas hasta el 2014-06-30."
    assert no_sales.product_name == "Adjustable Race"
    assert unknown.motivo == "El producto no existe en el catálogo."


def test_all_products_with_sales_are_considered():
    report = generate_forecasts(window=2)

    # 9007 y 9008 (sintéticos) solo venden en junio: un mes no alcanza para la ventana.
    assert [f.product_id for f in report.pronosticos] == [870]
    assert sorted(f.product_id for f in report.omitidos) == [9007, 9008]
    naive = generate_forecasts(method=NAIVE)
    assert sorted(f.product_id for f in naive.pronosticos) == [870, 9007, 9008]


def test_discontinued_products_are_not_forecast(monkeypatch):
    monkeypatch.setattr(
        services,
        "monthly_units_sold",
        lambda ids, *, end: {776: {date(2014, 4, 1): 5, date(2014, 6, 1): 5}},
    )

    report = generate_forecasts(product_id=776, window=1)

    assert report.pronosticos == []
    assert report.omitidos[0].motivo.startswith("Producto descontinuado: dejó de venderse el 2012-")


def test_persist_stores_method_window_horizon_and_dates():
    report = generate_forecasts(window=2, horizon_days=45, persist=True)

    stored = Pronostico.objects.get()
    assert report.pronosticos[0].forecast_id == stored.pk
    assert stored.product_id == 870
    assert stored.location_id is None
    assert stored.metodo == MOVING_AVERAGE
    assert stored.ventana == 2
    assert stored.horizonte == 45
    assert stored.demanda_estimada == Decimal("6.75")
    assert stored.fecha_corte == date(2014, 6, 30)
    assert stored.fecha_generacion is not None
    assert stored.detalle["periodo"] == "mes"
    assert stored.detalle["meses_usados"][0]["mes"] == "2014-04"
    assert stored.detalle["notas"]


def test_without_persist_nothing_is_stored():
    generate_forecasts(window=2)

    assert not Pronostico.objects.exists()


def test_unknown_method_is_rejected():
    with pytest.raises(ValueError):
        generate_forecasts(method="arima")


def test_compare_methods_uses_the_same_products_and_reports_the_best(monkeypatch):
    months = [date(2013, m, 1) for m in range(1, 13)]
    sales = {
        10: {month: 100 for month in months},  # demanda estable
        20: {month: (200 if i % 2 else 0) for i, month in enumerate(months)},  # alterna
        30: {month: 5 for month in months[-4:]},  # historial corto: queda fuera
    }
    monkeypatch.setattr(services, "monthly_units_sold", lambda ids, *, end: sales)
    monkeypatch.setattr(services, "months_with_orders", lambda *, end: months)

    result = compare_methods(cutoff=date(2013, 12, 31), holdout=3, windows=(2, 6))

    assert result.productos == 2
    assert (result.desde, result.hasta) == ("2013-10", "2013-12")
    by_config = {(row["metodo"], row["ventana"]): row["metricas"] for row in result.metodos}
    assert set(by_config) == {(NAIVE, None), (MOVING_AVERAGE, 2), (MOVING_AVERAGE, 6)}
    for metrics in by_config.values():
        assert metrics["n"] == 6
    assert by_config[(NAIVE, None)]["wape"] > by_config[(MOVING_AVERAGE, 2)]["wape"]
    assert result.mejor["metodo"] == MOVING_AVERAGE
