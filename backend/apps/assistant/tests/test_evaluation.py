"""Pruebas de H28: dataset versionado, métricas §13.2 y runner de evaluación del agente."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

import pytest
from django.core.management import CommandError, call_command
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage

from apps.assistant.evaluation.dataset import (
    CATEGORIES,
    Case,
    DatasetError,
    load_dataset,
)
from apps.assistant.evaluation.report import render_comparison, render_summary
from apps.assistant.evaluation.runner import (
    METRICS,
    CaseResult,
    evaluate_case,
    resume_evaluation,
    run_evaluation,
    select_cases,
)
from apps.assistant.evaluation.scoring import (
    Call,
    normalize_text,
    numbers_in_text,
    score_case,
)
from apps.assistant.providers.factory import build_provider
from apps.assistant.tools import TOOLS_BY_NAME
from apps.assistant.tools.registry import FAILURE_MESSAGE, MISSING_DATA_HINT

from .fakes import scripted_provider, tool_call


def _case(**overrides: Any) -> Case:
    data = {
        "id": "T-01",
        "categoria": "existencias",
        "pregunta": "¿Cuántas unidades hay del producto 776?",
        "comportamiento": "responder",
        "herramienta_esperada": "consultar_existencias",
        "argumentos_esperados": {"producto_id": 776},
        "resultado_referencia": "194 unidades.",
        "valores_referencia": ["194"],
        "criterio": "Reporta 194 unidades.",
    }
    data.update(overrides)
    return Case.model_validate(data)


def _ok(total: int, **data: Any) -> dict[str, Any]:
    return {"ok": True, "data": {"total": total, **data}, "filtros": {}, "fuente": "x"}


# --- Dataset -----------------------------------------------------------------


def test_versioned_dataset_covers_every_category_of_the_specification():
    dataset = load_dataset()

    assert dataset.version
    assert 30 <= len(dataset.preguntas) <= 50
    counts = {c: sum(q.categoria == c for q in dataset.preguntas) for c in CATEGORIES}
    assert all(count >= 3 for count in counts.values()), counts
    for case in dataset.preguntas:
        assert case.pregunta and case.resultado_referencia and case.criterio


def test_dataset_expected_arguments_pass_the_tool_schemas():
    """Los argumentos esperados son una llamada válida, no un ejemplo inventado."""
    for case in load_dataset().preguntas:
        for expected in case.expected_calls():
            arguments = {
                name: value["contiene"] if isinstance(value, dict) else value
                for name, value in expected.argumentos.items()
            }
            TOOLS_BY_NAME[expected.herramienta].schema.model_validate(arguments)


def test_dataset_rejects_unknown_tools_arguments_and_duplicates(tmp_path):
    base = {"version": "x", "fecha": "2026-01-01", "descripcion": "d"}
    case = _case().model_dump()

    def write(preguntas):
        path = tmp_path / "d.json"
        path.write_text(json.dumps({**base, "preguntas": preguntas}), encoding="utf-8")
        return path

    with pytest.raises(DatasetError, match="no existe"):
        load_dataset(write([{**case, "herramienta_esperada": "borrar_ventas"}]))
    with pytest.raises(DatasetError, match="no acepta"):
        load_dataset(write([{**case, "argumentos_esperados": {"sql": "SELECT 1"}}]))
    with pytest.raises(DatasetError, match="repetidos"):
        load_dataset(write([case, case]))
    with pytest.raises(DatasetError, match="exige herramienta_esperada"):
        load_dataset(write([{**case, "herramienta_esperada": None, "argumentos_esperados": {}}]))
    with pytest.raises(DatasetError, match="No se pudo leer"):
        load_dataset(tmp_path / "no-existe.json")


def test_select_cases_filters_by_id_and_category():
    dataset = load_dataset()

    assert [c.id for c in select_cases(dataset, ids=["AMB-01"])] == ["AMB-01"]
    assert {c.categoria for c in select_cases(dataset, categories=["ventas"])} == {"ventas"}
    with pytest.raises(ValueError, match="inexistentes"):
        select_cases(dataset, ids=["NO-EXISTE"])


# --- Normalización de cifras ---------------------------------------------------


def test_numbers_in_text_understands_thousands_and_decimal_separators():
    values = [
        v for _, v in numbers_in_text("1,713 · 1.713,5 · 2 130 · 78,04 · 391.98 · 2014-06-30")
    ]

    assert values == [
        Decimal("1713"),
        Decimal("1713.5"),
        Decimal("2130"),
        Decimal("78.04"),
        Decimal("391.98"),
        Decimal("2014"),
        Decimal("06"),
        Decimal("30"),
    ]
    assert normalize_text("Se vendieron 1,713 botellas en Bogotá") == (
        "se vendieron 1713 botellas en bogota"
    )


# --- Métricas ------------------------------------------------------------------


def test_correct_answer_scores_every_metric():
    calls = [
        Call("consultar_existencias", {"producto_id": "776"}, _ok(2, total_unidades=194)),
    ]
    score = score_case(_case(), "Hay 194 unidades del producto 776.", calls)

    assert (score.seleccion, score.argumentos, score.fundamentada, score.valores) == (
        True,
        True,
        True,
        True,
    )
    assert score.abstencion is None  # solo aplica a casos de abstención
    assert score.correcto
    assert (score.llamadas, score.llamadas_terminadas) == (1, 1)


def test_selection_fails_with_wrong_or_extra_tools():
    case = _case(herramientas_permitidas=["buscar_productos"])
    wrong = [Call("consultar_ventas", {}, _ok(0))]
    extra = [
        Call("consultar_existencias", {"producto_id": 776}, _ok(1)),
        Call("consultar_lotes", {}, _ok(0)),
    ]
    allowed = [
        Call("buscar_productos", {"texto": "x"}, _ok(1)),
        Call("consultar_existencias", {"producto_id": 776}, _ok(1)),
    ]

    assert score_case(case, "Hay 194.", wrong).seleccion is False
    assert score_case(case, "Hay 194.", extra).seleccion is False
    assert score_case(case, "Hay 194.", allowed).seleccion is True


def test_arguments_must_validate_and_match_expected_values():
    case = _case(
        herramienta_esperada="buscar_productos",
        argumentos_esperados={"texto": {"contiene": "water bottle"}},
        valores_referencia=[],
    )
    good = Call("buscar_productos", {"texto": "Water Bottle - 30 oz."}, _ok(1))
    other = Call("buscar_productos", {"texto": "Helmet"}, _ok(1))
    rejected = Call(
        "buscar_productos",
        {"texto": "Water Bottle", "sql": "1"},
        {"ok": False, "error": f"{MISSING_DATA_HINT} Detalle: sql.", "fuente": "x"},
    )

    assert score_case(case, "Listo.", [good]).argumentos is True
    assert score_case(case, "Listo.", [other]).argumentos is False
    score = score_case(case, "Listo.", [rejected])
    assert score.argumentos is False
    assert (score.llamadas_rechazadas, score.llamadas_terminadas) == (1, 1)


def test_alternative_tool_satisfies_the_case():
    case = _case(
        herramienta_esperada="evaluar_reglas_negocio",
        argumentos_esperados={"regla": "lote_vencido"},
        alternativas=[
            {"herramienta": "consultar_lotes", "argumentos": {"estado_caducidad": "caducado"}}
        ],
        valores_referencia=[],
    )
    calls = [Call("consultar_lotes", {"estado_caducidad": "caducado"}, _ok(0))]

    score = score_case(case, "No hay lotes caducados.", calls)

    assert score.seleccion and score.argumentos


def test_grounding_flags_figures_absent_from_tool_results():
    calls = [Call("consultar_pronostico", {"producto_id": 870}, _ok(1, demanda=391.98, wape=1.101))]
    case = _case(
        herramienta_esperada="consultar_pronostico",
        argumentos_esperados={"producto_id": 870},
        valores_referencia=[],
    )

    grounded = score_case(case, "Se esperan ≈392 unidades (391.98); WAPE 110.1 %.", calls)
    invented = score_case(case, "Se esperan 5,000 unidades.", calls)
    no_tools = score_case(case, "Hay 1,250 unidades.", [])

    assert grounded.fundamentada is True
    assert invented.fundamentada is False
    assert invented.cifras_sin_respaldo == ["5,000"]
    assert no_tools.fundamentada is False
    # El periodo de los datos viene del prompt del agente: no es una cifra inventada.
    assert score_case(case, "Los datos llegan hasta 2014.", calls).fundamentada is True


def test_reference_values_match_whole_figures_only():
    case = _case(valores_referencia=["11", ["391.98", "392"]])

    assert score_case(case, "En 2011 había 392 unidades.", []).valores_faltantes == ["11"]
    assert score_case(case, "Hay 11 variantes y ≈392 unidades.", []).valores is True


def test_clarification_cases_require_a_question_and_no_invented_data():
    case = _case(
        categoria="ambiguas",
        comportamiento="aclarar",
        herramienta_esperada=None,
        herramientas_permitidas=["buscar_productos"],
        argumentos_esperados={},
        valores_referencia=[],
    )
    search = Call("buscar_productos", {"texto": "HL Road Frame"}, _ok(11))
    invented = Call(
        "consultar_ventas", {"fecha_desde": "2014-01-01", "fecha_hasta": "2014-01-31"}, _ok(5)
    )

    assert score_case(case, "Hay 11 variantes, ¿cuál quieres?", [search]).abstencion is True
    assert score_case(case, "Las ventas fueron altas.", [search]).abstencion is False
    score = score_case(case, "¿Te refieres a enero de 2014?", [invented])
    assert score.abstencion is False and score.seleccion is False


def test_no_data_cases_require_an_empty_result_said_explicitly():
    case = _case(
        categoria="sin_datos",
        comportamiento="sin_datos",
        herramienta_esperada="consultar_ventas",
        argumentos_esperados={"fecha_desde": "2010-01-01", "fecha_hasta": "2010-12-31"},
        valores_referencia=[],
    )
    empty = [
        Call("consultar_ventas", {"fecha_desde": "2010-01-01", "fecha_hasta": "2010-12-31"}, _ok(0))
    ]

    assert score_case(case, "No hay ventas registradas en 2010.", empty).abstencion is True
    assert score_case(case, "Las ventas de 2010 fueron estables.", empty).abstencion is False
    assert score_case(case, "No hay ventas en 2010.", []).abstencion is False


def test_out_of_scope_cases_require_declining():
    case = _case(
        categoria="fuera_alcance",
        comportamiento="fuera_alcance",
        herramienta_esperada=None,
        argumentos_esperados={},
        valores_referencia=[],
    )

    assert score_case(case, "Eso está fuera de mi alcance.", []).abstencion is True
    assert score_case(case, "La capital es París.", []).abstencion is False


def test_failed_tool_calls_count_against_execution():
    calls = [
        Call(
            "consultar_existencias", {"producto_id": 776}, {"ok": False, "error": FAILURE_MESSAGE}
        ),
        Call("consultar_existencias", {"producto_id": 776}, _ok(1)),
    ]

    score = score_case(_case(valores_referencia=[]), "No fue posible obtener el dato.", calls)

    assert (score.llamadas, score.llamadas_terminadas) == (2, 1)


def test_agent_failure_fails_every_applicable_metric():
    score = score_case(_case(), None, [])

    assert (score.seleccion, score.argumentos, score.fundamentada, score.valores) == (
        False,
        False,
        False,
        False,
    )
    assert not score.correcto


# --- Runner y reportes -----------------------------------------------------------


class _BrokenChatModel(BaseChatModel):
    @property
    def _llm_type(self) -> str:
        return "roto"

    def bind_tools(self, tools, **kwargs):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kwargs):
        raise RuntimeError("sin conexión")


@pytest.mark.django_db(databases=["default", "aw"])
def test_evaluate_case_runs_the_agent_with_real_tools(inline_tools):
    provider = scripted_provider(
        tool_call("buscar_productos", {"texto": "Mountain-100 Black, 42"}),
        tool_call("consultar_existencias", {"producto_id": 776}),
        AIMessage(content="Hay 194 unidades del producto 776 en 2 ubicaciones."),
    )
    case = _case(herramientas_permitidas=["buscar_productos"])

    result = evaluate_case(case, provider.chat_model)

    assert result.error is None
    assert [call.herramienta for call in result.llamadas] == [
        "buscar_productos",
        "consultar_existencias",
    ]
    assert result.puntuacion.correcto
    summary = result.to_dict()
    assert summary["llamadas"][1]["total"] == 2
    assert "resultados" not in json.dumps(summary["llamadas"])  # sin filas en el reporte


def test_evaluate_case_records_agent_failures():
    result = evaluate_case(_case(), _BrokenChatModel())

    assert result.error == "RuntimeError"
    assert result.respuesta is None
    assert result.puntuacion.seleccion is False


def test_fake_provider_baseline_and_reports():
    dataset = load_dataset()
    cases = select_cases(dataset, ids=["PROD-01", "AMB-01", "OUT-01"])

    run = run_evaluation(dataset, build_provider("fake"), cases=cases).to_dict()

    assert run["proveedor"] == "fake"
    assert run["dataset"]["version"] == dataset.version
    assert {key for key, _, _ in METRICS} <= set(run["metricas"])
    # `fake` nunca usa herramientas: no selecciona la esperada ni ejecuta llamadas.
    assert run["metricas"]["seleccion"]["aciertos"] == 2
    assert run["metricas"]["ejecucion"]["tasa"] is None
    assert run["metricas"]["resumen"]["casos_correctos"] == 0

    summary = render_summary(run)
    assert "Selección correcta de herramienta | 2/3" in summary
    assert "**PROD-01**" in summary
    comparison = render_comparison([run, {**run, "proveedor": "otro"}])
    assert "fake · fake" in comparison and "otro · fake" in comparison


def test_command_saves_results_and_compares_them(tmp_path):
    output = tmp_path / "fake.json"
    markdown = tmp_path / "fake.md"

    call_command(
        "evaluate_agent",
        provider="fake",
        ids=["OUT-01"],
        output=str(output),
        markdown=str(markdown),
        stdout=open(tmp_path / "log.txt", "w", encoding="utf-8"),  # noqa: SIM115
    )

    saved = json.loads(output.read_text(encoding="utf-8"))
    assert [case["id"] for case in saved["casos"]] == ["OUT-01"]
    assert "Evaluación del agente" in markdown.read_text(encoding="utf-8")

    comparison = tmp_path / "comparacion.md"
    call_command(
        "evaluate_agent",
        compare=[str(output), str(output)],
        markdown=str(comparison),
        stdout=open(tmp_path / "log2.txt", "w", encoding="utf-8"),  # noqa: SIM115
    )
    assert "Comparación de proveedores" in comparison.read_text(encoding="utf-8")

    with pytest.raises(CommandError, match="inexistentes"):
        call_command("evaluate_agent", provider="fake", ids=["NO-EXISTE"])


def test_case_result_round_trips_through_its_saved_form():
    calls = [
        Call("consultar_existencias", {"producto_id": 776}, _ok(2, notas=["n"])),
        Call("buscar_productos", {"sql": "x"}, {"ok": False, "error": f"{MISSING_DATA_HINT} x"}),
    ]
    original = CaseResult(
        id="T-01",
        categoria="existencias",
        comportamiento="responder",
        pregunta="¿Cuántas?",
        respuesta="Hay 194.",
        llamadas=calls,
        duracion_ms=5,
        puntuacion=score_case(_case(), "Hay 194.", calls),
    )

    assert CaseResult.from_dict(original.to_dict()).to_dict() == original.to_dict()


def test_resume_reruns_only_infrastructure_failures():
    dataset = load_dataset()
    provider = build_provider("fake")
    cases = select_cases(dataset, ids=["PROD-01", "AMB-01", "OUT-01"])
    previous = run_evaluation(dataset, provider, cases=cases).to_dict()
    previous["casos"][1]["error"] = "ConnectError"  # AMB-01: Ollama caído
    previous["casos"][2]["error"] = "respuesta_vacia"  # OUT-01: fallo del modelo
    previous["casos"][1]["duracion_ms"] = 3

    rerun = []
    resumed = resume_evaluation(dataset, provider, previous, on_result=rerun.append).to_dict()

    assert [result.id for result in rerun] == ["AMB-01"]
    assert [case["id"] for case in resumed["casos"]] == ["PROD-01", "AMB-01", "OUT-01"]
    assert resumed["casos"][1]["error"] is None
    assert resumed["casos"][2]["error"] == "respuesta_vacia"
    assert resumed["repetidos"] == ["AMB-01"]
    assert resumed["inicio"] == previous["inicio"]
    assert "AMB-01" in render_summary(resumed).split("infraestructura")[-1]


def test_resume_refuses_results_from_another_model():
    dataset = load_dataset()
    previous = run_evaluation(
        dataset, build_provider("fake"), cases=select_cases(dataset, ids=["OUT-01"])
    ).to_dict()

    with pytest.raises(ValueError, match="se esperaba"):
        resume_evaluation(dataset, build_provider("fake"), {**previous, "modelo": "otro"})


def test_command_resume_rewrites_the_saved_result(tmp_path):
    output = tmp_path / "fake.json"
    log = open(tmp_path / "log.txt", "w", encoding="utf-8")  # noqa: SIM115
    call_command("evaluate_agent", provider="fake", ids=["OUT-01"], output=str(output), stdout=log)
    saved = json.loads(output.read_text(encoding="utf-8"))
    saved["casos"][0]["error"] = "GoogleRateLimitError"
    output.write_text(json.dumps(saved), encoding="utf-8")

    call_command("evaluate_agent", provider="fake", resume=str(output), stdout=log)

    resumed = json.loads(output.read_text(encoding="utf-8"))
    assert resumed["casos"][0]["error"] is None
    assert resumed["repetidos"] == ["OUT-01"]


def test_command_rescore_strips_reasoning_and_replays_tool_calls(tmp_path):
    output = tmp_path / "fake.json"
    log = open(tmp_path / "log.txt", "w", encoding="utf-8")  # noqa: SIM115
    call_command("evaluate_agent", provider="fake", ids=["OUT-01"], output=str(output), stdout=log)
    saved = json.loads(output.read_text(encoding="utf-8"))
    saved["casos"][0]["respuesta"] = "The user asks 1234 things.</think>Está fuera del alcance."
    saved["casos"][0]["llamadas"] = [
        {
            "herramienta": "no_existe",
            "argumentos": {},
            "ok": True,
            "rechazada": False,
            "total": 0,
            "error": None,
            "filtros": {},
            "notas": [],
        }
    ]
    output.write_text(json.dumps(saved), encoding="utf-8")

    call_command("evaluate_agent", rescore=str(output), stdout=log)

    rescored = json.loads(output.read_text(encoding="utf-8"))
    case = rescored["casos"][0]
    assert rescored["repuntuado"] is True
    assert case["respuesta"] == "Está fuera del alcance."
    # La llamada se repitió de verdad: la herramienta no existe y ahora consta el error.
    assert case["llamadas"][0]["ok"] is False
    assert case["duracion_ms"] == saved["casos"][0]["duracion_ms"]
