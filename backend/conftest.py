"""Configuración común de pytest para todo el backend.

Las tablas de AdventureWorks no se migran (``managed = False``), así que la
sesión de pruebas las crea y siembra una sola vez desde
``apps/core/tests/aw_fixtures.py``. Los imports de Django y DRF se hacen dentro
de las fixtures: este archivo se carga antes de que pytest-django configure los
ajustes.
"""

from __future__ import annotations

import pytest
from django.db import connections


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    """Crea AdventureWorks en la base de prueba y cierra conexiones al final."""
    from apps.core.tests.aw_fixtures import (
        create_adventureworks_tables,
        seed_adventureworks,
    )

    with django_db_blocker.unblock():
        create_adventureworks_tables()
        seed_adventureworks()
    yield
    # La conexión `aw` es un espejo de `default`; si sigue abierta, PostgreSQL
    # rechaza el borrado de la base de prueba con «accessed by other users».
    for connection in connections.all():
        connection.close()


@pytest.fixture
def client():
    from rest_framework.test import APIClient

    return APIClient()


@pytest.fixture
def user():
    from apps.accounts.tests.helpers import create_user

    return create_user("analista")


@pytest.fixture
def auth_client(client, user):
    client.force_login(user)
    return client
