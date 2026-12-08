"""Registro de herramientas: validación, ejecución segura y adaptación a LangChain.

``run_tool`` es el único punto de entrada: valida los argumentos con el esquema
Pydantic, ejecuta la función y convierte cualquier problema en un
``ToolResult`` con ``ok=False`` y un mensaje sin trazas. Así el agente siempre
recibe una respuesta estructurada que puede explicar al usuario.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, ValidationError

from . import operational
from .result import ToolResult, page
from .schemas import (
    BuscarPoliticasArgs,
    BuscarProductosArgs,
    ConsultarExistenciasArgs,
    ConsultarLotesArgs,
    ConsultarMovimientosArgs,
    ConsultarOrdenesCompraArgs,
    ConsultarPronosticoArgs,
    ConsultarProveedoresArgs,
    ConsultarVentasArgs,
    EvaluarReglasArgs,
    EvaluarRiesgoArgs,
)

logger = logging.getLogger(__name__)

MISSING_DATA_HINT = (
    "Faltan datos indispensables o no son válidos. No los supongas: pide aclaración al usuario."
)
FAILURE_MESSAGE = "No fue posible obtener el dato: la consulta falló. Informa al usuario."


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    schema: type[BaseModel]
    handler: Callable[[Any], operational.Outcome]
    fuente: str


TOOLS: tuple[ToolSpec, ...] = (
    ToolSpec(
        name="buscar_productos",
        description=(
            "Busca productos del catálogo por texto (nombre o número), por identificador "
            "exacto o por categoría. Úsala para obtener el producto_id antes de consultar "
            "existencias, movimientos, ventas o lotes de un producto nombrado por el usuario."
        ),
        schema=BuscarProductosArgs,
        handler=operational.buscar_productos,
        fuente="AdventureWorks · production.product",
    ),
    ToolSpec(
        name="consultar_existencias",
        description=(
            "Existencias actuales por producto y ubicación. Exige producto_id o ubicacion_id. "
            "Es una foto sin histórico ni fecha de corte."
        ),
        schema=ConsultarExistenciasArgs,
        handler=operational.consultar_existencias,
        fuente="AdventureWorks · production.productinventory",
    ),
    ToolSpec(
        name="consultar_movimientos",
        description=(
            "Movimientos de inventario de un producto en un periodo (máximo 366 días). "
            "producto_id, fecha_desde y fecha_hasta son obligatorios; el histórico abarca "
            "2013-07-31 a 2014-08-03. Si el usuario no da el periodo, pídeselo."
        ),
        schema=ConsultarMovimientosArgs,
        handler=operational.consultar_movimientos,
        fuente="AdventureWorks · production.transactionhistory",
    ),
    ToolSpec(
        name="consultar_ventas",
        description=(
            "Ventas históricas en un periodo obligatorio (máximo 366 días; datos de "
            "2011-05-31 a 2014-06-30), por producto o como tendencia mensual "
            "(agrupar_por='mes'). Si el usuario no da el periodo, pídeselo."
        ),
        schema=ConsultarVentasArgs,
        handler=operational.consultar_ventas,
        fuente="AdventureWorks · sales.salesorderheader, sales.salesorderdetail",
    ),
    ToolSpec(
        name="consultar_ordenes_compra",
        description=(
            "Órdenes de compra con estado, proveedor, total y unidades. Filtros opcionales: "
            "pendientes, estado, proveedor_id y un periodo (ambas fechas juntas)."
        ),
        schema=ConsultarOrdenesCompraArgs,
        handler=operational.consultar_ordenes_compra,
        fuente="AdventureWorks · purchasing.purchaseorderheader, purchasing.purchaseorderdetail",
    ),
    ToolSpec(
        name="consultar_proveedores",
        description=(
            "Proveedores con su lead time declarado e histórico y número de productos. "
            "Filtros opcionales: texto del nombre y activo."
        ),
        schema=ConsultarProveedoresArgs,
        handler=operational.consultar_proveedores,
        fuente="AdventureWorks · purchasing.vendor, purchasing.productvendor",
    ),
    ToolSpec(
        name="consultar_lotes",
        description=(
            "Lotes registrados con cantidad restante y caducidad. Filtros opcionales: "
            "producto_id, ubicacion_id y estado_caducidad (proximo, caducado, vigente, "
            "sin_caducidad). Los más urgentes aparecen primero."
        ),
        schema=ConsultarLotesArgs,
        handler=operational.consultar_lotes,
        fuente="SPAOI · app.app_lote",
    ),
    ToolSpec(
        name="buscar_politicas_inventario",
        description=(
            "Busca en las políticas, procedimientos y definiciones de indicadores cargados "
            "por los administradores (RAG). Úsala para preguntas sobre reglas, criterios o "
            "definiciones, no para datos operativos. Devuelve fragmentos con una 'referencia' "
            "(documento, versión, fragmento y página) que debes citar."
        ),
        schema=BuscarPoliticasArgs,
        handler=operational.buscar_politicas_inventario,
        fuente=operational.POLICY_SOURCE,
    ),
    ToolSpec(
        name="evaluar_reglas_negocio",
        description=(
            "Evalúa las reglas de negocio (lote_vencido, existencia_bajo_minimo, "
            "orden_compra_atrasada) y devuelve hallazgos ordenados por severidad, con un "
            "resumen por regla. Úsala para preguntas sobre situaciones anómalas o "
            "pendientes de atender. Filtros opcionales: regla, fecha_referencia, "
            "producto_id, ubicacion_id (solo lotes) y severidad."
        ),
        schema=EvaluarReglasArgs,
        handler=operational.evaluar_reglas_negocio,
        fuente=(
            "Motor de reglas SPAOI sobre app.app_lote, production.product, "
            "production.productinventory y purchasing.purchaseorderdetail"
        ),
    ),
    ToolSpec(
        name="evaluar_riesgo_desabasto",
        description=(
            "Calcula con lógica difusa el riesgo de desabasto (0–100, nivel bajo/medio/alto) "
            "por producto y ubicación a partir de la cobertura, el tiempo de entrega y la "
            "variabilidad de la demanda, con la explicación de cada resultado. Ordena del "
            "mayor al menor riesgo. Filtros opcionales: producto_id, ubicacion_id, nivel y "
            "fecha_referencia."
        ),
        schema=EvaluarRiesgoArgs,
        handler=operational.evaluar_riesgo_desabasto,
        fuente=(
            "Motor difuso SPAOI sobre production.productinventory, sales.salesorderdetail "
            "y purchasing.productvendor"
        ),
    ),
    ToolSpec(
        name="consultar_pronostico",
        description=(
            "Pronostica la demanda futura de un producto (o de todos los que tienen ventas) "
            "con promedio móvil mensual o pronóstico ingenuo, a un horizonte en días. "
            "Devuelve la estimación, los meses usados, el historial mensual y el error en "
            "meses reservados frente al ingenuo. Es una estimación, no un dato histórico."
        ),
        schema=ConsultarPronosticoArgs,
        handler=operational.consultar_pronostico,
        fuente="Pronóstico SPAOI sobre sales.salesorderheader y sales.salesorderdetail",
    ),
)

TOOLS_BY_NAME = {spec.name: spec for spec in TOOLS}


def _validation_message(exc: ValidationError) -> str:
    problems = []
    for error in exc.errors():
        field = ".".join(str(part) for part in error.get("loc", ())) or "argumentos"
        message = str(error.get("msg", "valor no válido")).removeprefix("Value error, ")
        problems.append(f"{field}: {message.rstrip('.')}")
    return f"{MISSING_DATA_HINT} Detalle: {'; '.join(problems)}."


def run_tool(name: str, arguments: dict[str, Any] | None) -> ToolResult:
    """Valida y ejecuta una herramienta; nunca lanza excepciones."""
    spec = TOOLS_BY_NAME.get(name)
    if spec is None:
        return ToolResult(ok=False, fuente="SPAOI", error=f"La herramienta {name} no existe.")

    try:
        args = spec.schema.model_validate(arguments or {})
    except ValidationError as exc:
        logger.info("Herramienta %s rechazada por argumentos inválidos.", name)
        return ToolResult(ok=False, fuente=spec.fuente, error=_validation_message(exc))

    filtros = args.model_dump(mode="json", exclude_none=True)
    started = time.perf_counter()
    try:
        rows, total, notas, extra = spec.handler(args)
    except Exception as exc:  # noqa: BLE001 - el detalle nunca llega al LLM ni al usuario
        logger.error(
            "Fallo de la herramienta %s (%s) tras %.0f ms.",
            name,
            type(exc).__name__,
            (time.perf_counter() - started) * 1000,
        )
        return ToolResult(ok=False, filtros=filtros, fuente=spec.fuente, error=FAILURE_MESSAGE)

    logger.info(
        "Herramienta %s: %s resultados en %.0f ms.",
        name,
        total,
        (time.perf_counter() - started) * 1000,
    )
    # Una herramienta puede concretar la fuente (p. ej. los documentos citados).
    fuente = extra.pop("fuente", None) or spec.fuente
    return ToolResult(
        ok=True,
        data=page(rows, total=total, notas=notas, **extra),
        filtros=filtros,
        fuente=fuente,
    )


def _as_langchain_tool(spec: ToolSpec) -> BaseTool:
    def invoke(**arguments: Any) -> tuple[str, dict[str, int]]:
        # El artefacto viaja en ``ToolMessage.artifact``: no llega al modelo y
        # sirve para auditar la duración de la llamada (H18).
        started = time.perf_counter()
        content = run_tool(spec.name, arguments).to_json()
        return content, {"duracion_ms": round((time.perf_counter() - started) * 1000)}

    def on_invalid_arguments(exc: ValidationError) -> str:
        return ToolResult(ok=False, fuente=spec.fuente, error=_validation_message(exc)).to_json()

    return StructuredTool.from_function(
        func=invoke,
        name=spec.name,
        description=spec.description,
        args_schema=spec.schema,
        handle_validation_error=on_invalid_arguments,
        response_format="content_and_artifact",
    )


def build_tools() -> list[BaseTool]:
    """Herramientas de consulta operativa listas para el agente."""
    return [_as_langchain_tool(spec) for spec in TOOLS]
