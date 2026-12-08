"""Clasificador bayesiano de intención (H22).

Naive Bayes multinomial implementado sin dependencias externas para que las
probabilidades sean trazables:

    P(c | consulta) ∝ P(c) · Π P(t | c)            (t: términos de la consulta)
    P(t | c) = (n(t, c) + α) / (N(c) + α · |V|)    (suavizado de Laplace, α = 1)

Supuestos (documentados en ``docs/ai-evaluation/clasificador_intencion.md``):

- Los términos son condicionalmente independientes dada la intención (el
  supuesto "ingenuo"); se ignoran el orden y los términos fuera del vocabulario.
- Los términos se normalizan: minúsculas, sin acentos, sin palabras vacías y
  recortados a una raíz de 5 letras ("ventas" y "vendimos" no coinciden, pero
  "vendidas" y "vendido" sí).
- Las probabilidades a priori salen de la frecuencia de cada intención en el
  conjunto de entrenamiento (casi uniforme).

El resultado es una **pista de enrutamiento** para el agente: nunca sustituye
las consultas exactas de las herramientas.
"""

from __future__ import annotations

import csv
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

INTENTS = ("existencias", "ventas", "compras", "riesgo", "documental")
UNCLASSIFIED = "sin_clasificar"
DATASET_PATH = Path(__file__).resolve().parent / "data" / "intenciones.csv"
STEM_LENGTH = 5
ALPHA = 1.0

STOPWORDS = frozenset(
    """
    a al algo alguna alguno algunos ante antes aqui asi cada como con contra cual cuales
    cuando de del desde donde dos e el ella ellas ellos en entre era es esa ese eso esta
    estan este esto estos fue fueron ha han hay la las le les lo los me mi mis muy nos
    nuestra nuestro o para pero por que quien se segun ser si sin sobre son su sus tan
    te tiene tienen todo todos tu un una uno unos y ya dame muestrame quiero lista
    """.split()
)

_TOKEN = re.compile(r"[a-zñ0-9]+")


def _strip_accents(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.lower())
    # Conserva la ñ: es la n más una tilde combinante.
    decomposed = decomposed.replace("ñ", "ñ")
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


def tokenize(text: str) -> list[str]:
    """Términos normalizados de una consulta (raíces de hasta 5 letras)."""
    tokens = _TOKEN.findall(_strip_accents(text))
    return [token[:STEM_LENGTH] for token in tokens if token not in STOPWORDS and len(token) > 1]


@dataclass(frozen=True)
class Example:
    texto: str
    intencion: str
    conjunto: str


def load_dataset(path: Path = DATASET_PATH) -> list[Example]:
    with path.open(encoding="utf-8", newline="") as handle:
        rows = [Example(**row) for row in csv.DictReader(handle)]
    unknown = {row.intencion for row in rows} - set(INTENTS)
    if unknown:
        raise ValueError(f"Intenciones desconocidas en el dataset: {sorted(unknown)}")
    return rows


@dataclass(frozen=True)
class Prediction:
    intencion: str
    probabilidad: float
    probabilidades: dict[str, float]
    terminos: list[str]


class NaiveBayesIntentClassifier:
    """Naive Bayes multinomial con suavizado de Laplace."""

    def __init__(self, alpha: float = ALPHA) -> None:
        self.alpha = alpha
        self.priors: dict[str, float] = {}
        self.term_counts: dict[str, Counter[str]] = {}
        self.total_terms: dict[str, int] = {}
        self.vocabulary: set[str] = set()

    def fit(self, examples: Iterable[Example]) -> NaiveBayesIntentClassifier:
        docs = Counter()
        self.term_counts = {intent: Counter() for intent in INTENTS}
        for example in examples:
            docs[example.intencion] += 1
            self.term_counts[example.intencion].update(tokenize(example.texto))
        total_docs = sum(docs.values())
        if not total_docs or set(docs) != set(INTENTS):
            raise ValueError("Cada intención necesita al menos un ejemplo de entrenamiento.")
        self.priors = {intent: docs[intent] / total_docs for intent in INTENTS}
        self.total_terms = {intent: sum(self.term_counts[intent].values()) for intent in INTENTS}
        self.vocabulary = set().union(*self.term_counts.values())
        return self

    def term_probability(self, term: str, intent: str) -> float:
        """P(t | c) con suavizado de Laplace."""
        numerator = self.term_counts[intent][term] + self.alpha
        return numerator / (self.total_terms[intent] + self.alpha * len(self.vocabulary))

    def predict(self, text: str) -> Prediction:
        terms = [term for term in tokenize(text) if term in self.vocabulary]
        log_scores = {
            intent: math.log(self.priors[intent])
            + sum(math.log(self.term_probability(term, intent)) for term in terms)
            for intent in INTENTS
        }
        # Normalización con log-sum-exp para obtener P(c | consulta).
        peak = max(log_scores.values())
        weights = {intent: math.exp(score - peak) for intent, score in log_scores.items()}
        total = sum(weights.values())
        probabilities = {intent: weights[intent] / total for intent in INTENTS}
        best = max(INTENTS, key=lambda intent: (probabilities[intent], -INTENTS.index(intent)))
        return Prediction(best, probabilities[best], probabilities, terms)

    def top_terms(self, intent: str, limit: int = 8) -> list[tuple[str, float]]:
        """Términos más característicos: mayor P(t | c) / P(t | resto)."""
        others = [other for other in INTENTS if other != intent]

        def ratio(term: str) -> float:
            rest = sum(self.term_probability(term, other) for other in others) / len(others)
            return self.term_probability(term, intent) / rest

        ranked = sorted(self.term_counts[intent], key=lambda term: (-ratio(term), term))
        return [(term, ratio(term)) for term in ranked[:limit]]


# --- Regla base ---------------------------------------------------------------------

# Palabras clave evidentes de cada intención, escritas sin mirar el conjunto de
# prueba. Se comparan por raíz, como en el clasificador.
BASELINE_KEYWORDS: dict[str, tuple[str, ...]] = {
    "existencias": ("existencias", "inventario", "stock", "ubicación", "almacén", "lote"),
    "ventas": ("ventas", "vendido", "cliente", "pedido", "ingresos", "demanda"),
    "compras": ("compra", "proveedor", "recepción", "entrega"),
    "riesgo": ("riesgo", "desabasto", "alerta", "agotar", "vencido", "caducado", "mínimo"),
    "documental": ("política", "manual", "procedimiento", "definición", "documento", "significa"),
}


class KeywordBaseline:
    """Regla base: gana la intención con más palabras clave en la consulta.

    Los empates se resuelven por el orden de ``INTENTS``; sin coincidencias
    devuelve ``sin_clasificar``.
    """

    def __init__(self, keywords: dict[str, Sequence[str]] = BASELINE_KEYWORDS) -> None:
        self.stems = {
            intent: {stem for word in words for stem in tokenize(word)}
            for intent, words in keywords.items()
        }

    def predict(self, text: str) -> str:
        terms = tokenize(text)
        hits = {intent: sum(term in self.stems[intent] for term in terms) for intent in INTENTS}
        best = max(INTENTS, key=lambda intent: (hits[intent], -INTENTS.index(intent)))
        return best if hits[best] else UNCLASSIFIED


# --- Evaluación ---------------------------------------------------------------------


@dataclass(frozen=True)
class Metrics:
    exactitud: float
    aciertos: int
    total: int
    etiquetas: list[str]
    matriz: list[list[int]]  # filas: intención real; columnas: predicha
    errores: list[tuple[str, str, str]]  # (texto, real, predicha)


def evaluate(predict, examples: Sequence[Example]) -> Metrics:
    labels = [*INTENTS, UNCLASSIFIED]
    matrix = [[0] * len(labels) for _ in INTENTS]
    errors = []
    for example in examples:
        predicted = predict(example.texto)
        matrix[INTENTS.index(example.intencion)][labels.index(predicted)] += 1
        if predicted != example.intencion:
            errors.append((example.texto, example.intencion, predicted))
    hits = len(examples) - len(errors)
    return Metrics(hits / len(examples), hits, len(examples), labels, matrix, errors)


def split(examples: Sequence[Example]) -> tuple[list[Example], list[Example]]:
    train = [e for e in examples if e.conjunto == "entrenamiento"]
    test = [e for e in examples if e.conjunto == "prueba"]
    return train, test


@lru_cache(maxsize=1)
def trained_classifier() -> NaiveBayesIntentClassifier:
    """Clasificador entrenado con el conjunto de entrenamiento (se cachea)."""
    train, _ = split(load_dataset())
    return NaiveBayesIntentClassifier().fit(train)
