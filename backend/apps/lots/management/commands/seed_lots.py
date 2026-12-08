"""Comando de demostración para registrar lotes de ejemplo.

Es idempotente: actualiza los lotes ``DEMO-*`` por su clave natural
(``product_id``, ``location_id``, ``codigo_lote``) en lugar de duplicarlos. Las
fechas se calculan respecto a hoy para que la demo siempre muestre lotes
próximos a caducar, uno ya caducado y uno sin fecha registrada (nunca se infiere
la caducidad). Al terminar genera las alertas de caducidad, salvo que se indique
``--skip-alerts``.
"""

from __future__ import annotations

from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.alerts.services import generate_expiry_alerts
from apps.catalog.selectors import product_exists
from apps.inventory.selectors import location_exists
from apps.lots.models import Lote

DEMO_PREFIX = "DEMO-"

# (producto, ubicación, código, días desde el ingreso, vida útil en días, cantidad)
# La caducidad es ``ingreso + vida útil``; ``None`` significa «sin registrar».
DEMO_LOTS = (
    (776, 7, "DEMO-776-07-A", 40, 45, 12),  # caduca en 5 días
    (776, 60, "DEMO-776-60-A", 10, 60, 8),  # caduca en 50 días
    (870, 7, "DEMO-870-07-A", 60, 58, 3),  # caducado hace 2 días
    (870, 7, "DEMO-870-07-B", 30, 40, 6),  # caduca en 10 días
    (1, 50, "DEMO-0001-50-A", 20, 40, 100),  # caduca en 20 días
    (853, 7, "DEMO-853-07-A", 15, None, 20),  # sin caducidad registrada
)


class Command(BaseCommand):
    help = "Registra lotes de demostración y, si se quiere, sus alertas de caducidad."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Borra los lotes DEMO-* existentes antes de recrearlos.",
        )
        parser.add_argument(
            "--skip-alerts",
            action="store_true",
            help="No genera alertas de caducidad después de sembrar los lotes.",
        )

    def handle(self, *args, **options):
        missing = self._missing_references()
        if missing:
            raise CommandError(
                "No se puede sembrar la demo: faltan referencias de AdventureWorks ("
                + ", ".join(sorted(missing))
                + "). Carga la base de datos con `docker compose up -d db`."
            )

        if options["reset"]:
            deleted, _ = Lote.objects.filter(codigo_lote__startswith=DEMO_PREFIX).delete()
            self.stdout.write(f"Lotes de demostración borrados: {deleted}.")

        today = timezone.localdate()
        tz = timezone.get_current_timezone()
        created = updated = 0
        for product_id, location_id, codigo, age_days, shelf_life, quantity in DEMO_LOTS:
            received = timezone.make_aware(
                datetime.combine(today - timedelta(days=age_days), time.min), tz
            )
            expires = None if shelf_life is None else received + timedelta(days=shelf_life)
            _, was_created = Lote.objects.update_or_create(
                product_id=product_id,
                location_id=location_id,
                codigo_lote=codigo,
                defaults={
                    "fecha_ingreso": received,
                    "fecha_caducidad": expires,
                    "cantidad": quantity,
                },
            )
            if was_created:
                created += 1
            else:
                updated += 1

        self.stdout.write(
            self.style.SUCCESS(f"Lotes de demostración: {created} creados, {updated} actualizados.")
        )

        if not options["skip_alerts"]:
            result = generate_expiry_alerts()
            self.stdout.write(
                self.style.SUCCESS(
                    f"Alertas de caducidad con umbral {result.threshold_days} días: "
                    f"{result.created} creadas, {result.updated} actualizadas, "
                    f"{result.unchanged} sin cambios."
                )
            )

    def _missing_references(self) -> set[str]:
        """Referencias de AdventureWorks que la demo necesita y no existen."""
        product_ids = {row[0] for row in DEMO_LOTS}
        location_ids = {row[1] for row in DEMO_LOTS}
        missing = {
            f"producto {product_id}" for product_id in product_ids if not product_exists(product_id)
        }
        missing |= {
            f"ubicación {location_id}"
            for location_id in location_ids
            if not location_exists(location_id)
        }
        return missing
