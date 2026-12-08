"""Genera y guarda pronósticos de demanda por producto (H24)."""

from __future__ import annotations

from datetime import date

from django.core.management.base import BaseCommand, CommandError

from apps.forecasting.methods import MOVING_AVERAGE, NAIVE
from apps.forecasting.services import (
    DEFAULT_HOLDOUT,
    DEFAULT_HORIZON_DAYS,
    DEFAULT_WINDOW,
    MAX_HORIZON_DAYS,
    MAX_WINDOW,
    generate_forecasts,
)


class Command(BaseCommand):
    help = "Pronostica la demanda por producto y la guarda en app_pronostico (salvo --dry-run)."

    def add_arguments(self, parser):
        parser.add_argument("--method", choices=[MOVING_AVERAGE, NAIVE], default=MOVING_AVERAGE)
        parser.add_argument(
            "--window", type=int, default=DEFAULT_WINDOW, help="Meses del promedio móvil."
        )
        parser.add_argument(
            "--horizon", type=int, default=DEFAULT_HORIZON_DAYS, help="Días hacia adelante."
        )
        parser.add_argument(
            "--date", help="Fecha de corte AAAA-MM-DD (por defecto, el último día con ventas)."
        )
        parser.add_argument("--product", type=int, help="Limita a un producto.")
        parser.add_argument(
            "--holdout", type=int, default=DEFAULT_HOLDOUT, help="Meses reservados para evaluar."
        )
        parser.add_argument("--dry-run", action="store_true", help="Calcula sin guardar.")

    def handle(self, *args, **options):
        try:
            cutoff = date.fromisoformat(options["date"]) if options["date"] else None
        except ValueError as exc:
            raise CommandError("--date debe tener el formato AAAA-MM-DD.") from exc
        if not 1 <= options["window"] <= MAX_WINDOW:
            raise CommandError(f"--window debe estar entre 1 y {MAX_WINDOW}.")
        if not 1 <= options["horizon"] <= MAX_HORIZON_DAYS:
            raise CommandError(f"--horizon debe estar entre 1 y {MAX_HORIZON_DAYS}.")
        if options["holdout"] < 1:
            raise CommandError("--holdout debe ser al menos 1.")
        report = generate_forecasts(
            product_id=options["product"],
            method=options["method"],
            window=options["window"],
            horizon_days=options["horizon"],
            cutoff=cutoff,
            holdout=options["holdout"],
            persist=not options["dry_run"],
        )
        window = "" if report.ventana is None else f" de {report.ventana} meses"
        self.stdout.write(
            f"Corte {report.fecha_corte} ({report.metodo}{window}, horizonte "
            f"{report.horizonte_dias} días): {len(report.pronosticos)} pronósticos y "
            f"{len(report.omitidos)} productos omitidos."
        )
        self.stdout.write("Guardados." if report.persistido else "Sin guardar (--dry-run).")
