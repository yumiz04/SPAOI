"""Esquemas Pydantic de los argumentos de las herramientas del agente.

Los nombres están en español porque el LLM los lee en las descripciones. Las
restricciones repiten las de la API (identificadores positivos, periodos de
como máximo ``MAX_PERIOD_DAYS`` días) para que una llamada inválida se rechace
antes de consultar nada.
"""

from __future__ import annotations

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from apps.core.periods import MAX_PERIOD_DAYS

MAX_LIMIT = 50
DEFAULT_LIMIT = 20

Limit = Field(
    default=DEFAULT_LIMIT,
    ge=1,
    le=MAX_LIMIT,
    description=f"Máximo de filas a devolver (1–{MAX_LIMIT}).",
)


class ToolArgs(BaseModel):
    """Base: rechaza argumentos desconocidos para que el LLM no invente filtros."""

    model_config = ConfigDict(extra="forbid")


def _check_period(date_from: date | None, date_to: date | None, *, required: bool) -> None:
    if date_from is None and date_to is None:
        if required:
            raise ValueError("fecha_desde y fecha_hasta son obligatorias.")
        return
    if date_from is None or date_to is None:
        raise ValueError("fecha_desde y fecha_hasta se indican juntas.")
    if date_to < date_from:
        raise ValueError("fecha_hasta no puede ser anterior a fecha_desde.")
    if (date_to - date_from).days + 1 > MAX_PERIOD_DAYS:
        raise ValueError(f"El periodo máximo es de {MAX_PERIOD_DAYS} días.")


class BuscarProductosArgs(ToolArgs):
    texto: str | None = Field(
        default=None,
        min_length=1,
        max_length=100,
        description=(
            "Parte del nombre o del número de producto (p. ej. 'Mountain-100' o 'BK-M82B')."
        ),
    )
    producto_id: int | None = Field(default=None, ge=1, description="Identificador exacto.")
    categoria_id: int | None = Field(default=None, ge=1, description="Categoría comercial.")
    limite: int = Limit

    @model_validator(mode="after")
    def _requires_criterion(self) -> BuscarProductosArgs:
        if self.texto is None and self.producto_id is None and self.categoria_id is None:
            raise ValueError("Indica texto, producto_id o categoria_id.")
        return self


class ConsultarExistenciasArgs(ToolArgs):
    producto_id: int | None = Field(default=None, ge=1, description="Producto consultado.")
    ubicacion_id: int | None = Field(default=None, ge=1, description="Ubicación consultada.")
    limite: int = Limit

    @model_validator(mode="after")
    def _requires_filter(self) -> ConsultarExistenciasArgs:
        if self.producto_id is None and self.ubicacion_id is None:
            raise ValueError("Indica producto_id o ubicacion_id.")
        return self


class ConsultarMovimientosArgs(ToolArgs):
    producto_id: int = Field(ge=1, description="Producto consultado (obligatorio).")
    fecha_desde: date = Field(description="Primer día del periodo, inclusive (YYYY-MM-DD).")
    fecha_hasta: date = Field(description="Último día del periodo, inclusive (YYYY-MM-DD).")
    limite: int = Limit

    @model_validator(mode="after")
    def _valid_period(self) -> ConsultarMovimientosArgs:
        _check_period(self.fecha_desde, self.fecha_hasta, required=True)
        return self


class ConsultarVentasArgs(ToolArgs):
    fecha_desde: date = Field(description="Primer día del periodo, inclusive (YYYY-MM-DD).")
    fecha_hasta: date = Field(description="Último día del periodo, inclusive (YYYY-MM-DD).")
    producto_id: int | None = Field(default=None, ge=1, description="Limita a un producto.")
    agrupar_por: Literal["producto", "mes"] = Field(
        default="producto",
        description=(
            "'producto': unidades, pedidos e importe por producto; 'mes': tendencia mensual."
        ),
    )
    limite: int = Limit

    @model_validator(mode="after")
    def _valid_period(self) -> ConsultarVentasArgs:
        _check_period(self.fecha_desde, self.fecha_hasta, required=True)
        return self


class ConsultarOrdenesCompraArgs(ToolArgs):
    pendientes: bool | None = Field(
        default=None,
        description="true: pendientes y aprobadas (1, 2); false: rechazadas y completas (3, 4).",
    )
    # Entero acotado y no ``Literal[1, 2, 3, 4]``: Gemini solo admite enums de texto en
    # los esquemas de herramientas y rechazaba todo el conjunto de herramientas (H28).
    estado: int | None = Field(
        default=None,
        ge=1,
        le=4,
        description="1 pendiente, 2 aprobada, 3 rechazada, 4 completa.",
    )
    proveedor_id: int | None = Field(default=None, ge=1, description="Limita a un proveedor.")
    fecha_desde: date | None = Field(
        default=None, description="Inicio del periodo (con fecha_hasta)."
    )
    fecha_hasta: date | None = Field(default=None, description="Fin del periodo (con fecha_desde).")
    limite: int = Limit

    @model_validator(mode="after")
    def _valid_period(self) -> ConsultarOrdenesCompraArgs:
        _check_period(self.fecha_desde, self.fecha_hasta, required=False)
        return self


class ConsultarProveedoresArgs(ToolArgs):
    texto: str | None = Field(
        default=None, min_length=1, max_length=100, description="Parte del nombre del proveedor."
    )
    activo: bool | None = Field(default=None, description="Filtra proveedores activos o inactivos.")
    limite: int = Limit


class ConsultarLotesArgs(ToolArgs):
    producto_id: int | None = Field(default=None, ge=1, description="Limita a un producto.")
    ubicacion_id: int | None = Field(default=None, ge=1, description="Limita a una ubicación.")
    estado_caducidad: Literal["sin_caducidad", "caducado", "proximo", "vigente"] | None = Field(
        default=None,
        description="Estado calculado con el umbral EXPIRY_ALERT_DAYS.",
    )
    limite: int = Limit


MAX_POLICY_FRAGMENTS = 10
DEFAULT_POLICY_FRAGMENTS = 4


class BuscarPoliticasArgs(ToolArgs):
    consulta: str = Field(
        min_length=3,
        max_length=500,
        description=(
            "Pregunta o tema a buscar en las políticas y documentos cargados, en lenguaje "
            "natural (por ejemplo «umbral de alerta de caducidad»)."
        ),
    )
    limite: int = Field(
        default=DEFAULT_POLICY_FRAGMENTS,
        ge=1,
        le=MAX_POLICY_FRAGMENTS,
        description=f"Máximo de fragmentos a devolver (1–{MAX_POLICY_FRAGMENTS}).",
    )

    @model_validator(mode="after")
    def _not_blank(self) -> BuscarPoliticasArgs:
        self.consulta = self.consulta.strip()
        if len(self.consulta) < 3:
            raise ValueError("consulta debe tener al menos 3 caracteres.")
        return self


class EvaluarReglasArgs(ToolArgs):
    regla: Literal["lote_vencido", "existencia_bajo_minimo", "orden_compra_atrasada"] | None = (
        Field(default=None, description="Evalúa solo esta regla; por defecto, todas.")
    )
    fecha_referencia: date | None = Field(
        default=None,
        description=(
            "Día contra el que se comparan caducidades y fechas de entrega (AAAA-MM-DD); "
            "por defecto, hoy."
        ),
    )
    producto_id: int | None = Field(default=None, ge=1, description="Limita a un producto.")
    ubicacion_id: int | None = Field(
        default=None,
        ge=1,
        description="Limita a una ubicación; solo aplica a las reglas de lotes.",
    )
    severidad: Literal["critica", "alta", "media", "baja"] | None = Field(
        default=None, description="Devuelve solo los hallazgos de esta severidad."
    )
    limite: int = Limit


class ConsultarPronosticoArgs(ToolArgs):
    producto_id: int | None = Field(
        default=None,
        ge=1,
        description="Producto a pronosticar; sin él, todos los que tienen ventas.",
    )
    metodo: Literal["promedio_movil", "ingenuo"] = Field(
        default="promedio_movil",
        description="promedio_movil (por defecto) o ingenuo (el último mes).",
    )
    ventana_meses: int = Field(
        default=3, ge=1, le=24, description="Meses del promedio móvil (1–24, 3 por defecto)."
    )
    horizonte_dias: int = Field(
        default=30, ge=1, le=180, description="Días hacia adelante (1–180, 30 por defecto)."
    )
    fecha_corte: date | None = Field(
        default=None,
        description=(
            "Último día de historial a usar (AAAA-MM-DD); por defecto, el último día con "
            "ventas (2014-06-30). Solo se usan meses completos."
        ),
    )
    limite: int = Limit


class EvaluarRiesgoArgs(ToolArgs):
    producto_id: int | None = Field(default=None, ge=1, description="Limita a un producto.")
    ubicacion_id: int | None = Field(default=None, ge=1, description="Limita a una ubicación.")
    nivel: Literal["alto", "medio", "bajo"] | None = Field(
        default=None, description="Devuelve solo las evaluaciones de este nivel."
    )
    fecha_referencia: date | None = Field(
        default=None,
        description=(
            "Día final de la ventana de demanda (AAAA-MM-DD); por defecto, el último día "
            "con ventas (2014-06-30)."
        ),
    )
    limite: int = Limit
