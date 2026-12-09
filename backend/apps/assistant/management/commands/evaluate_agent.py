"""Evalúa el agente con el dataset versionado y compara proveedores (H28).

Ejemplos::

    python manage.py evaluate_agent --provider gemini --output resultados/gemini.json
    python manage.py evaluate_agent --provider ollama --category ventas --ids AMB-01
    python manage.py evaluate_agent --compare resultados/gemini.json resultados/ollama.json
    python manage.py evaluate_agent --provider ollama --resume resultados/ollama.json
    python manage.py evaluate_agent --rescore resultados/ollama.json
"""

from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.assistant.evaluation.dataset import DEFAULT_DATASET, DatasetError, load_dataset
from apps.assistant.evaluation.report import render_comparison, render_summary
from apps.assistant.evaluation.runner import (
    rescore_evaluation,
    resume_evaluation,
    run_evaluation,
    select_cases,
)
from apps.assistant.exceptions import ProviderConfigurationError
from apps.assistant.providers.factory import SUPPORTED_PROVIDERS, build_provider


class Command(BaseCommand):
    help = "Mide selección de herramienta, argumentos, fundamentación y abstención del agente."

    def add_arguments(self, parser):
        parser.add_argument(
            "--provider",
            choices=SUPPORTED_PROVIDERS,
            help="Proveedor LLM a evaluar; por defecto, LLM_PROVIDER.",
        )
        parser.add_argument("--dataset", default=str(DEFAULT_DATASET), help="Archivo JSON.")
        parser.add_argument("--ids", nargs="*", default=[], help="Evalúa solo estos casos.")
        parser.add_argument(
            "--category", nargs="*", default=[], help="Evalúa solo estas categorías."
        )
        parser.add_argument("--output", help="Guarda el resultado completo en este JSON.")
        parser.add_argument("--markdown", help="Guarda el reporte en este archivo Markdown.")
        parser.add_argument(
            "--resume",
            metavar="RESULTADO",
            help=(
                "Repite solo los casos de un resultado guardado que fallaron por "
                "infraestructura (conexión, cuota) y lo reescribe salvo que se indique --output."
            ),
        )
        parser.add_argument(
            "--rescore",
            metavar="RESULTADO",
            help=(
                "No llama al modelo: recalcula la puntuación de un resultado guardado "
                "(quita el razonamiento de las respuestas y repite las consultas)."
            ),
        )
        parser.add_argument(
            "--compare",
            nargs="+",
            metavar="RESULTADO",
            help="No evalúa: compara resultados JSON guardados con --output.",
        )

    def handle(self, *args, **options):
        if options["compare"]:
            report = render_comparison([self._read(path) for path in options["compare"]])
        elif options["rescore"]:
            report = self._rescore(options)
        else:
            report = self._evaluate(options)
        self.stdout.write(report)
        if options["markdown"]:
            self._write(options["markdown"], report)

    def _evaluate(self, options) -> str:
        try:
            dataset = load_dataset(options["dataset"])
            cases = select_cases(dataset, ids=options["ids"], categories=options["category"])
            provider = build_provider(options["provider"])
        except (DatasetError, ValueError, ProviderConfigurationError) as exc:
            raise CommandError(str(exc)) from exc

        previous = self._read(options["resume"]) if options["resume"] else None
        if previous is not None:
            options["output"] = options["output"] or options["resume"]
            self.stdout.write(
                f"Reanudando {options['resume']} con {provider.name} · {provider.model}…"
            )
        else:
            self.stdout.write(
                f"Evaluando {len(cases)} casos del dataset v{dataset.version} con "
                f"{provider.name} · {provider.model}…"
            )

        def progress(result):
            mark = "✓" if result.puntuacion.correcto else "✗"
            tools = ", ".join(call.herramienta for call in result.llamadas) or "sin herramientas"
            self.stdout.write(f"  {mark} {result.id} ({result.duracion_ms} ms): {tools}")

        try:
            if previous is not None:
                run = resume_evaluation(dataset, provider, previous, on_result=progress)
            else:
                run = run_evaluation(dataset, provider, cases=cases, on_result=progress)
        except ValueError as exc:
            raise CommandError(str(exc)) from exc
        result = run.to_dict()
        if options["output"]:
            self._write(options["output"], json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        return "\n" + render_summary(result)

    def _rescore(self, options) -> str:
        previous = self._read(options["rescore"])
        try:
            run = rescore_evaluation(load_dataset(options["dataset"]), previous)
        except (DatasetError, ValueError) as exc:
            raise CommandError(str(exc)) from exc
        result = run.to_dict()
        output = options["output"] or options["rescore"]
        self._write(output, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        return "\n" + render_summary(result)

    @staticmethod
    def _read(path: str) -> dict:
        try:
            return json.loads(Path(path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise CommandError(f"No se pudo leer {path}: {exc}") from exc

    def _write(self, path: str, content: str) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Guardado en {target}"))
