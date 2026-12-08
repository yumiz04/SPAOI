"""Configuración común de pytest para todo el backend."""

from __future__ import annotations

import pytest
from django.db import connections


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup):
    """Cierra las conexiones antes de destruir la base de prueba.

    Las pruebas de AdventureWorks abren el alias ``aw`` (espejo de ``default``).
    Si esa conexión sigue viva, PostgreSQL rechaza el borrado de la base de
    prueba con «is being accessed by other users».
    """
    yield
    for connection in connections.all():
        connection.close()
