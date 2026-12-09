"""Mide p50/p95 de la API sin LLM y de las consultas operativas (§13.5, H29).

Ejemplo::

    python manage.py measure_performance --repeticiones 30 \\
        --markdown apps/core/resultados/rendimiento.md

- **API sin LLM:** solicitudes GET de lectura con una sesión autenticada, a
  través de toda la pila de Django (middleware, autenticación, serialización),
  en el mismo proceso: no incluye red ni proxy.
- **Consultas operativas:** las herramientas del agente con argumentos
  acotados (`run_tool`), que son las consultas que usa el chat.

Todo ocurre dentro de una transacción que se revierte: el usuario temporal, su
sesión y cualquier evaluación guardada desaparecen al terminar. No se llama al
LLM, cuyo tiempo se mide aparte (§13.5).
"""

from __future__ import annotations

import math
import statistics
import time
from collections.abc import Callable
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.test import Client
from django.utils import timezone

from apps.assistant.tools.registry import run_tool

API_GOAL_MS = 1000
QUERY_GOAL_MS = 2000

API_REQUESTS: tuple[tuple[str, str], ...] = (
    ("Dashboard", "/api/dashboard/summary/"),
    ("Productos", "/api/products/?search=bike"),
    ("Detalle de producto", "/api/products/870/"),
    ("Categorías", "/api/categories/"),
    ("Existencias", "/api/inventory/?product_id=870"),
    ("Ubicaciones", "/api/locations/"),
    (
        "Movimientos",
        "/api/movements/?product_id=870&date_from=2014-04-01&date_to=2014-04-30",
    ),
    ("Ventas", "/api/sales/?date_from=2014-01-01&date_to=2014-03-31"),
    ("Tendencia de ventas", "/api/sales/trend/?date_from=2014-01-01&date_to=2014-06-30"),
    ("Órdenes de compra", "/api/purchase-orders/?pending=true"),
    ("Proveedores", "/api/suppliers/"),
    ("Riesgos", "/api/risks/"),
    ("Pronósticos", "/api/forecasts/"),
    ("Hallazgos de reglas", "/api/rules/findings/"),
    ("Lotes", "/api/lots/"),
)

# Mismos argumentos que el dataset de evaluación del agente (H28).
TOOL_QUERIES: tuple[tuple[str, dict], ...] = (
    ("buscar_productos", {"categoria_id": 1}),
    ("consultar_existencias", {"producto_id": 870}),
    (
        "consultar_movimientos",
        {"producto_id": 1, "fecha_desde": "2014-05-01", "fecha_hasta": "2014-05-31"},
    ),
    ("consultar_ventas", {"fecha_desde": "2014-01-01", "fecha_hasta": "2014-03-31"}),
    ("consultar_ordenes_compra", {"pendientes": True}),
    ("consultar_proveedores", {"activo": False}),
    ("evaluar_riesgo_desabasto", {"producto_id": 870}),
    (
        "evaluar_reglas_negocio",
        {"regla": "orden_compra_atrasada", "fecha_referencia": "2014-06-30"},
    ),
    ("consultar_pronostico", {"producto_id": 870}),
)


def percentile(values: list[float], pct: float) -> float:
    """Percentil por rango más cercano (sin interpolar)."""
    ordered = sorted(values)
    rank = max(math.ceil(pct / 100 * len(ordered)), 1)
    return ordered[rank - 1]


def _timed(action: Callable[[], bool], repetitions: int) -> tuple[list[float], bool]:
    action()  # calentamiento: conexiones y cachés de consulta
    durations, ok = [], True
    for _ in range(repetitions):
        started = time.perf_counter()
        ok = action() and ok
        durations.append((time.perf_counter() - started) * 1000)
    return durations, ok


def _row(name: str, durations: list[float], ok: bool, goal: int) -> dict:
    p95 = percentile(durations, 95)
    return {
        "nombre": name,
        "p50": statistics.median(durations),
        "p95": p95,
        "max": max(durations),
        "ok": ok,
        "cumple": ok and p95 < goal,
    }


def _table(title: str, rows: list[dict], goal: int) -> list[str]:
    lines = [
        f"### {title} (meta p95 < {goal} ms)",
        "",
        "| Medición | p50 ms | p95 ms | máx ms | Cumple |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        verdict = "sí" if row["cumple"] else ("no" if row["ok"] else "error")
        lines.append(
            f"| {row['nombre']} | {row['p50']:.1f} | {row['p95']:.1f} | "
            f"{row['max']:.1f} | {verdict} |"
        )
    overall = percentile([row["p95"] for row in rows], 100)
    lines += ["", f"Peor p95: {overall:.1f} ms.", ""]
    return lines


class Command(BaseCommand):
    help = "Mide p50/p95 de la API sin LLM y de las consultas operativas (§13.5)."

    def add_arguments(self, parser):
        parser.add_argument("--repeticiones", type=int, default=30)
        parser.add_argument("--markdown", help="Guarda el reporte en este archivo.")

    def handle(self, *args, **options):
        repetitions = options["repeticiones"]
        if repetitions < 1:
            raise CommandError("--repeticiones debe ser al menos 1.")
        with transaction.atomic():
            api_rows, query_rows = self._measure(repetitions)
            transaction.set_rollback(True)

        report = "\n".join(
            [
                "## Rendimiento sin LLM (§13.5)",
                "",
                f"Medido el {timezone.now():%Y-%m-%d %H:%M} con {repetitions} repeticiones "
                "por medición, tras una de calentamiento.",
                "",
                *_table("API sin LLM", api_rows, API_GOAL_MS),
                *_table("Consultas operativas", query_rows, QUERY_GOAL_MS),
            ]
        )
        self.stdout.write(report)
        if options["markdown"]:
            target = Path(options["markdown"])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(report + "\n", encoding="utf-8")
            self.stdout.write(f"Guardado en {target}")

    @staticmethod
    def _measure(repetitions: int) -> tuple[list[dict], list[dict]]:
        user = get_user_model().objects.create_user(username="medicion-rendimiento")
        # Un host permitido: el cliente de pruebas usa ``testserver`` por defecto.
        hosts = [host for host in settings.ALLOWED_HOSTS if host and host != "*"]
        client = Client(HTTP_HOST=hosts[0] if hosts else "localhost")
        client.force_login(user)

        api_rows = []
        for name, url in API_REQUESTS:
            durations, ok = _timed(lambda url=url: client.get(url).status_code == 200, repetitions)
            api_rows.append(_row(name, durations, ok, API_GOAL_MS))

        query_rows = []
        for tool, arguments in TOOL_QUERIES:
            durations, ok = _timed(
                lambda tool=tool, arguments=arguments: run_tool(tool, arguments).ok, repetitions
            )
            query_rows.append(_row(tool, durations, ok, QUERY_GOAL_MS))
        return api_rows, query_rows
