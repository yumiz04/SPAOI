import pytest
from rest_framework.test import APIClient

from apps.accounts.tests.helpers import create_user


@pytest.fixture
def client():
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def user():
    return create_user("analista")


class _InlineExecutor:
    """Ejecuta ``map`` en el hilo actual."""

    def map(self, fn, *iterables):
        return list(map(fn, *iterables))


@pytest.fixture
def inline_tools(monkeypatch):
    """Ejecuta las herramientas del agente en el hilo de la prueba.

    LangGraph ejecuta las herramientas en un pool de hilos, y cada hilo abre su
    propia conexión a la base: no vería los datos creados dentro de la
    transacción de la prueba. En producción cada consulta usa autocommit.
    """
    from contextlib import contextmanager

    @contextmanager
    def inline_executor(config=None):
        yield _InlineExecutor()

    monkeypatch.setattr("langgraph.prebuilt.tool_node.get_executor_for_config", inline_executor)
