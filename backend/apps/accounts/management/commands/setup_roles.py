"""Crea o actualiza los grupos de rol con sus permisos.

Es idempotente: se puede ejecutar en cada arranque del backend. Si falta
algún permiso (por ejemplo, porque no se han aplicado las migraciones),
aborta con un mensaje claro en lugar de dejar roles incompletos.
"""

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.roles import ROLE_PERMISSIONS, ROLES


class Command(BaseCommand):
    help = "Crea o actualiza los grupos administrador, encargado y analista."

    def handle(self, *args, **options):
        resolved: dict[str, set[Permission]] = {}
        missing: list[str] = []

        for role, codenames in ROLE_PERMISSIONS.items():
            permissions: set[Permission] = set()
            for qualified in codenames:
                app_label, codename = qualified.split(".", 1)
                try:
                    permissions.add(
                        Permission.objects.get(
                            content_type__app_label=app_label,
                            codename=codename,
                        )
                    )
                except Permission.DoesNotExist:
                    missing.append(qualified)
            resolved[role] = permissions

        if missing:
            raise CommandError(
                "Faltan permisos; ejecuta `python manage.py migrate` primero: "
                + ", ".join(sorted(missing))
            )

        for role in ROLES:
            group, created = Group.objects.get_or_create(name=role)
            group.permissions.set(resolved[role])
            action = "creada" if created else "actualizada"
            self.stdout.write(
                self.style.SUCCESS(f"Rol {role} {action} ({len(resolved[role])} permisos).")
            )
