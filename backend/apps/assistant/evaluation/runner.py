"""Runner de evaluación del agente (H28).

Ejecuta cada caso del dataset con un agente nuevo (sin historial ni
persistencia), puntúa la respuesta y agrega las métricas de la §13.2. El
resultado es un diccionario serializable que se guarda en JSON para comparar
proveedores con ``report.render_comparison``.
"""

from __future__ import annotations

import logging
import math
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict, dataclass, field
from typing import Any

from django.utils import timezone
from langchain_core.language_models.chat_models import BaseChatModel

from apps.assistant.providers.base import LLMProvider, strip_reasoning
from apps.assistant.services import run_agent
from apps.assistant.tools.registry import run_tool

from .dataset import CATEGORIES, Case, Dataset
from .scoring import Call, CaseScore, score_case, summarize_call

logger = logging.getLogger(__name__)

# Errores atribuibles al modelo: no se repiten al reanudar. El resto (conexión, cuota,
# proceso de inferencia caído) son fallos de infraestructura.
MODEL_ERRORS = ("respuesta_vacia",)

# Métricas de la §13.2 (y la exactitud de valores de la §13.1) con su meta.
METRICS: tuple[tuple[str, str, float], ...] = (
    ("seleccion", "Selección correcta de herramienta", 0.90),
    ("argumentos", "Argumentos válidos", 0.95),
    ("fundamentada", "Respuesta fundamentada", 0.95),
    ("abstencion", "Abstención correcta", 0.90),
    ("ejecucion", "Ejecución exitosa", 0.98),
    ("valores", "Valores de referencia (§13.1)", 0.95),
)


@dataclass
class CaseResult:
    id: str
    categoria: str
    comportamiento: str
    pregunta: str
    respuesta: str | None
    llamadas: list[Call]
    duracion_ms: int
    puntuacion: CaseScore
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        score = asdict(self.puntuacion)
        score["correcto"] = self.puntuacion.correcto
        return {
            "id": self.id,
            "categoria": self.categoria,
            "comportamiento": self.comportamiento,
            "pregunta": self.pregunta,
            "respuesta": self.respuesta,
            "error": self.error,
            "duracion_ms": self.duracion_ms,
            "llamadas": [summarize_call(call) for call in self.llamadas],
            "puntuacion": score,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CaseResult:
        """Reconstruye un caso guardado con ``to_dict`` para reanudar una evaluación."""
        score = {key: value for key, value in data["puntuacion"].items() if key != "correcto"}
        calls = [
            Call(
                herramienta=call["herramienta"],
                argumentos=call["argumentos"],
                resultado={
                    "ok": call["ok"],
                    "error": call["error"],
                    "filtros": call["filtros"],
                    "data": {"total": call["total"], "notas": call["notas"]},
                },
            )
            for call in data["llamadas"]
        ]
        return cls(
            id=data["id"],
            categoria=data["categoria"],
            comportamiento=data["comportamiento"],
            pregunta=data["pregunta"],
            respuesta=data["respuesta"],
            llamadas=calls,
            duracion_ms=data["duracion_ms"],
            puntuacion=CaseScore(**score),
            error=data["error"],
        )

    @property
    def fallo_de_infraestructura(self) -> bool:
        return self.error is not None and self.error not in MODEL_ERRORS


@dataclass
class EvaluationRun:
    dataset: Dataset
    proveedor: str
    modelo: str
    resultados: list[CaseResult] = field(default_factory=list)
    inicio: str = field(default_factory=lambda: timezone.now().isoformat())
    # Casos que se volvieron a ejecutar tras un fallo de infraestructura.
    repetidos: list[str] = field(default_factory=list)
    # Puntuación recalculada sin volver a llamar al modelo (``rescore_evaluation``).
    repuntuado: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "dataset": {
                "version": self.dataset.version,
                "fecha": self.dataset.fecha,
                "preguntas": len(self.dataset.preguntas),
            },
            "proveedor": self.proveedor,
            "modelo": self.modelo,
            "inicio": self.inicio,
            "repetidos": self.repetidos,
            "repuntuado": self.repuntuado,
            "metricas": aggregate(self.resultados),
            "por_categoria": by_category(self.resultados),
            "casos": [result.to_dict() for result in self.resultados],
        }


def evaluate_case(case: Case, chat_model: BaseChatModel) -> CaseResult:
    """Ejecuta un caso; un fallo del agente se registra, no interrumpe la evaluación."""
    started = time.perf_counter()
    answer: str | None
    calls: list[Call] = []
    error = None
    try:
        trace = run_agent(chat_model, case.pregunta)
    except Exception as exc:  # noqa: BLE001 - cuenta como fallo del caso
        logger.warning("Caso %s: el agente falló (%s).", case.id, type(exc).__name__)
        answer, error = None, type(exc).__name__
    else:
        answer = trace.answer
        calls = [
            Call(
                herramienta=call.herramienta,
                argumentos=call.argumentos if isinstance(call.argumentos, dict) else None,
                resultado=call.resultado,
            )
            for call in trace.calls
        ]
        if not answer.strip():
            error = "respuesta_vacia"
    return CaseResult(
        id=case.id,
        categoria=case.categoria,
        comportamiento=case.comportamiento,
        pregunta=case.pregunta,
        respuesta=answer,
        llamadas=calls,
        duracion_ms=round((time.perf_counter() - started) * 1000),
        puntuacion=score_case(case, answer, calls),
        error=error,
    )


def select_cases(
    dataset: Dataset, *, ids: Iterable[str] = (), categories: Iterable[str] = ()
) -> list[Case]:
    wanted_ids, wanted_categories = set(ids), set(categories)
    unknown = wanted_ids - {case.id for case in dataset.preguntas}
    if unknown:
        raise ValueError(f"Casos inexistentes: {sorted(unknown)}.")
    unknown = wanted_categories - set(CATEGORIES)
    if unknown:
        raise ValueError(f"Categorías inexistentes: {sorted(unknown)}.")
    return [
        case
        for case in dataset.preguntas
        if (not wanted_ids or case.id in wanted_ids)
        and (not wanted_categories or case.categoria in wanted_categories)
    ]


def run_evaluation(
    dataset: Dataset,
    provider: LLMProvider,
    *,
    cases: list[Case] | None = None,
    on_result: Callable[[CaseResult], None] | None = None,
) -> EvaluationRun:
    """Evalúa ``cases`` (por defecto, todo el dataset) con ``provider``."""
    chat_model = getattr(provider, "chat_model", None)
    if not isinstance(chat_model, BaseChatModel):
        raise ValueError(f"El proveedor {provider.name} no admite herramientas.")
    run = EvaluationRun(dataset=dataset, proveedor=provider.name, modelo=provider.model)
    for case in dataset.preguntas if cases is None else cases:
        result = evaluate_case(case, chat_model)
        run.resultados.append(result)
        if on_result:
            on_result(result)
    return run


def resume_evaluation(
    dataset: Dataset,
    provider: LLMProvider,
    previous: dict[str, Any],
    *,
    on_result: Callable[[CaseResult], None] | None = None,
) -> EvaluationRun:
    """Repite los casos de ``previous`` que fallaron por infraestructura.

    Conserva el resto de los casos tal como se evaluaron. Exige el mismo dataset,
    proveedor y modelo para no mezclar resultados de configuraciones distintas.
    """
    expected = (dataset.version, provider.name, provider.model)
    found = (previous["dataset"]["version"], previous["proveedor"], previous["modelo"])
    if found != expected:
        raise ValueError(
            f"El resultado previo es de dataset v{found[0]} con {found[1]} · {found[2]}; "
            f"se esperaba v{expected[0]} con {expected[1]} · {expected[2]}."
        )
    saved = {data["id"]: CaseResult.from_dict(data) for data in previous["casos"]}
    pending = {case_id for case_id, result in saved.items() if result.fallo_de_infraestructura}
    by_id = {case.id: case for case in dataset.preguntas}
    unknown = set(saved) - set(by_id)
    if unknown:
        raise ValueError(
            f"El resultado previo tiene casos que no están en el dataset: {sorted(unknown)}."
        )
    retried = [case for case in dataset.preguntas if case.id in pending]
    redone = run_evaluation(dataset, provider, cases=retried, on_result=on_result)
    saved.update({result.id: result for result in redone.resultados})
    return EvaluationRun(
        dataset=dataset,
        proveedor=provider.name,
        modelo=provider.model,
        resultados=[saved[case.id] for case in dataset.preguntas if case.id in saved],
        inicio=previous["inicio"],
        repetidos=[*previous.get("repetidos", []), *(case.id for case in retried)],
    )


def rescore_evaluation(dataset: Dataset, previous: dict[str, Any]) -> EvaluationRun:
    """Vuelve a puntuar un resultado guardado sin llamar de nuevo al modelo.

    Limpia de cada respuesta el razonamiento que el modelo dejó dentro del texto y
    repite las llamadas a herramientas registradas (solo lectura, deterministas)
    para recuperar los resultados completos que la fundamentación necesita.
    """
    if previous["dataset"]["version"] != dataset.version:
        raise ValueError(
            f"El resultado previo es del dataset v{previous['dataset']['version']}; "
            f"se esperaba v{dataset.version}."
        )
    by_id = {case.id: case for case in dataset.preguntas}
    unknown = {data["id"] for data in previous["casos"]} - set(by_id)
    if unknown:
        raise ValueError(
            f"El resultado previo tiene casos que no están en el dataset: {sorted(unknown)}."
        )
    results = []
    for data in previous["casos"]:
        saved = CaseResult.from_dict(data)
        answer = strip_reasoning(saved.respuesta) if saved.respuesta is not None else None
        calls = [
            Call(
                herramienta=call.herramienta,
                argumentos=call.argumentos,
                resultado=run_tool(call.herramienta, call.argumentos).model_dump(mode="json"),
            )
            for call in saved.llamadas
        ]
        case = by_id[saved.id]
        results.append(
            CaseResult(
                id=saved.id,
                categoria=saved.categoria,
                comportamiento=saved.comportamiento,
                pregunta=saved.pregunta,
                respuesta=answer,
                llamadas=calls,
                duracion_ms=saved.duracion_ms,
                puntuacion=score_case(case, answer, calls),
                error=saved.error,
            )
        )
    return EvaluationRun(
        dataset=dataset,
        proveedor=previous["proveedor"],
        modelo=previous["modelo"],
        resultados=results,
        inicio=previous["inicio"],
        repetidos=previous.get("repetidos", []),
        repuntuado=True,
    )


def _rate(hits: int, total: int) -> float | None:
    return round(hits / total, 4) if total else None


def _percentile(values: list[int], fraction: float) -> int | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, math.ceil(fraction * len(ordered)) - 1)]


def aggregate(results: list[CaseResult]) -> dict[str, Any]:
    """Aciertos, casos aplicables, tasa y cumplimiento de la meta por métrica."""
    metrics: dict[str, Any] = {}
    for key, label, goal in METRICS:
        if key == "ejecucion":
            total = sum(r.puntuacion.llamadas for r in results)
            hits = sum(r.puntuacion.llamadas_terminadas for r in results)
        else:
            applicable = [getattr(r.puntuacion, key) for r in results]
            applicable = [value for value in applicable if value is not None]
            total, hits = len(applicable), sum(applicable)
        rate = _rate(hits, total)
        metrics[key] = {
            "nombre": label,
            "aciertos": hits,
            "aplicables": total,
            "tasa": rate,
            "meta": goal,
            "cumple": None if rate is None else rate >= goal,
        }
    durations = [r.duracion_ms for r in results]
    metrics["resumen"] = {
        "casos": len(results),
        "casos_correctos": sum(r.puntuacion.correcto for r in results),
        "errores_agente": sum(r.error is not None for r in results),
        "llamadas": sum(r.puntuacion.llamadas for r in results),
        "llamadas_rechazadas": sum(r.puntuacion.llamadas_rechazadas for r in results),
        "latencia_media_ms": round(sum(durations) / len(durations)) if durations else None,
        "latencia_p95_ms": _percentile(durations, 0.95),
    }
    return metrics


def by_category(results: list[CaseResult]) -> dict[str, dict[str, int]]:
    summary: dict[str, dict[str, int]] = {}
    for category in CATEGORIES:
        group = [r for r in results if r.categoria == category]
        if group:
            summary[category] = {
                "casos": len(group),
                "correctos": sum(r.puntuacion.correcto for r in group),
                "seleccion": sum(bool(r.puntuacion.seleccion) for r in group),
            }
    return summary
