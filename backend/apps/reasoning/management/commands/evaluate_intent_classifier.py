"""Compara Naive Bayes con la regla base sobre el conjunto de prueba (H22)."""

from __future__ import annotations

from django.core.management.base import BaseCommand

from apps.reasoning.intent import (
    INTENTS,
    KeywordBaseline,
    Metrics,
    evaluate,
    load_dataset,
    split,
    trained_classifier,
)
from apps.reasoning.services import INTENT_HINT_MIN_PROBABILITY


class Command(BaseCommand):
    help = "Exactitud y matriz de confusión de Naive Bayes frente a la regla base."

    def add_arguments(self, parser):
        parser.add_argument(
            "--terms", type=int, default=0, help="Muestra los N términos más característicos."
        )

    def handle(self, *args, **options):
        examples = load_dataset()
        train, test = split(examples)
        classifier = trained_classifier()
        baseline = KeywordBaseline()
        self.stdout.write(
            f"Dataset: {len(train)} de entrenamiento, {len(test)} de prueba; "
            f"vocabulario de {len(classifier.vocabulary)} términos."
        )
        self.stdout.write(
            "Priors: " + ", ".join(f"{i}={classifier.priors[i]:.3f}" for i in INTENTS)
        )
        self._report("Naive Bayes", evaluate(lambda t: classifier.predict(t).intencion, test))
        self._report("Regla base", evaluate(baseline.predict, test))

        confident = [(e, classifier.predict(e.texto)) for e in test]
        confident = [(e, p) for e, p in confident if p.probabilidad >= INTENT_HINT_MIN_PROBABILITY]
        correct = sum(p.intencion == e.intencion for e, p in confident)
        self.stdout.write(
            f"\nPista (p >= {INTENT_HINT_MIN_PROBABILITY}): se emite en {len(confident)}/"
            f"{len(test)} consultas de prueba y acierta en {correct}/{len(confident)}."
        )
        if options["terms"]:
            self.stdout.write("\nTérminos más característicos (P(t|c) / P(t|resto)):")
            for intent in INTENTS:
                terms = classifier.top_terms(intent, options["terms"])
                listed = ", ".join(f"{term} ({ratio:.1f})" for term, ratio in terms)
                self.stdout.write(f"  {intent}: {listed}")

    def _report(self, name: str, metrics: Metrics) -> None:
        self.stdout.write(
            f"\n{name}: exactitud {metrics.aciertos}/{metrics.total} = {metrics.exactitud:.0%}"
        )
        header = "real / predicha".ljust(16) + "".join(
            label[:12].rjust(14) for label in metrics.etiquetas
        )
        self.stdout.write(header)
        for intent, row in zip(INTENTS, metrics.matriz, strict=True):
            self.stdout.write(intent.ljust(16) + "".join(str(n).rjust(14) for n in row))
        for text, real, predicted in metrics.errores:
            self.stdout.write(f"  ✗ «{text}»: {real} → {predicted}")
