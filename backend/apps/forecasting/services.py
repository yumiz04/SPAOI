"""Pronóstico de demanda por promedio móvil y pronóstico ingenuo (H24, especificación §9).

El pronóstico es un **cálculo exploratorio**, no un dato histórico. Decisiones:

- Periodo mensual (mes calendario). La demanda semanal de AdventureWorks es muy
  irregular porque los distribuidores piden una vez al mes; ver
  ``docs/ai-evaluation/pronostico_demanda.md``.
- Solo se usan meses completos: si la fecha de corte no es fin de mes, ese mes se
  descarta.
- Un mes sin ningún pedido en toda la base no tiene registro y se omite; un mes con
  pedidos pero sin ventas del producto cuenta como demanda 0. El historial de cada
  producto empieza en su primer mes con ventas.
- Las ventas no tienen ubicación: el pronóstico es por producto (``location_id`` nulo).
- La evaluación reserva los últimos meses y estima con los anteriores (origen fijo).
"""

from __future__ import annotations

import logging
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.catalog.selectors import products_by_ids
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
from apps.forecasting.models import Pronostico
from apps.sales.selectors import last_sale_date, monthly_units_sold, months_with_orders

logger = logging.getLogger(__name__)

DEFAULT_WINDOW = 3
DEFAULT_HORIZON_DAYS = 30
MAX_HORIZON_DAYS = 180
MAX_WINDOW = 24
DEFAULT_HOLDOUT = 3
HISTORY_SHOWN = 12
SHORT_HISTORY = 6
COMPARED_WINDOWS = (2, 3, 6)


def _month_label(month: date) -> str:
    return month.strftime("%Y-%m")


def last_complete_month(as_of: date) -> date:
    """Primer día del último mes completo hasta ``as_of``."""
    if as_of.day == days_in_month(as_of):
        return as_of.replace(day=1)
    return (as_of.replace(day=1) - timedelta(days=1)).replace(day=1)


def _month_end(month: date) -> date:
    return month.replace(day=days_in_month(month))


def _cutoff(cutoff: date | None) -> tuple[date, date]:
    """Devuelve (último mes completo, último día de datos usados)."""
    as_of = cutoff or last_sale_date() or timezone.localdate()
    month = last_complete_month(as_of)
    return month, _month_end(month)


def _histories(product_ids: Iterable[int] | None, data_end: date) -> dict[int, list[MonthlyPoint]]:
    """Serie mensual de cada producto desde su primer mes con ventas."""
    sales = monthly_units_sold(product_ids, end=data_end)
    registered = months_with_orders(end=data_end)
    histories = {}
    for product_id, by_month in sales.items():
        first = min(by_month)
        histories[product_id] = [
            MonthlyPoint(month, by_month.get(month, 0)) for month in registered if month >= first
        ]
    return histories


def _missing_months(history: Sequence[MonthlyPoint]) -> int:
    """Meses del calendario entre el primero y el último de la serie sin registro."""
    if not history:
        return 0
    first, last = history[0].month, history[-1].month
    span = (last.year - first.year) * 12 + last.month - first.month + 1
    return span - len(history)


@dataclass
class ForecastResult:
    product_id: int
    product_name: str
    product_number: str
    metodo: str
    ventana: int | None
    horizonte_dias: int
    demanda_diaria: float | None = None
    demanda_estimada: float | None = None
    meses_usados: list[dict[str, Any]] = field(default_factory=list)
    historial: list[dict[str, Any]] = field(default_factory=list)
    evaluacion: dict[str, Any] | None = None
    motivo: str | None = None
    notas: list[str] = field(default_factory=list)
    fecha_generacion: datetime | None = None
    forecast_id: int | None = None

    @property
    def generado(self) -> bool:
        return self.demanda_estimada is not None


@dataclass(frozen=True)
class ForecastReport:
    fecha_corte: date
    ultimo_mes: date
    metodo: str
    ventana: int | None
    horizonte_dias: int
    meses_reservados: int
    persistido: bool
    pronosticos: list[ForecastResult]
    omitidos: list[ForecastResult]


def _evaluation(
    history: Sequence[MonthlyPoint], method: str, window: int | None, holdout: int
) -> dict[str, Any] | None:
    pairs = holdout_pairs(history, method, window, holdout)
    if pairs is None:
        return None
    naive_pairs = holdout_pairs(history, NAIVE, None, holdout)
    chosen = error_metrics(pairs)
    naive = error_metrics(naive_pairs) if naive_pairs else None
    test = history[-holdout:]
    return {
        "meses_reservados": holdout,
        "desde": _month_label(test[0].month),
        "hasta": _month_label(test[-1].month),
        "metodo": chosen.as_dict(),
        "ingenuo": None if naive is None else naive.as_dict(),
        "supera_ingenuo": None if naive is None else chosen.mae <= naive.mae,
    }


def _is_discontinued(product, data_end: date) -> date | None:
    for value in (product.sell_end_date, product.discontinued_date):
        if value is not None and value.date() <= data_end:
            return value.date()
    return None


def generate_forecasts(
    *,
    product_id: int | None = None,
    method: str = MOVING_AVERAGE,
    window: int | None = DEFAULT_WINDOW,
    horizon_days: int = DEFAULT_HORIZON_DAYS,
    cutoff: date | None = None,
    holdout: int = DEFAULT_HOLDOUT,
    persist: bool = False,
) -> ForecastReport:
    """Pronostica la demanda de los próximos ``horizon_days`` días por producto.

    Sin ``product_id`` pronostica todos los productos con ventas. Con ``persist``
    guarda los pronósticos generados en ``app_pronostico`` en una transacción.
    """
    if method not in (MOVING_AVERAGE, NAIVE):
        raise ValueError(f"Método desconocido: {method}.")
    window = None if method == NAIVE else window
    size = window_for(method, window)
    last_month, data_end = _cutoff(cutoff)

    histories = _histories(None if product_id is None else [product_id], data_end)
    candidate_ids = [product_id] if product_id is not None else sorted(histories)
    products = products_by_ids(candidate_ids)
    now = timezone.now()

    generated: list[ForecastResult] = []
    skipped: list[ForecastResult] = []
    for pid in candidate_ids:
        product = products.get(pid)
        if product is None and product_id is None:
            # Ventas de productos que no están en el catálogo: no se pronostican.
            continue
        result = ForecastResult(
            product_id=pid,
            product_name=product.name if product else "",
            product_number=product.product_number if product else "",
            metodo=method,
            ventana=window,
            horizonte_dias=horizon_days,
        )
        history = histories.get(pid, [])
        result.historial = [
            {"mes": _month_label(p.month), "unidades": p.units} for p in history[-HISTORY_SHOWN:]
        ]
        ended = _is_discontinued(product, data_end) if product else None
        if product is None:
            result.motivo = "El producto no existe en el catálogo."
        elif not history:
            result.motivo = f"Sin ventas registradas hasta el {data_end.isoformat()}."
        elif ended:
            result.motivo = (
                f"Producto descontinuado: dejó de venderse el {ended.isoformat()}, no se "
                "pronostica demanda futura."
            )
        elif len(history) < size:
            result.motivo = (
                f"Historial de {len(history)} meses con registro, menor que los {size} que "
                "requiere el método."
            )
        if result.motivo:
            skipped.append(result)
            continue

        rate = daily_rate(history, method, window)
        used = history[-size:]
        result.demanda_diaria = round(rate, 4)
        result.demanda_estimada = round(rate * horizon_days, 2)
        result.meses_usados = [
            {"mes": _month_label(p.month), "unidades": p.units, "dias": p.days} for p in used
        ]
        result.evaluacion = _evaluation(history, method, window, holdout)
        result.fecha_generacion = now

        missing = _missing_months(history)
        if missing:
            result.notas.append(
                f"{missing} meses sin ningún pedido registrado en la base se omitieron: "
                "falta de registro, no demanda cero."
            )
        if any(p.units == 0 for p in used):
            result.notas.append(
                "La ventana incluye meses con pedidos registrados pero sin ventas del "
                "producto (demanda 0)."
            )
        if len(history) < SHORT_HISTORY:
            result.notas.append(
                f"Historial corto ({len(history)} meses): estimación poco confiable."
            )
        if result.evaluacion is None:
            result.notas.append(
                f"No hay historial suficiente para reservar {holdout} meses y evaluar el error."
            )
        elif result.evaluacion["supera_ingenuo"] is False:
            result.notas.append(
                "En los meses reservados, el pronóstico ingenuo tuvo menor error (MAE) que "
                "este método."
            )
        generated.append(result)

    generated.sort(key=lambda r: (-r.demanda_estimada, r.product_id))
    if persist and generated:
        _persist(generated, data_end)
    logger.info(
        "Pronóstico %s (ventana %s) con corte %s: %s generados, %s omitidos, persistido=%s.",
        method,
        window,
        data_end,
        len(generated),
        len(skipped),
        persist,
    )
    return ForecastReport(
        fecha_corte=data_end,
        ultimo_mes=last_month,
        metodo=method,
        ventana=window,
        horizonte_dias=horizon_days,
        meses_reservados=holdout,
        persistido=persist,
        pronosticos=generated,
        omitidos=skipped,
    )


def _detail(result: ForecastResult, data_end: date) -> dict[str, Any]:
    return {
        "periodo": "mes",
        "fecha_corte": data_end.isoformat(),
        "demanda_diaria": result.demanda_diaria,
        "meses_usados": result.meses_usados,
        "historial": result.historial,
        "evaluacion": result.evaluacion,
        "notas": result.notas,
    }


@transaction.atomic
def _persist(results: list[ForecastResult], data_end: date) -> None:
    created = Pronostico.objects.bulk_create(
        Pronostico(
            product_id=r.product_id,
            location_id=None,
            fecha_generacion=r.fecha_generacion,
            horizonte=r.horizonte_dias,
            demanda_estimada=Decimal(str(r.demanda_estimada)).quantize(Decimal("0.01")),
            metodo=r.metodo,
            ventana=r.ventana,
            fecha_corte=data_end,
            detalle=_detail(r, data_end),
        )
        for r in results
    )
    for result, forecast in zip(results, created, strict=True):
        result.forecast_id = forecast.pk


@dataclass(frozen=True)
class MethodComparison:
    fecha_corte: date
    meses_reservados: int
    desde: str
    hasta: str
    productos: int
    metodos: list[dict[str, Any]]
    mejor: dict[str, Any] | None


def compare_methods(
    *,
    cutoff: date | None = None,
    holdout: int = DEFAULT_HOLDOUT,
    windows: Sequence[int] = COMPARED_WINDOWS,
) -> MethodComparison:
    """Compara el ingenuo y los promedios móviles en los últimos ``holdout`` meses.

    Todos los métodos se evalúan sobre los mismos productos: los que tienen, antes
    del periodo reservado, al menos tantos meses como la ventana más grande. Los
    errores se agregan sobre todos los pares producto–mes.
    """
    last_month, data_end = _cutoff(cutoff)
    histories = _histories(None, data_end)
    largest = max([1, *windows])
    eligible = {
        pid: history
        for pid, history in histories.items()
        if len(history) - holdout >= largest and history[-1].month == last_month
    }
    configs = [(NAIVE, None), *((MOVING_AVERAGE, w) for w in windows)]
    rows = []
    for method, window in configs:
        pairs = [
            pair
            for history in eligible.values()
            for pair in holdout_pairs(history, method, window, holdout) or []
        ]
        metrics = error_metrics(pairs).as_dict() if pairs else None
        rows.append({"metodo": method, "ventana": window, "metricas": metrics})

    scored = [row for row in rows if row["metricas"] and row["metricas"]["wape"] is not None]
    best = min(scored, key=lambda row: row["metricas"]["wape"]) if scored else None
    first_test = last_month
    for _ in range(holdout - 1):
        first_test = (first_test - timedelta(days=1)).replace(day=1)
    return MethodComparison(
        fecha_corte=data_end,
        meses_reservados=holdout,
        desde=_month_label(first_test),
        hasta=_month_label(last_month),
        productos=len(eligible),
        metodos=rows,
        mejor=best,
    )
