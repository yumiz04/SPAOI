"""Sistema de inferencia difusa del riesgo de desabasto (H23).

Inferencia suma-producto con ``scikit-fuzzy`` (pertenencias ``trimf``/``trapmf``,
fuzzificación con ``interp_membership`` y centroide con ``defuzz``): AND =
producto, implicación por escalado y agregación por suma. Con particiones de
Ruspini en las entradas (las pertenencias de cada valor suman 1) y términos de
salida de igual área, el centroide equivale a interpolar los consecuentes, así
que el riesgo es **monótono** en cada entrada. Tres entradas (cobertura en días, tiempo de
entrega en días y coeficiente de variación semanal de la demanda) y una salida
``riesgo`` entre 0 y 100.

La base de reglas cubre las 27 combinaciones de términos. Incluye literalmente
las 7 reglas de la §8.4 de la especificación y las completa con un puntaje
documentado en ``docs/ai-evaluation/riesgo_difuso.md``:

    puntos = cobertura (baja 4, media 2, alta 0)
           + tiempo de entrega (largo 2, medio 1, corto 0)
           + variabilidad (alta 2, media 1, baja 0)

    0 → muy bajo · 1–2 → bajo · 3–4 → medio · 5–7 → alto · 8 → muy alto

Ese puntaje reproduce exactamente las 7 reglas de la especificación (la
cobertura pesa el doble porque es la variable más directa del desabasto).
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import product

import numpy as np
import skfuzzy as fuzz

# Universos de discurso. Las entradas mayores se recortan al máximo.
COVERAGE_MAX = 180.0
LEAD_TIME_MAX = 120.0
CV_MAX = 3.0

# Umbrales por defecto si no hay una ConfiguracionRiesgo activa.
DEFAULT_COVERAGE_CRITICAL = 7.0
DEFAULT_COVERAGE_LOW = 30.0
DEFAULT_HIGH_VARIABILITY = 1.0

COVERAGE_TERMS = ("baja", "media", "alta")
LEAD_TIME_TERMS = ("corto", "medio", "largo")
CV_TERMS = ("baja", "media", "alta")
RISK_TERMS = ("muy_bajo", "bajo", "medio", "alto", "muy_alto")

COVERAGE_POINTS = {"baja": 4, "media": 2, "alta": 0}
LEAD_TIME_POINTS = {"corto": 0, "medio": 1, "largo": 2}
CV_POINTS = {"baja": 0, "media": 1, "alta": 2}

# Reglas de la §8.4 tal como aparecen en la especificación.
SPEC_RULES = (
    ("baja", "largo", "alta", "muy_alto"),
    ("baja", "medio", "media", "alto"),
    ("baja", "medio", "alta", "alto"),
    ("baja", "corto", "baja", "medio"),
    ("media", "largo", "alta", "alto"),
    ("media", "corto", "baja", "bajo"),
    ("alta", "largo", "alta", "medio"),
    ("alta", "corto", "baja", "muy_bajo"),
)


def consequent_for(points: int) -> str:
    if points == 0:
        return "muy_bajo"
    if points <= 2:
        return "bajo"
    if points <= 4:
        return "medio"
    if points <= 7:
        return "alto"
    return "muy_alto"


@dataclass(frozen=True)
class RuleDef:
    cobertura: str
    tiempo_entrega: str
    variabilidad: str
    riesgo: str
    de_especificacion: bool

    @property
    def texto(self) -> str:
        return (
            f"Si la cobertura es {self.cobertura}, el tiempo de entrega es "
            f"{self.tiempo_entrega} y la variabilidad es {self.variabilidad}, "
            f"el riesgo es {self.riesgo.replace('_', ' ')}"
        )


def build_rule_table() -> tuple[RuleDef, ...]:
    spec = {rule[:3] for rule in SPEC_RULES}
    rules = []
    for coverage, lead_time, cv in product(COVERAGE_TERMS, LEAD_TIME_TERMS, CV_TERMS):
        points = COVERAGE_POINTS[coverage] + LEAD_TIME_POINTS[lead_time] + CV_POINTS[cv]
        rules.append(
            RuleDef(
                coverage,
                lead_time,
                cv,
                consequent_for(points),
                (coverage, lead_time, cv) in spec,
            )
        )
    return tuple(rules)


RULES = build_rule_table()


@dataclass(frozen=True)
class Thresholds:
    """Umbrales de ``ConfiguracionRiesgo`` que parametrizan las pertenencias."""

    cobertura_critica: float = DEFAULT_COVERAGE_CRITICAL
    cobertura_baja: float = DEFAULT_COVERAGE_LOW
    variabilidad_alta: float = DEFAULT_HIGH_VARIABILITY


def membership_params(thresholds: Thresholds) -> dict[str, dict[str, list[float]]]:
    """Vértices de las funciones de pertenencia (trapecios de 4 y triángulos de 3)."""
    c, b, v = (
        thresholds.cobertura_critica,
        thresholds.cobertura_baja,
        thresholds.variabilidad_alta,
    )
    high_coverage = min(2 * b, COVERAGE_MAX)
    return {
        "cobertura": {
            "baja": [0, 0, c, b],
            "media": [c, b, high_coverage],
            "alta": [b, high_coverage, COVERAGE_MAX, COVERAGE_MAX],
        },
        "tiempo_entrega": {
            "corto": [0, 0, 5, 17],
            "medio": [5, 17, 35],
            "largo": [17, 35, LEAD_TIME_MAX, LEAD_TIME_MAX],
        },
        "variabilidad": {
            "baja": [0, 0, 0.3 * v, 0.6 * v],
            "media": [0.3 * v, 0.6 * v, v],
            "alta": [0.6 * v, v, CV_MAX, CV_MAX],
        },
        # Triángulos simétricos de igual área y dentro del universo: con la
        # agregación por suma, el centroide es la media de sus centros ponderada
        # por la activación de cada término.
        "riesgo": {
            "muy_bajo": [0, 10, 20],
            "bajo": [15, 25, 35],
            "medio": [40, 50, 60],
            "alto": [65, 75, 85],
            "muy_alto": [80, 90, 100],
        },
    }


def _membership(universe: np.ndarray, vertices: list[float]) -> np.ndarray:
    if len(vertices) == 3:
        return fuzz.trimf(universe, vertices)
    return fuzz.trapmf(universe, vertices)


UNIVERSES = {
    "cobertura": np.linspace(0, COVERAGE_MAX, 721),
    "tiempo_entrega": np.linspace(0, LEAD_TIME_MAX, 481),
    "variabilidad": np.linspace(0, CV_MAX, 301),
    "riesgo": np.linspace(0, 100, 401),
}


@dataclass(frozen=True)
class ActivatedRule:
    regla: str
    riesgo: str
    activacion: float
    de_especificacion: bool


@dataclass(frozen=True)
class FuzzyResult:
    score: float
    pertenencias: dict[str, dict[str, float]]
    activacion_salida: dict[str, float]
    reglas: list[ActivatedRule]


class RiskInferenceSystem:
    """Inferencia suma-producto con las primitivas de ``scikit-fuzzy``."""

    def __init__(self, thresholds: Thresholds) -> None:
        self.thresholds = thresholds
        self.params = membership_params(thresholds)
        self.curves = {
            name: {term: _membership(UNIVERSES[name], vertices) for term, vertices in terms.items()}
            for name, terms in self.params.items()
        }

    def memberships(self, name: str, value: float) -> dict[str, float]:
        """Fuzzificación: grado de pertenencia del valor a cada término."""
        universe = UNIVERSES[name]
        return {
            term: float(fuzz.interp_membership(universe, curve, value))
            for term, curve in self.curves[name].items()
        }

    def infer(self, cobertura: float, tiempo_entrega: float, variabilidad: float) -> FuzzyResult:
        """Riesgo 0–100, pertenencias y reglas activadas.

        Las entradas fuera del universo se recortan a sus límites.
        """
        inputs = {
            "cobertura": min(max(cobertura, 0.0), COVERAGE_MAX),
            "tiempo_entrega": min(max(tiempo_entrega, 0.0), LEAD_TIME_MAX),
            "variabilidad": min(max(variabilidad, 0.0), CV_MAX),
        }
        degrees = {name: self.memberships(name, value) for name, value in inputs.items()}

        # Activación de cada regla: producto de sus tres antecedentes (AND).
        activated = []
        output_activation = dict.fromkeys(RISK_TERMS, 0.0)
        for rule in RULES:
            strength = (
                degrees["cobertura"][rule.cobertura]
                * degrees["tiempo_entrega"][rule.tiempo_entrega]
                * degrees["variabilidad"][rule.variabilidad]
            )
            if strength > 0:
                output_activation[rule.riesgo] += strength
                activated.append(
                    ActivatedRule(
                        rule.texto, rule.riesgo, round(strength, 4), rule.de_especificacion
                    )
                )

        # Implicación por escalado y agregación por suma de los términos de salida.
        aggregated = np.zeros_like(UNIVERSES["riesgo"])
        for term, weight in output_activation.items():
            aggregated += weight * self.curves["riesgo"][term]
        score = float(fuzz.defuzz(UNIVERSES["riesgo"], aggregated, "centroid"))

        activated.sort(key=lambda rule: -rule.activacion)
        return FuzzyResult(
            score=round(min(max(score, 0.0), 100.0), 2),
            pertenencias={
                name: {term: round(value, 4) for term, value in terms.items()}
                for name, terms in degrees.items()
            },
            activacion_salida={term: round(v, 4) for term, v in output_activation.items()},
            reglas=activated,
        )


@lru_cache(maxsize=8)
def inference_system(thresholds: Thresholds) -> RiskInferenceSystem:
    """Un sistema por juego de umbrales (las curvas se calculan una vez)."""
    return RiskInferenceSystem(thresholds)
