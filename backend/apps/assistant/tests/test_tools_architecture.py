"""Prueba de arquitectura de H17: las herramientas no usan el ORM ni SQL.

Analiza el código de ``apps/assistant/tools`` sin importarlo. Las herramientas
sólo pueden depender de selectores, servicios y serializers de dominio; el
acceso a datos queda en esas capas.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

import pytest

TOOLS_DIR = Path(__file__).resolve().parents[1] / "tools"
TOOL_FILES = sorted(TOOLS_DIR.glob("*.py"))

FORBIDDEN_MODULES = ("django.db", "psycopg", "psycopg2", "sqlalchemy", "sqlite3")
ALLOWED_APP_MODULES = re.compile(
    r"^apps\.\w+\.(selectors|services|serializers)$|^apps\.core\.periods$"
)
FORBIDDEN_ATTRIBUTES = {
    "objects",
    "raw",
    "extra",
    "cursor",
    "execute",
    "executemany",
    "connection",
    "connections",
    "RawSQL",
}
# Nombres sueltos que delatan acceso directo a la base de datos.
FORBIDDEN_NAMES = {"connection", "connections", "RawSQL"}
SQL_PATTERN = re.compile(
    r"\b(select\s+.+\s+from|insert\s+into|update\s+\w+\s+set|delete\s+from|drop\s+table)\b",
    re.IGNORECASE | re.DOTALL,
)


def _imports(tree: ast.AST) -> list[str]:
    modules = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            modules.append(node.module)
    return modules


def test_tool_package_is_not_empty():
    assert {path.name for path in TOOL_FILES} >= {"operational.py", "registry.py", "schemas.py"}


@pytest.mark.parametrize("path", TOOL_FILES, ids=lambda path: path.name)
def test_tools_do_not_import_orm_sql_or_models(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))

    for module in _imports(tree):
        assert not module.startswith(FORBIDDEN_MODULES), f"{path.name} importa {module}"
        assert not module.endswith(".models"), f"{path.name} importa modelos ({module})"
        if module.startswith("apps."):
            assert ALLOWED_APP_MODULES.match(module), (
                f"{path.name} importa {module}: sólo selectores, servicios o serializers"
            )


@pytest.mark.parametrize("path", TOOL_FILES, ids=lambda path: path.name)
def test_tools_do_not_touch_managers_or_raw_sql(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            assert node.attr not in FORBIDDEN_ATTRIBUTES, (
                f"{path.name}:{node.lineno} usa .{node.attr}"
            )
        if isinstance(node, ast.Name):
            assert node.id not in FORBIDDEN_NAMES, f"{path.name}:{node.lineno} usa {node.id}"
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert not SQL_PATTERN.search(node.value), f"{path.name}:{node.lineno} contiene SQL"


def test_the_check_detects_violations(tmp_path):
    """La prueba falla con código que sí accede al ORM o a SQL."""
    bad = ast.parse(
        "from django.db import connection\n"
        "from apps.catalog.models import Product\n"
        "rows = Product.objects.all()\n"
        "connection.cursor().execute('SELECT * FROM production.product')\n"
    )
    imports = _imports(bad)
    attributes = {node.attr for node in ast.walk(bad) if isinstance(node, ast.Attribute)}
    strings = [n.value for n in ast.walk(bad) if isinstance(n, ast.Constant)]

    assert any(module.startswith(FORBIDDEN_MODULES) for module in imports)
    assert any(module.endswith(".models") for module in imports)
    assert attributes & FORBIDDEN_ATTRIBUTES
    assert any(SQL_PATTERN.search(value) for value in strings if isinstance(value, str))
