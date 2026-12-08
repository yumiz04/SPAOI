"""Enrutamiento de base de datos entre AdventureWorks y el esquema ``app``.

AdventureWorks y las tablas propias viven en la misma base PostgreSQL, pero se
acceden con roles distintos: ``aw_reader`` (solo lectura) para los esquemas
originales y ``app_user`` para el esquema ``app``. Este router garantiza que
ningún modelo de AdventureWorks termine en la conexión de escritura y que
ninguna migración intente administrar sus tablas.
"""

from __future__ import annotations

from typing import Any

from django.db import models

ADVENTUREWORKS_APP_LABELS = frozenset(
    {
        "catalog",
        "inventory",
        "purchasing",
        "sales",
        "suppliers",
    }
)

READONLY_ALIAS = "aw"


def _is_adventureworks(model_or_instance: Any) -> bool:
    model = model_or_instance if isinstance(model_or_instance, type) else type(model_or_instance)
    if getattr(model, "_adventureworks", False):
        return True
    meta = getattr(model, "_meta", None)
    return bool(meta and meta.app_label in ADVENTUREWORKS_APP_LABELS)


class AdventureWorksRouter:
    """Separa las lecturas de AdventureWorks y bloquea sus migraciones."""

    def db_for_read(self, model: type[models.Model], **hints: Any) -> str | None:
        if _is_adventureworks(model):
            return READONLY_ALIAS
        return None

    def db_for_write(self, model: type[models.Model], **hints: Any) -> str | None:
        # La conexión `aw` es de solo lectura: cualquier intento de escritura
        # falla en PostgreSQL en lugar de escribir con el rol de la aplicación.
        if _is_adventureworks(model):
            return READONLY_ALIAS
        return None

    def allow_relation(self, obj1: Any, obj2: Any, **hints: Any) -> bool | None:
        # Impide relaciones ORM entre una fila de AdventureWorks y una del
        # esquema `app`: no comparten alias ni ciclo de vida.
        if _is_adventureworks(obj1) != _is_adventureworks(obj2):
            return False
        return None

    def allow_migrate(
        self,
        db: str,
        app_label: str,
        model_name: str | None = None,
        **hints: Any,
    ) -> bool | None:
        # La conexión `aw` es de solo lectura: no se migra nada en ella.
        if db == READONLY_ALIAS:
            return False
        if _is_adventureworks(hints.get("model", app_label)):
            return False
        if app_label in ADVENTUREWORKS_APP_LABELS:
            return False
        return None
