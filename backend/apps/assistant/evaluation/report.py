"""Reportes en Markdown de una evaluación o de la comparación entre proveedores."""

from __future__ import annotations

from typing import Any

from .runner import METRICS

_CHECKS = (
    ("seleccion", "herramienta"),
    ("argumentos", "argumentos"),
    ("fundamentada", "fundamentación"),
    ("abstencion", "abstención"),
    ("valores", "valores"),
)


def _percent(rate: float | None) -> str:
    return "n/a" if rate is None else f"{rate * 100:.1f} %"


def _goal(metric: dict[str, Any]) -> str:
    if metric["cumple"] is None:
        return "n/a"
    return "sí" if metric["cumple"] else "no"


def _label(run: dict[str, Any]) -> str:
    return f"{run['proveedor']} · {run['modelo']}"


def _failures(case: dict[str, Any]) -> str:
    score = case["puntuacion"]
    problems = [label for key, label in _CHECKS if score.get(key) is False]
    if case.get("error"):
        problems.insert(0, f"error del agente ({case['error']})")
    if score.get("cifras_sin_respaldo"):
        problems.append("cifras sin respaldo: " + ", ".join(score["cifras_sin_respaldo"]))
    if score.get("valores_faltantes"):
        problems.append("faltan: " + ", ".join(score["valores_faltantes"]))
    return "; ".join(problems)


def _retried_note(run: dict[str, Any]) -> list[str]:
    retried = run.get("repetidos") or []
    if not retried:
        return []
    return [
        "",
        "Casos repetidos tras un fallo de infraestructura (conexión, cuota o proceso de "
        "inferencia caído): " + ", ".join(retried) + ".",
    ]


def _rescored_note(run: dict[str, Any]) -> list[str]:
    if not run.get("repuntuado"):
        return []
    return [
        "",
        "Puntuación recalculada sin volver a llamar al modelo: sin el razonamiento que el "
        "modelo dejó dentro de la respuesta y con las consultas de herramientas repetidas.",
    ]


def render_summary(run: dict[str, Any]) -> str:
    """Resumen de una evaluación guardada con ``EvaluationRun.to_dict``."""
    summary = run["metricas"]["resumen"]
    lines = [
        f"## Evaluación del agente · {_label(run)}",
        "",
        f"Dataset v{run['dataset']['version']} · {summary['casos']} casos · inicio {run['inicio']}",
        "",
        "| Métrica | Aciertos | Tasa | Meta | Cumple |",
        "|---|---|---|---|---|",
    ]
    for key, _, goal in METRICS:
        metric = run["metricas"][key]
        lines.append(
            f"| {metric['nombre']} | {metric['aciertos']}/{metric['aplicables']} | "
            f"{_percent(metric['tasa'])} | ≥ {goal * 100:.0f} % | {_goal(metric)} |"
        )
    lines += [
        "",
        f"Casos correctos en todas sus métricas: {summary['casos_correctos']}/{summary['casos']}. "
        f"Errores del agente: {summary['errores_agente']}. Llamadas a herramientas: "
        f"{summary['llamadas']} ({summary['llamadas_rechazadas']} rechazadas por validación). "
        f"Latencia media {summary['latencia_media_ms']} ms, p95 {summary['latencia_p95_ms']} ms.",
        *_retried_note(run),
        *_rescored_note(run),
        "",
        "| Categoría | Correctos | Selección |",
        "|---|---|---|",
    ]
    for category, counts in run["por_categoria"].items():
        lines.append(
            f"| {category} | {counts['correctos']}/{counts['casos']} | "
            f"{counts['seleccion']}/{counts['casos']} |"
        )
    failed = [case for case in run["casos"] if not case["puntuacion"]["correcto"]]
    if failed:
        lines += ["", "Casos con fallos:", ""]
        lines += [f"- **{case['id']}**: {_failures(case)}" for case in failed]
    return "\n".join(lines) + "\n"


def render_comparison(runs: list[dict[str, Any]]) -> str:
    """Tabla comparativa de varias evaluaciones del mismo dataset."""
    versions = {run["dataset"]["version"] for run in runs}
    headers = [_label(run) for run in runs]
    lines = ["## Comparación de proveedores", ""]
    if len(versions) > 1:
        lines += [
            f"> Atención: las evaluaciones usan versiones distintas del dataset {versions}.",
            "",
        ]
    lines += [
        "| Métrica | Meta | " + " | ".join(headers) + " |",
        "|---|---|" + "---|" * len(runs),
    ]
    for key, label, goal in METRICS:
        cells = []
        for run in runs:
            metric = run["metricas"][key]
            mark = {True: " ✓", False: " ✗", None: ""}[metric["cumple"]]
            cells.append(f"{_percent(metric['tasa'])}{mark}")
        lines.append(f"| {label} | ≥ {goal * 100:.0f} % | " + " | ".join(cells) + " |")
    rows = (
        ("Casos correctos", lambda s: f"{s['casos_correctos']}/{s['casos']}"),
        ("Errores del agente", lambda s: str(s["errores_agente"])),
        ("Llamadas (rechazadas)", lambda s: f"{s['llamadas']} ({s['llamadas_rechazadas']})"),
        ("Latencia media / p95", lambda s: f"{s['latencia_media_ms']} / {s['latencia_p95_ms']} ms"),
    )
    for label, render in rows:
        cells = [render(run["metricas"]["resumen"]) for run in runs]
        lines.append(f"| {label} | — | " + " | ".join(cells) + " |")

    by_id = [{case["id"]: case for case in run["casos"]} for run in runs]
    # Orden del dataset: el de la primera evaluación que incluye cada caso.
    ids = list(dict.fromkeys(case["id"] for run in runs for case in run["casos"]))
    differing = [
        case_id
        for case_id in ids
        if len({cases.get(case_id, {}).get("puntuacion", {}).get("correcto") for cases in by_id})
        > 1
    ]
    if differing:
        lines += ["", "Casos con resultado distinto entre proveedores:", ""]
        for case_id in differing:
            verdicts = []
            for header, cases in zip(headers, by_id, strict=True):
                case = cases.get(case_id)
                if case is None:
                    verdicts.append(f"{header}: no evaluado")
                elif case["puntuacion"]["correcto"]:
                    verdicts.append(f"{header}: correcto")
                else:
                    verdicts.append(f"{header}: {_failures(case)}")
            lines.append(f"- **{case_id}**: " + " · ".join(verdicts))
    return "\n".join(lines) + "\n"
