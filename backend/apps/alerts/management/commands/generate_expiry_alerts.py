"""Comando para generar alertas de caducidad próximas.

Se ejecuta manualmente (o desde un programador externo); no hay tareas
periódicas dentro de Django. El umbral se toma de ``EXPIRY_ALERT_DAYS`` y puede
sobreescribirse con ``--days`` para una ejecución concreta.
"""

from __future__ import annotations

from django.core.management.base import BaseCommand, CommandError

from apps.alerts.services import generate_expiry_alerts


class Command(BaseCommand):
    help = "Genera o actualiza alertas pendientes para lotes próximos a caducar."

    def add_arguments(self, parser):
        parser.add_argument(
            "--days",
            type=int,
            default=None,
            help="Umbral en días naturales (por defecto EXPIRY_ALERT_DAYS).",
        )

    def handle(self, *args, **options):
        days = options["days"]
        if days is not None and days < 0:
            raise CommandError("--days no puede ser negativo.")

        result = generate_expiry_alerts(days=days)
        self.stdout.write(
            self.style.SUCCESS(
                f"Umbral {result.threshold_days} días: {result.lots_evaluated} lotes "
                f"evaluados, {result.created} alertas creadas, {result.updated} "
                f"actualizadas, {result.unchanged} sin cambios."
            )
        )
