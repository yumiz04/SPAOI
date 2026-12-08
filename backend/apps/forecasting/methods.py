"""Métodos de pronóstico y métricas de error (H24), sin acceso a datos.

La serie es mensual: una lista de ``MonthlyPoint`` (mes, unidades) en orden
cronológico, ya sin los meses que no tienen registro. Los métodos estiman una
**demanda diaria** (unidades / días de los meses usados) para que el horizonte
pueda expresarse en días aunque los meses tengan distinta duración:

- ``promedio_movil``: suma de las unidades de los últimos ``ventana`` meses dividida
  entre sus días.
- ``ingenuo``: el último mes (equivale a un promedio móvil de ventana 1).
"""

from __future__ import annotations

import calendar
import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

MOVING_AVERAGE = "promedio_movil"
NAIVE = "ingenuo"


@dataclass(frozen=True)
class MonthlyPoint:
    month: date  # primer día del mes
    units: int

    @property
    def days(self) -> int:
        return days_in_month(self.month)


def days_in_month(month: date) -> int:
    return calendar.monthrange(month.year, month.month)[1]


def window_for(method: str, window: int | None) -> int:
    """Meses que usa el método: la ventana del promedio móvil o 1 para el ingenuo."""
    if method == NAIVE:
        return 1
    if not window or window < 1:
        raise ValueError("El promedio móvil requiere una ventana de al menos un mes.")
    return window


def daily_rate(history: Sequence[MonthlyPoint], method: str, window: int | None) -> float:
    """Demanda diaria estimada con los últimos meses de ``history``."""
    size = window_for(method, window)
    if len(history) < size:
        raise ValueError(f"Se necesitan {size} meses de historial y hay {len(history)}.")
    used = history[-size:]
    return sum(point.units for point in used) / sum(point.days for point in used)


@dataclass(frozen=True)
class ErrorMetrics:
    """Errores de un conjunto de pares (real, estimado)."""

    n: int
    mae: float
    rmse: float
    wape: float | None  # None si la demanda real total es 0
    real_total: float
    estimado_total: float

    def as_dict(self) -> dict:
        return {
            "n": self.n,
            "mae": round(self.mae, 4),
            "rmse": round(self.rmse, 4),
            "wape": None if self.wape is None else round(self.wape, 4),
            "real_total": round(self.real_total, 2),
            "estimado_total": round(self.estimado_total, 2),
        }


def error_metrics(pairs: Sequence[tuple[float, float]]) -> ErrorMetrics:
    """MAE, RMSE y WAPE (Σ|error| / Σ real). MAPE no se usa: hay meses con demanda 0."""
    if not pairs:
        raise ValueError("No hay pares para evaluar.")
    errors = [real - estimate for real, estimate in pairs]
    real_total = sum(real for real, _ in pairs)
    absolute = sum(abs(error) for error in errors)
    return ErrorMetrics(
        n=len(pairs),
        mae=absolute / len(pairs),
        rmse=math.sqrt(sum(error * error for error in errors) / len(pairs)),
        wape=absolute / real_total if real_total > 0 else None,
        real_total=real_total,
        estimado_total=sum(estimate for _, estimate in pairs),
    )


def holdout_pairs(
    history: Sequence[MonthlyPoint], method: str, window: int | None, holdout: int
) -> list[tuple[float, float]] | None:
    """Pares (real, estimado) de los ``holdout`` últimos meses reservados.

    La estimación usa solo los meses anteriores al conjunto reservado (origen fijo):
    nunca ve datos del periodo que evalúa. Devuelve ``None`` si el historial de
    entrenamiento no alcanza para la ventana.
    """
    if holdout < 1 or len(history) <= holdout:
        return None
    train, test = history[:-holdout], history[-holdout:]
    if len(train) < window_for(method, window):
        return None
    rate = daily_rate(train, method, window)
    return [(point.units, rate * point.days) for point in test]
