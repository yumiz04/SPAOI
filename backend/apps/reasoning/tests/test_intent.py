"""Pruebas de H22: clasificador bayesiano de intención y su uso como pista."""

from __future__ import annotations

import math
from collections import Counter

import pytest
from django.core.management import call_command

from apps.reasoning import services
from apps.reasoning.intent import (
    INTENTS,
    UNCLASSIFIED,
    Example,
    KeywordBaseline,
    NaiveBayesIntentClassifier,
    evaluate,
    load_dataset,
    split,
    tokenize,
    trained_classifier,
)

# --- Dataset ------------------------------------------------------------------------


def test_dataset_is_labelled_with_the_five_intents_and_both_partitions():
    examples = load_dataset()
    train, test = split(examples)

    assert len(train) + len(test) == len(examples)
    assert set(Counter(e.intencion for e in train)) == set(INTENTS)
    assert all(count >= 20 for count in Counter(e.intencion for e in train).values())
    assert Counter(e.intencion for e in test) == dict.fromkeys(INTENTS, 10)


def test_train_and_test_partitions_do_not_share_queries():
    train, test = split(load_dataset())

    assert not {e.texto for e in train} & {e.texto for e in test}


# --- Normalización y probabilidades -------------------------------------------------


def test_tokenize_lowercases_strips_accents_stopwords_and_stems():
    assert tokenize("¿Cuántas unidades hay en la ubicación 7 del almacén?") == [
        "cuant",
        "unida",
        "ubica",
        "almac",
    ]
    assert tokenize("Año de la señal") == ["año", "señal"]


def tiny_classifier() -> NaiveBayesIntentClassifier:
    texts = {
        "existencias": "stock almacen",
        "ventas": "ventas ventas cliente",
        "compras": "proveedor",
        "riesgo": "riesgo",
        "documental": "politica",
    }
    return NaiveBayesIntentClassifier().fit(
        Example(texto, intent, "entrenamiento") for intent, texto in texts.items()
    )


def test_laplace_smoothing_and_priors_follow_the_documented_formula():
    classifier = tiny_classifier()

    # Vocabulario: stock, almac, venta, clien, prove, riesg, polit → |V| = 7.
    assert len(classifier.vocabulary) == 7
    assert classifier.priors == dict.fromkeys(INTENTS, 0.2)
    # ventas: n(venta)=2, N=3 → (2 + 1) / (3 + 7).
    assert classifier.term_probability("venta", "ventas") == pytest.approx(3 / 10)
    # Término no visto en la clase: (0 + 1) / (1 + 7).
    assert classifier.term_probability("venta", "compras") == pytest.approx(1 / 8)


def test_posterior_probabilities_are_normalised_and_match_bayes_rule():
    classifier = tiny_classifier()

    prediction = classifier.predict("ventas a cliente")

    assert prediction.intencion == "ventas"
    assert prediction.terminos == ["venta", "clien"]
    assert sum(prediction.probabilidades.values()) == pytest.approx(1)
    scores = {
        intent: 0.2
        * classifier.term_probability("venta", intent)
        * classifier.term_probability("clien", intent)
        for intent in INTENTS
    }
    expected = scores["ventas"] / sum(scores.values())
    assert prediction.probabilidad == pytest.approx(expected)


def test_query_without_known_terms_returns_the_prior():
    prediction = tiny_classifier().predict("hola buenas tardes")

    assert prediction.terminos == []
    assert prediction.probabilidad == pytest.approx(0.2)
    assert all(math.isclose(p, 0.2) for p in prediction.probabilidades.values())


def test_fit_requires_every_intent():
    with pytest.raises(ValueError):
        NaiveBayesIntentClassifier().fit([Example("stock", "existencias", "entrenamiento")])


# --- Comparación con la regla base --------------------------------------------------


def test_baseline_counts_keywords_and_reports_unclassified():
    baseline = KeywordBaseline()

    assert baseline.predict("¿Qué proveedor surte la compra?") == "compras"
    assert baseline.predict("¿Hola, cómo estás?") == UNCLASSIFIED


def test_naive_bayes_beats_the_keyword_baseline_on_the_test_set():
    _, test = split(load_dataset())
    classifier = trained_classifier()

    bayes = evaluate(lambda text: classifier.predict(text).intencion, test)
    baseline = evaluate(KeywordBaseline().predict, test)

    # Valores documentados en docs/ai-evaluation/clasificador_intencion.md.
    assert (bayes.aciertos, bayes.total) == (48, 50)
    assert (baseline.aciertos, baseline.total) == (29, 50)
    assert bayes.exactitud > baseline.exactitud
    assert bayes.exactitud >= 0.9
    # La matriz de confusión suma el conjunto de prueba y su diagonal, los aciertos.
    assert sum(map(sum, bayes.matriz)) == len(test)
    assert sum(bayes.matriz[i][i] for i in range(len(INTENTS))) == bayes.aciertos


def test_evaluation_command_prints_accuracy_and_confusion_matrix(capsys):
    call_command("evaluate_intent_classifier", "--terms", "3")

    output = capsys.readouterr().out
    assert "Naive Bayes: exactitud 48/50 = 96%" in output
    assert "Regla base: exactitud 29/50 = 58%" in output
    assert "real / predicha" in output
    assert "Pista (p >= 0.6): se emite en 38/50 consultas de prueba y acierta en 38/38." in output


# --- Pista de enrutamiento ----------------------------------------------------------


def test_confident_classification_produces_a_routing_hint():
    hint = services.classify_intent("¿Cuánto vendimos de la botella en abril de 2014?")

    assert hint.intencion == "ventas"
    assert hint.confiable is True
    assert hint.probabilidad >= services.INTENT_HINT_MIN_PROBABILITY
    assert "consultar_ventas" in hint.herramientas_sugeridas
    text = services.routing_hint("¿Cuánto vendimos de la botella en abril de 2014?")
    assert "Pista de enrutamiento" in text
    assert "no es un dato" in text
    assert "obtén siempre los datos con las herramientas" in text


def test_low_confidence_produces_no_hint():
    hint = services.classify_intent("Hola")

    assert hint.confiable is False
    assert hint.herramientas_sugeridas == ()
    assert services.routing_hint("Hola") is None


def test_every_intent_suggests_registered_tools():
    from apps.assistant.tools import TOOLS

    registered = {spec.name for spec in TOOLS}
    assert set(services.INTENT_TOOLS) == set(INTENTS)
    for tools in services.INTENT_TOOLS.values():
        assert set(tools) <= registered
