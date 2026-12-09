"""Resúmenes de auditoría de las llamadas a herramientas (H18).

``app_evento_agente`` guarda qué pidió el modelo y qué obtuvo, pero no las
filas devueltas: sólo conteos, estado y error. Los argumentos se copian con
límites de tamaño y se ocultan las claves que parezcan secretos, aunque las
herramientas actuales no reciben ninguno.
"""

from __future__ import annotations

import re
from typing import Any

REDACTED = "[oculto]"
MAX_TEXT = 200
MAX_ITEMS = 20
MAX_DEPTH = 3

_SECRET_KEY = re.compile(
    r"pass(word)?|secret|token|api[_-]?key|clave|credencial|authorization|cookie|session",
    re.IGNORECASE,
)

# Campos de ``ToolResult.data`` que se conservan; ``resultados`` nunca.
RESULT_COUNT_FIELDS = ("total", "mostrados", "truncado")


def _shorten(text: str) -> str:
    return text if len(text) <= MAX_TEXT else f"{text[: MAX_TEXT - 1]}…"


def _sanitize(value: Any, depth: int = 0) -> Any:
    if isinstance(value, str):
        return _shorten(value)
    if value is None or isinstance(value, bool | int | float):
        return value
    if depth >= MAX_DEPTH:
        return "…"
    if isinstance(value, dict):
        clean: dict[str, Any] = {}
        for index, (key, item) in enumerate(value.items()):
            if index >= MAX_ITEMS:
                clean["…"] = f"{len(value) - MAX_ITEMS} claves más"
                break
            name = _shorten(str(key))
            clean[name] = REDACTED if _SECRET_KEY.search(name) else _sanitize(item, depth + 1)
        return clean
    if isinstance(value, list | tuple):
        items = [_sanitize(item, depth + 1) for item in list(value)[:MAX_ITEMS]]
        if len(value) > MAX_ITEMS:
            items.append(f"{len(value) - MAX_ITEMS} elementos más")
        return items
    return _shorten(str(value))


def bounded(value: Any) -> Any:
    """Copia acotada (textos, claves y elementos) y sin claves que parezcan secretos."""
    return _sanitize(value)


def summarize_arguments(arguments: Any) -> dict[str, Any]:
    """Argumentos tal como los pidió el modelo, acotados y sin secretos."""
    if not isinstance(arguments, dict):
        return {} if arguments is None else {"valor": _sanitize(arguments)}
    return _sanitize(arguments)


def summarize_result(result: dict[str, Any]) -> dict[str, Any]:
    """Estado, conteos y error del resultado; nunca las filas."""
    summary: dict[str, Any] = {"ok": bool(result.get("ok"))}
    data = result.get("data")
    if isinstance(data, dict):
        for name in RESULT_COUNT_FIELDS:
            if name in data:
                summary[name] = _sanitize(data[name])
    error = result.get("error")
    if error:
        summary["error"] = _sanitize(str(error))
    return summary
