"""Motor de reglas de negocio (H21).

Una regla es una función pura sobre datos ya leídos por los selectores de
dominio: recibe un :class:`RuleContext` (fecha de referencia y filtros) y
devuelve :class:`Finding` (hallazgos). El motor no conoce ninguna tabla, así que
lo reutilizan igual la API, los servicios y las herramientas del agente.

Los hallazgos son **cálculos** sobre datos históricos y sirven de apoyo: no
modifican existencias, lotes ni órdenes.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import date
from typing import Any

logger = logging.getLogger(__name__)

SEVERITY_ORDER = {"critica": 0, "alta": 1, "media": 2, "baja": 3}


@dataclass(frozen=True)
class RuleContext:
    """Fecha de referencia y filtros opcionales de una evaluación."""

    as_of: date
    product_id: int | None = None
    location_id: int | None = None


@dataclass(frozen=True)
class Finding:
    """Situación anómala detectada por una regla."""

    regla: str
    severidad: str
    entidad: str
    entidad_id: str
    mensaje: str
    product_id: int | None = None
    location_id: int | None = None
    datos: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Rule:
    """Definición documentada de una regla."""

    codigo: str
    nombre: str
    descripcion: str
    criterio_severidad: str
    entidad: str
    # Si la regla puede acotarse por ubicación (las de AdventureWorks por producto no).
    filtra_ubicacion: bool
    evaluar: Callable[[RuleContext], Iterable[Finding]]


@dataclass(frozen=True)
class RuleOutcome:
    """Resultado de una regla: sus hallazgos o el error que impidió evaluarla."""

    regla: Rule
    hallazgos: list[Finding]
    error: str | None = None


@dataclass(frozen=True)
class Evaluation:
    contexto: RuleContext
    resultados: list[RuleOutcome]

    @property
    def hallazgos(self) -> list[Finding]:
        """Hallazgos de todas las reglas, de más a menos grave y en orden estable."""
        findings = [f for outcome in self.resultados for f in outcome.hallazgos]
        return sorted(
            findings,
            key=lambda f: (SEVERITY_ORDER.get(f.severidad, 99), f.regla, f.entidad_id),
        )


class UnknownRule(ValueError):
    """Se pidió evaluar una regla que no existe."""


class RuleEngine:
    """Registro de reglas y evaluación tolerante a fallos por regla."""

    def __init__(self, rules: Sequence[Rule]) -> None:
        codes = [rule.codigo for rule in rules]
        if len(codes) != len(set(codes)):
            raise ValueError("Los códigos de regla deben ser únicos.")
        self._rules = {rule.codigo: rule for rule in rules}

    @property
    def rules(self) -> list[Rule]:
        return list(self._rules.values())

    def get(self, codigo: str) -> Rule:
        try:
            return self._rules[codigo]
        except KeyError as exc:
            raise UnknownRule(codigo) from exc

    def evaluate(self, context: RuleContext, codes: Iterable[str] | None = None) -> Evaluation:
        """Evalúa las reglas pedidas (todas por defecto).

        Un fallo en una regla no impide evaluar las demás: queda como ``error``
        sin detalles internos y se registra en el log.
        """
        selected = self.rules if codes is None else [self.get(code) for code in codes]
        outcomes = []
        for rule in selected:
            started = time.perf_counter()
            try:
                findings = list(rule.evaluar(context))
            except Exception as exc:  # noqa: BLE001 - el detalle va al log, no al usuario
                logger.error(
                    "Fallo de la regla %s (%s) tras %.0f ms.",
                    rule.codigo,
                    type(exc).__name__,
                    (time.perf_counter() - started) * 1000,
                )
                outcomes.append(RuleOutcome(rule, [], error="No fue posible evaluar la regla."))
                continue
            logger.info(
                "Regla %s: %s hallazgos en %.0f ms.",
                rule.codigo,
                len(findings),
                (time.perf_counter() - started) * 1000,
            )
            outcomes.append(RuleOutcome(rule, findings))
        return Evaluation(context, outcomes)
