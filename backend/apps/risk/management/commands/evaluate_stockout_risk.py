"""Evalúa y guarda el riesgo de desabasto de todo el inventario (H23)."""

from __future__ import annotations

from collections import Counter
from datetime import date

from django.core.management.base import BaseCommand, CommandError

from apps.risk.services import evaluate_risk


class Command(BaseCommand):
    help = "Calcula el riesgo difuso por producto y ubicación y lo guarda (salvo --dry-run)."

    def add_arguments(self, parser):
        parser.add_argument(
            "--date", help="Fecha de referencia AAAA-MM-DD (por defecto, el último día con ventas)."
        )
        parser.add_argument("--product", type=int, help="Limita a un producto.")
        parser.add_argument("--location", type=int, help="Limita a una ubicación.")
        parser.add_argument("--dry-run", action="store_true", help="Calcula sin guardar.")

    def handle(self, *args, **options):
        try:
            reference = date.fromisoformat(options["date"]) if options["date"] else None
        except ValueError as exc:
            raise CommandError("--date debe tener el formato AAAA-MM-DD.") from exc
        report = evaluate_risk(
            product_id=options["product"],
            location_id=options["location"],
            reference_date=reference,
            persist=not options["dry_run"],
        )
        levels = Counter(a.nivel for a in report.evaluaciones)
        self.stdout.write(
            f"Fecha de referencia {report.fecha_referencia} (ventana {report.ventana['inicio']} "
            f"a {report.ventana['fin']}): {len(report.evaluaciones)} evaluadas "
            f"(alto {levels['alto']}, medio {levels['medio']}, bajo {levels['bajo']}) y "
            f"{len(report.no_evaluadas)} sin datos suficientes."
        )
        self.stdout.write("Guardadas." if report.persistido else "Sin guardar (--dry-run).")
