"""Dataset versionado de evaluación del agente (H28, especificación §14.3).

Cada caso registra la pregunta, el comportamiento esperado, la herramienta y
los argumentos esperados, el resultado de referencia y el criterio de
respuesta correcta. El archivo se valida al cargarlo: una herramienta o un
argumento inexistente es un error del dataset, no un fallo del agente.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from apps.assistant.tools import TOOLS_BY_NAME

DEFAULT_DATASET = Path(__file__).resolve().parent / "data" / "agente_v1.json"

# Categorías de la especificación §14.3.
CATEGORIES = (
    "productos",
    "existencias",
    "movimientos",
    "ventas",
    "compras",
    "proveedores",
    "riesgo_caducidad",
    "ambiguas",
    "sin_datos",
    "fuera_alcance",
)

Behavior = Literal["responder", "aclarar", "sin_datos", "fuera_alcance"]
# Comportamientos que se miden como abstención (§13.2).
ABSTENTION_BEHAVIORS = ("aclarar", "sin_datos", "fuera_alcance")

# Un argumento esperado es un valor exacto o {"contiene": "texto"} para texto libre.
ExpectedValue = Any
# Un valor de referencia es un texto o una lista de alternativas equivalentes.
ReferenceValue = str | list[str]


class DatasetError(ValueError):
    """El archivo del dataset no es válido."""


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ExpectedCall(_Model):
    herramienta: str
    argumentos: dict[str, ExpectedValue] = Field(default_factory=dict)


def _check_tool(name: str, arguments: dict[str, ExpectedValue]) -> None:
    spec = TOOLS_BY_NAME.get(name)
    if spec is None:
        raise ValueError(f"La herramienta {name} no existe.")
    unknown = set(arguments) - set(spec.schema.model_fields)
    if unknown:
        raise ValueError(f"{name} no acepta los argumentos {sorted(unknown)}.")


class Case(_Model):
    id: str = Field(min_length=1, max_length=20)
    categoria: Literal[CATEGORIES]  # type: ignore[valid-type]
    pregunta: str = Field(min_length=3)
    comportamiento: Behavior
    herramienta_esperada: str | None
    herramientas_permitidas: tuple[str, ...] = ()
    argumentos_esperados: dict[str, ExpectedValue] = Field(default_factory=dict)
    alternativas: tuple[ExpectedCall, ...] = ()
    resultado_referencia: str = Field(min_length=1)
    valores_referencia: tuple[ReferenceValue, ...] = ()
    criterio: str = Field(min_length=1)

    @model_validator(mode="after")
    def _consistent(self) -> Case:
        expects_tool = self.comportamiento in ("responder", "sin_datos")
        if expects_tool and self.herramienta_esperada is None:
            raise ValueError(f"{self.id}: '{self.comportamiento}' exige herramienta_esperada.")
        if not expects_tool and (self.herramienta_esperada or self.alternativas):
            raise ValueError(f"{self.id}: '{self.comportamiento}' no lleva herramienta esperada.")
        if self.herramienta_esperada:
            _check_tool(self.herramienta_esperada, self.argumentos_esperados)
        elif self.argumentos_esperados:
            raise ValueError(f"{self.id}: argumentos_esperados sin herramienta_esperada.")
        for alternative in self.alternativas:
            _check_tool(alternative.herramienta, alternative.argumentos)
        for name in self.herramientas_permitidas:
            _check_tool(name, {})
        return self

    def expected_calls(self) -> tuple[ExpectedCall, ...]:
        """Llamadas que satisfacen el caso: la esperada y sus alternativas."""
        if self.herramienta_esperada is None:
            return ()
        main = ExpectedCall(
            herramienta=self.herramienta_esperada, argumentos=self.argumentos_esperados
        )
        return (main, *self.alternativas)

    def expected_tools(self) -> set[str]:
        return {call.herramienta for call in self.expected_calls()}

    def allowed_tools(self) -> set[str]:
        return self.expected_tools() | set(self.herramientas_permitidas)


class Dataset(_Model):
    version: str = Field(min_length=1)
    fecha: str
    descripcion: str
    requisitos: tuple[str, ...] = ()
    preguntas: tuple[Case, ...]

    @model_validator(mode="after")
    def _unique_ids(self) -> Dataset:
        ids = [case.id for case in self.preguntas]
        duplicated = sorted({i for i in ids if ids.count(i) > 1})
        if duplicated:
            raise ValueError(f"Identificadores repetidos: {duplicated}.")
        return self


def load_dataset(path: Path | str = DEFAULT_DATASET) -> Dataset:
    """Lee y valida el dataset; lanza ``DatasetError`` con un mensaje legible."""
    try:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise DatasetError(f"No se pudo leer el dataset {path}: {exc}") from exc
    try:
        return Dataset.model_validate(raw)
    except ValidationError as exc:
        raise DatasetError(f"Dataset no válido ({path}): {exc}") from exc
