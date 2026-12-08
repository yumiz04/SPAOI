"""Servicios de razonamiento: reglas de negocio (H21) e intención bayesiana (H22).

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
from apps.reasoning.intent import trained_classifier
from apps.reasoning.rules import RULES

ENGINE = RuleEngine(RULES)

__all__ = [
    "ENGINE",
    "IntentHint",
    "RuleReport",
    "UnknownRule",
    "classify_intent",
    "evaluate_rules",
    "list_rules",
    "routing_hint",
]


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


# --- Clasificador bayesiano de intención (H22) -------------------------------------

# Probabilidad mínima para pasar la intención al agente como pista.
INTENT_HINT_MIN_PROBABILITY = 0.6

# Herramientas que suelen responder cada intención (sugerencia, no restricción).
INTENT_TOOLS: dict[str, tuple[str, ...]] = {
    "existencias": (
        "buscar_productos",
        "consultar_existencias",
        "consultar_movimientos",
        "consultar_lotes",
    ),
    "ventas": ("buscar_productos", "consultar_ventas", "consultar_pronostico"),
    "compras": ("consultar_ordenes_compra", "consultar_proveedores"),
    "riesgo": ("evaluar_riesgo_desabasto", "evaluar_reglas_negocio", "consultar_lotes"),
    "documental": ("buscar_politicas_inventario",),
}


@dataclass(frozen=True)
class IntentHint:
    """Intención probable de una consulta según Naive Bayes."""

    intencion: str
    probabilidad: float
    probabilidades: dict[str, float]
    confiable: bool
    herramientas_sugeridas: tuple[str, ...]


def classify_intent(text: str) -> IntentHint:
    """Clasifica la intención; ``confiable`` si supera el umbral de la pista."""
    prediction = trained_classifier().predict(text)
    confiable = prediction.probabilidad >= INTENT_HINT_MIN_PROBABILITY
    return IntentHint(
        intencion=prediction.intencion,
        probabilidad=round(prediction.probabilidad, 4),
        probabilidades={k: round(v, 4) for k, v in prediction.probabilidades.items()},
        confiable=confiable,
        herramientas_sugeridas=INTENT_TOOLS[prediction.intencion] if confiable else (),
    )


def routing_hint(text: str) -> str | None:
    """Texto de la pista para el prompt del agente, o ``None`` si no es confiable."""
    hint = classify_intent(text)
    if not hint.confiable:
        return None
    tools = ", ".join(hint.herramientas_sugeridas)
    return (
        "Pista de enrutamiento (clasificador Naive Bayes, no es un dato): la consulta "
        f"parece de intención «{hint.intencion}» con probabilidad {hint.probabilidad:.2f}. "
        f"Herramientas que suelen responderla: {tools}. Es solo una sugerencia: si la "
        "consulta pide otra cosa, ignórala, y obtén siempre los datos con las herramientas."
    )
