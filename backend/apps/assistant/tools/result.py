"""Resultado estructurado común a todas las herramientas del agente.

Toda herramienta devuelve ``{ok, data, filtros, fuente, error}`` (AGENTS.md):

- ``ok``: si la consulta se pudo hacer. Una consulta sin resultados es ``ok``.
- ``data``: ``total``, ``mostrados``, ``truncado``, ``resultados`` y ``notas`` que
  explican qué valores son dato histórico y cuáles son cálculo.
- ``filtros``: los argumentos ya validados con los que se consultó.
- ``fuente``: tablas de origen, para que el agente las cite.
- ``error``: mensaje para el usuario, sin trazas ni detalles internos.
"""

from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel, Field


class ToolResult(BaseModel):
    ok: bool
    data: dict[str, Any] | None = None
    filtros: dict[str, Any] = Field(default_factory=dict)
    fuente: str
    error: str | None = None

    def to_json(self) -> str:
        """Texto que recibe el LLM como resultado de la herramienta."""
        return json.dumps(self.model_dump(mode="json"), ensure_ascii=False)


def page(
    rows: list[dict[str, Any]],
    *,
    total: int,
    notas: list[str] | None = None,
    **extra: Any,
) -> dict[str, Any]:
    """Bloque ``data`` con el recorte aplicado y su explicación."""
    data: dict[str, Any] = {
        "total": total,
        "mostrados": len(rows),
        "truncado": total > len(rows),
        "resultados": rows,
        "notas": list(notas or []),
    }
    if total == 0:
        data["notas"].append("La consulta no devolvió resultados: dilo explícitamente.")
    elif total > len(rows):
        data["notas"].append(
            f"Se muestran {len(rows)} de {total} resultados; indica que la lista está recortada."
        )
    data.update(extra)
    return data
