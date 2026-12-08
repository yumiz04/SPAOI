"""Evaluación del riesgo de desabasto por producto y ubicación (H23).

Calcula las tres entradas del sistema difuso con los selectores de cada
dominio, ejecuta la inferencia (``apps/risk/fuzzy.py``) y, si se pide, guarda la
evaluación en ``app.app_evaluacion_riesgo``. Nunca modifica AdventureWorks.

Entradas por fila de ``production.productinventory``:

- **Cobertura (días)** = existencia en la ubicación / demanda diaria promedio del
  producto. Las ventas de AdventureWorks no tienen ubicación, así que la demanda
  es la del producto completo (supuesto conservador).
- **Demanda diaria** = unidades vendidas en las ``DEMAND_WEEKS`` semanas que
  terminan en la fecha de referencia / días de la ventana.
- **Coeficiente de variación** = desviación estándar poblacional / media de las
  unidades vendidas por semana en la misma ventana.
- **Tiempo de entrega (días)** = promedio del lead time declarado por los
  proveedores del producto; si no tiene proveedores y se fabrica, sus días de
  fabricación.

Sin ventas en la ventana la cobertura es indefinida y el CV no está disponible:
la fila se informa como no evaluada en lugar de inventar un valor.
"""

from __future__ import annotations

import logging
import statistics
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from django.db import transaction
from django.utils import timezone

from apps.inventory.selectors import list_inventory
from apps.risk.fuzzy import (
    COVERAGE_MAX,
    CV_MAX,
    LEAD_TIME_MAX,
    Thresholds,
    inference_system,
)
from apps.risk.models import ConfiguracionRiesgo, EvaluacionRiesgo
from apps.sales.selectors import last_sale_date, weekly_units_sold
from apps.suppliers.selectors import declared_lead_times

logger = logging.getLogger(__name__)

DEMAND_WEEKS = 12
DEMAND_DAYS = DEMAND_WEEKS * 7

# Presentación de la §8.3: 0–34 bajo, 35–69 medio, 70–100 alto.
LEVEL_MEDIUM_FROM = 35
LEVEL_HIGH_FROM = 70


def level_for(score: float) -> str:
    if score >= LEVEL_HIGH_FROM:
        return EvaluacionRiesgo.Nivel.ALTO
    if score >= LEVEL_MEDIUM_FROM:
        return EvaluacionRiesgo.Nivel.MEDIO
    return EvaluacionRiesgo.Nivel.BAJO


def active_thresholds() -> Thresholds:
    """Umbrales de la configuración activa o los valores por defecto del prototipo."""
    config = ConfiguracionRiesgo.objects.filter(activo=True).first()
    if config is None:
        return Thresholds()
    return Thresholds(
        cobertura_critica=float(config.cobertura_critica),
        cobertura_baja=float(config.cobertura_baja),
        variabilidad_alta=float(config.variabilidad_alta),
    )


def default_reference_date() -> date:
    """Último día con ventas: los datos de AdventureWorks son históricos."""
    return last_sale_date() or timezone.localdate()


@dataclass
class RiskAssessment:
    """Resultado explicable de una fila producto–ubicación."""

    product_id: int
    location_id: int
    product_name: str
    product_number: str
    location_name: str
    variables: dict[str, Any]
    datos_faltantes: list[str]
    notas: list[str] = field(default_factory=list)
    score: float | None = None
    nivel: str | None = None
    pertenencias: dict[str, dict[str, float]] = field(default_factory=dict)
    reglas_activadas: list[dict[str, Any]] = field(default_factory=list)
    explicacion: str = ""
    fecha: datetime | None = None
    evaluation_id: int | None = None

    @property
    def evaluable(self) -> bool:
        return self.score is not None


@dataclass(frozen=True)
class RiskReport:
    fecha_referencia: date
    ventana: dict[str, Any]
    umbrales: Thresholds
    persistido: bool
    evaluaciones: list[RiskAssessment]
    no_evaluadas: list[RiskAssessment]


def _dominant(degrees: dict[str, float]) -> str:
    return max(degrees, key=lambda term: degrees[term])


def _explain(assessment: RiskAssessment) -> str:
    variables = assessment.variables
    degrees = assessment.pertenencias
    main = assessment.reglas_activadas[0]["regla"] if assessment.reglas_activadas else ""
    return (
        f"Riesgo {assessment.nivel} ({assessment.score:.2f}/100): cobertura de "
        f"{variables['cobertura_dias']:.1f} días ({_dominant(degrees['cobertura'])}), "
        f"tiempo de entrega de {variables['tiempo_entrega_dias']:.1f} días "
        f"({_dominant(degrees['tiempo_entrega'])}) y coeficiente de variación de "
        f"{variables['coeficiente_variacion']:.2f} ({_dominant(degrees['variabilidad'])}). "
        f"Regla principal: {main}."
    )


def _detail(assessment: RiskAssessment, report_context: dict[str, Any]) -> dict[str, Any]:
    return {
        **report_context,
        "variables": assessment.variables,
        "pertenencias": assessment.pertenencias,
        "reglas_activadas": assessment.reglas_activadas,
        "datos_faltantes": assessment.datos_faltantes,
        "notas": assessment.notas,
    }


def evaluate_risk(
    *,
    product_id: int | None = None,
    location_id: int | None = None,
    reference_date: date | None = None,
    persist: bool = False,
) -> RiskReport:
    """Evalúa el riesgo de cada fila de inventario que cumple los filtros.

    Con ``persist`` guarda las evaluaciones calculables en una transacción.
    """
    as_of = reference_date or default_reference_date()
    thresholds = active_thresholds()
    system = inference_system(thresholds)
    window_start = as_of - timedelta(days=DEMAND_DAYS - 1)
    context = {
        "fecha_referencia": as_of.isoformat(),
        "ventana": {
            "inicio": window_start.isoformat(),
            "fin": as_of.isoformat(),
            "semanas": DEMAND_WEEKS,
        },
        "umbrales": {
            "cobertura_critica": thresholds.cobertura_critica,
            "cobertura_baja": thresholds.cobertura_baja,
            "variabilidad_alta": thresholds.variabilidad_alta,
        },
    }

    rows = list(list_inventory(product_id=product_id, location_id=location_id))
    product_ids = {row.product_id for row in rows}
    weekly = weekly_units_sold(product_ids, end=as_of, weeks=DEMAND_WEEKS)
    lead_times = declared_lead_times(product_ids)
    now = timezone.now()

    evaluated: list[RiskAssessment] = []
    skipped: list[RiskAssessment] = []
    for row in rows:
        product = row.product
        sales = weekly[row.product_id]
        total_units = sum(sales)
        missing: list[str] = []
        notes: list[str] = []

        if row.product_id in lead_times:
            lead_time = float(lead_times[row.product_id]["lead_time_days"])
            lead_source = "proveedores"
            vendors = lead_times[row.product_id]["vendors"]
        elif product.make_flag:
            lead_time = float(product.days_to_manufacture)
            lead_source = "fabricacion"
            vendors = 0
        else:
            lead_time = None
            lead_source = None
            vendors = 0
            missing.append("Sin proveedores ni días de fabricación: tiempo de entrega desconocido.")

        daily_demand = total_units / DEMAND_DAYS
        if total_units == 0:
            coverage = None
            cv = None
            missing.append(
                "Sin ventas del producto en la ventana: la cobertura es indefinida y el "
                "coeficiente de variación no está disponible."
            )
        else:
            coverage = row.quantity / daily_demand
            mean = total_units / DEMAND_WEEKS
            cv = statistics.pstdev(sales) / mean

        variables = {
            "existencia": row.quantity,
            "demanda_diaria": round(daily_demand, 4),
            "ventas_semanales": sales,
            "cobertura_dias": None if coverage is None else round(coverage, 2),
            "tiempo_entrega_dias": None if lead_time is None else round(lead_time, 2),
            "fuente_tiempo_entrega": lead_source,
            "proveedores": vendors,
            "coeficiente_variacion": None if cv is None else round(cv, 4),
        }
        assessment = RiskAssessment(
            product_id=row.product_id,
            location_id=row.location_id,
            product_name=product.name,
            product_number=product.product_number,
            location_name=row.location.name,
            variables=variables,
            datos_faltantes=missing,
            notas=notes,
        )
        if missing:
            skipped.append(assessment)
            continue

        if coverage > COVERAGE_MAX:
            notes.append(f"Cobertura mayor que {COVERAGE_MAX:.0f} días: se evalúa como el máximo.")
        if lead_time > LEAD_TIME_MAX:
            notes.append(
                f"Tiempo de entrega mayor que {LEAD_TIME_MAX:.0f} días: se evalúa como el máximo."
            )
        if cv > CV_MAX:
            notes.append(
                f"Coeficiente de variación mayor que {CV_MAX:.0f}: se evalúa como el máximo."
            )
        if lead_source == "fabricacion":
            notes.append("Producto fabricado sin proveedor: se usan sus días de fabricación.")

        result = system.infer(coverage, lead_time, cv)
        assessment.score = result.score
        assessment.nivel = level_for(result.score)
        assessment.pertenencias = result.pertenencias
        assessment.reglas_activadas = [
            {
                "regla": rule.regla,
                "riesgo": rule.riesgo,
                "activacion": rule.activacion,
                "de_especificacion": rule.de_especificacion,
            }
            for rule in result.reglas
        ]
        assessment.explicacion = _explain(assessment)
        assessment.fecha = now
        evaluated.append(assessment)

    evaluated.sort(key=lambda a: (-a.score, a.product_id, a.location_id))
    if persist and evaluated:
        _persist(evaluated, context)
    logger.info(
        "Riesgo evaluado a %s: %s evaluadas, %s sin datos suficientes, persistido=%s.",
        as_of,
        len(evaluated),
        len(skipped),
        persist,
    )
    return RiskReport(as_of, context["ventana"], thresholds, persist, evaluated, skipped)


@transaction.atomic
def _persist(assessments: list[RiskAssessment], context: dict[str, Any]) -> None:
    created = EvaluacionRiesgo.objects.bulk_create(
        EvaluacionRiesgo(
            product_id=a.product_id,
            location_id=a.location_id,
            fecha=a.fecha,
            score=Decimal(str(a.score)).quantize(Decimal("0.01")),
            nivel=a.nivel,
            explicacion=a.explicacion,
            detalle=_detail(a, context),
        )
        for a in assessments
    )
    for assessment, evaluation in zip(assessments, created, strict=True):
        assessment.evaluation_id = evaluation.pk


def update_thresholds(
    *, cobertura_critica: Decimal, cobertura_baja: Decimal, variabilidad_alta: Decimal
) -> ConfiguracionRiesgo:
    """Activa una nueva configuración de umbrales y conserva la anterior inactiva.

    No recalcula las evaluaciones guardadas: los umbrales nuevos se aplican en la
    próxima evaluación.
    """
    with transaction.atomic():
        ConfiguracionRiesgo.objects.select_for_update().filter(activo=True).update(activo=False)
        config = ConfiguracionRiesgo.objects.create(
            cobertura_critica=cobertura_critica,
            cobertura_baja=cobertura_baja,
            variabilidad_alta=variabilidad_alta,
            activo=True,
        )
    logger.info(
        "Umbrales de riesgo actualizados (configuración %s): crítica %s, baja %s, CV alto %s.",
        config.pk,
        cobertura_critica,
        cobertura_baja,
        variabilidad_alta,
    )
    return config
