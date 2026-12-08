"""Servicio de evaluación de reglas de negocio (H21).

Punto de entrada único para la API y para las herramientas del agente: fija la
fecha de referencia, decide qué reglas aplican a los filtros y resume los
resultados. No escribe en ninguna tabla.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date

from django.utils import timezone

from apps.reasoning.engine import Evaluation, Finding, Rule, RuleContext, RuleEngine, UnknownRule
from apps.reasoning.rules import RULES

ENGINE = RuleEngine(RULES)

__all__ = ["ENGINE", "RuleReport", "UnknownRule", "evaluate_rules", "list_rules"]


@dataclass(frozen=True)
class RuleReport:
    """Hallazgos filtrados más el resumen por regla de una evaluación."""

    fecha_referencia: date
    hallazgos: list[Finding]
    resumen: list[dict]
    notas: list[str] = field(default_factory=list)


def list_rules() -> list[Rule]:
    return ENGINE.rules


def evaluate_rules(
    *,
    reglas: Sequence[str] | None = None,
    fecha_referencia: date | None = None,
    product_id: int | None = None,
    location_id: int | None = None,
    severidad: str | None = None,
) -> RuleReport:
    """Evalúa las reglas pedidas (todas por defecto) y filtra por severidad.

    Con ``location_id`` solo se evalúan las reglas que pueden acotarse por
    ubicación; las demás se omiten y se explica en ``notas`` en lugar de
    devolver hallazgos que no corresponden al filtro.

    Lanza :class:`UnknownRule` si algún código no existe.
    """
    as_of = fecha_referencia or timezone.localdate()
    selected = [ENGINE.get(code) for code in reglas] if reglas else ENGINE.rules
    notas: list[str] = []
    if location_id is not None:
        omitted = [rule for rule in selected if not rule.filtra_ubicacion]
        if omitted:
            names = ", ".join(rule.codigo for rule in omitted)
            notas.append(f"Reglas omitidas porque no se pueden acotar por ubicación: {names}.")
        selected = [rule for rule in selected if rule.filtra_ubicacion]

    evaluation: Evaluation = ENGINE.evaluate(
        RuleContext(as_of=as_of, product_id=product_id, location_id=location_id),
        [rule.codigo for rule in selected],
    )

    findings = evaluation.hallazgos
    if severidad:
        findings = [finding for finding in findings if finding.severidad == severidad]

    resumen = []
    for outcome in evaluation.resultados:
        rule_findings = [f for f in outcome.hallazgos if not severidad or f.severidad == severidad]
        resumen.append(
            {
                "regla": outcome.regla.codigo,
                "nombre": outcome.regla.nombre,
                "hallazgos": len(rule_findings),
                "error": outcome.error,
            }
        )
        if outcome.error:
            notas.append(f"La regla {outcome.regla.codigo} no pudo evaluarse.")
    return RuleReport(as_of, findings, resumen, notas)
