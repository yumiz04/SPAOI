"""Utilidades compartidas para consultas acotadas por periodo.

La API nunca acepta un rango de fechas abierto: los endpoints que lo usan
declaran ``date_from`` y ``date_to`` inclusivos y un máximo de
``MAX_PERIOD_DAYS`` días naturales. AdventureWorks guarda ``timestamp without
time zone`` en UTC, por eso los límites se construyen con zona ``UTC``.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, time, timedelta

from rest_framework import serializers

# Un año cubre todo el rango útil del dump histórico (2011-05-31 → 2014-09-22).
MAX_PERIOD_DAYS = 366


def period_bounds(date_from: date, date_to: date) -> tuple[datetime, datetime]:
    """Devuelve los límites ``[inicio, fin)`` de un periodo inclusivo.

    ``date_to`` se trata como día completo: el límite superior es el inicio del
    día siguiente y se compara de forma exclusiva.
    """
    start = datetime.combine(date_from, time.min, tzinfo=UTC)
    end = datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=UTC)
    return start, end


def period_length(date_from: date, date_to: date) -> int:
    """Número de días naturales del periodo, contando ambos extremos."""
    return (date_to - date_from).days + 1


def validate_period(attrs: dict) -> dict:
    """Valida que el periodo no esté invertido ni supere el máximo.

    Pensado para el método ``validate`` de un serializer con los campos
    obligatorios ``date_from`` y ``date_to``.
    """
    date_from = attrs["date_from"]
    date_to = attrs["date_to"]
    if date_from > date_to:
        raise serializers.ValidationError(
            {"date_to": ["La fecha final no puede ser anterior a la inicial."]}
        )
    if period_length(date_from, date_to) > MAX_PERIOD_DAYS:
        raise serializers.ValidationError(
            {"date_to": [f"El periodo máximo es de {MAX_PERIOD_DAYS} días."]}
        )
    return attrs
