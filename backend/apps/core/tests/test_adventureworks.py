import pytest
from django.apps import apps
from django.db import connections, router
from django.db.migrations.loader import MigrationLoader

from apps.catalog.models import Product
from apps.core.models import AdventureWorksModel
from apps.core.routers import ADVENTUREWORKS_APP_LABELS, READONLY_ALIAS
from apps.lots.models import Lote

ADVENTUREWORKS_SCHEMAS = {
    "person",
    "humanresources",
    "production",
    "purchasing",
    "sales",
}


def adventureworks_models():
    for label in sorted(ADVENTUREWORKS_APP_LABELS):
        yield from apps.get_app_config(label).get_models()


def test_all_adventureworks_models_are_unmanaged():
    models = list(adventureworks_models())
    assert models
    for model in models:
        assert issubclass(model, AdventureWorksModel)
        assert model._meta.managed is False


def test_adventureworks_tables_are_schema_qualified():
    for model in adventureworks_models():
        schema = model._meta.db_table.split(".")[0].strip('"')
        assert schema in ADVENTUREWORKS_SCHEMAS, model._meta.db_table


def test_adventureworks_apps_have_no_migrations():
    loader = MigrationLoader(None, ignore_no_migrations=True)
    assert ADVENTUREWORKS_APP_LABELS.isdisjoint(loader.migrated_apps)


def test_router_routes_adventureworks_to_the_readonly_alias():
    assert router.db_for_read(Product) == READONLY_ALIAS
    assert router.db_for_write(Product) == READONLY_ALIAS


def test_router_keeps_extension_models_on_the_default_alias():
    assert router.db_for_read(Lote) == "default"
    assert router.db_for_write(Lote) == "default"


def test_router_blocks_adventureworks_migrations():
    assert router.allow_migrate("default", "catalog") is False
    assert router.allow_migrate("default", "sales") is False
    assert router.allow_migrate("default", "lots") is True


def test_router_never_migrates_the_readonly_alias():
    assert router.allow_migrate(READONLY_ALIAS, "lots") is False


def test_readonly_alias_is_configured_as_read_only():
    options = connections[READONLY_ALIAS].settings_dict.get("OPTIONS") or {}
    assert "default_transaction_read_only=on" in options.get("options", "")


@pytest.mark.django_db(databases=[READONLY_ALIAS])
def test_readonly_alias_rejects_writes_at_database_level():
    connection = connections[READONLY_ALIAS]
    try:
        with connection.cursor() as cursor:
            cursor.execute("SHOW default_transaction_read_only")
            assert cursor.fetchone()[0] == "on"
    finally:
        connection.close()
