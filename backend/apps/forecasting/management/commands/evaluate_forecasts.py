"""Compara el pronóstico ingenuo y los promedios móviles con meses reservados (H24)."""

from __future__ import annotations

from datetime import date

from django.core.management.base import BaseCommand, CommandError

from apps.forecasting.services import COMPARED_WINDOWS, DEFAULT_HOLDOUT, compare_methods


def _fmt(value) -> str:
    return "n/d" if value is None else f"{value:.4f}"


class Command(BaseCommand):
    help = "Evalúa MAE, RMSE y WAPE de cada método sobre los últimos meses reservados."

    def add_arguments(self, parser):
        parser.add_argument("--holdout", type=int, default=DEFAULT_HOLDOUT)
        parser.add_argument(
            "--windows",
            default=",".join(str(w) for w in COMPARED_WINDOWS),
            help="Ventanas del promedio móvil separadas por coma.",
        )
        parser.add_argument("--date", help="Fecha de corte AAAA-MM-DD.")

    def handle(self, *args, **options):
        try:
            cutoff = date.fromisoformat(options["date"]) if options["date"] else None
            windows = [int(w) for w in options["windows"].split(",") if w.strip()]
        except ValueError as exc:
            raise CommandError("Fecha o ventanas con formato no válido.") from exc
        if options["holdout"] < 1 or any(w < 1 for w in windows):
            raise CommandError("--holdout y las ventanas deben ser al menos 1.")
        result = compare_methods(cutoff=cutoff, holdout=options["holdout"], windows=windows)
        self.stdout.write(
            f"Meses reservados {result.desde} a {result.hasta} (corte {result.fecha_corte}), "
            f"{result.productos} productos."
        )
        self.stdout.write(f"{'método':<16}{'ventana':>8}{'MAE':>12}{'RMSE':>12}{'WAPE':>10}")
        for row in result.metodos:
            m = row["metricas"] or {}
            self.stdout.write(
                f"{row['metodo']:<16}{row['ventana'] or '-':>8}{_fmt(m.get('mae')):>12}"
                f"{_fmt(m.get('rmse')):>12}{_fmt(m.get('wape')):>10}"
            )
        if result.mejor:
            best = result.mejor
            window = f" (ventana {best['ventana']})" if best["ventana"] else ""
            self.stdout.write(f"Menor WAPE: {best['metodo']}{window}.")
