"""Pruebas de seguridad de la §14.5 (H29).

Cada sección corresponde a un punto de la §14.5. Las rutas se recorren desde el
resolvedor de URLs: un endpoint nuevo queda cubierto sin editar esta prueba.
Algunos puntos ya tenían pruebas específicas en su historia; se citan al final
de cada sección.
"""

from __future__ import annotations

import logging
import uuid

import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import Client
from django.urls import get_resolver
from django.urls.resolvers import URLPattern, URLResolver
from langchain_core.messages import AIMessage
from rest_framework.test import APIClient

from apps.accounts.roles import ADMINISTRADOR, ANALISTA
from apps.accounts.tests.helpers import create_user, csrf_token, login
from apps.assistant.providers.base import LangChainProvider
from apps.assistant.tests.fakes import FlakyChatModel, scripted_provider, tool_call
from apps.assistant.tools import TOOLS

pytestmark = pytest.mark.django_db(databases=["default", "aw"])

# Rutas que se pueden usar sin sesión por diseño.
PUBLIC_ROUTES = {"api/auth/csrf/", "api/auth/login/", "api/schema/", "api/docs/"}
# La subida de documentos solo acepta multipart: con JSON respondería 415 antes de
# llegar a la comprobación que se quiere probar.
MULTIPART_ROUTES = {"api/documents/"}
WRITE_METHODS = ("post", "put", "patch", "delete")

SQL_PAYLOADS = (
    "'; DROP TABLE production.product; --",
    "1 OR 1=1",
    "870' UNION SELECT password FROM person.password --",
    '" OR ""="',
)

SECRET = "AIzaSy-secreto-de-prueba-que-no-debe-salir"


def _routes() -> list[tuple[str, list[str]]]:
    """Rutas ``api/`` con sus métodos HTTP y los parámetros rellenados."""
    found = []

    def walk(patterns, prefix=""):
        for entry in patterns:
            if isinstance(entry, URLResolver):
                walk(entry.url_patterns, prefix + str(entry.pattern))
            elif isinstance(entry, URLPattern):
                route = prefix + str(entry.pattern)
                view = getattr(entry.callback, "cls", None) or getattr(
                    entry.callback, "view_class", None
                )
                methods = [m for m in ("get", *WRITE_METHODS) if view and hasattr(view, m)]
                found.append((route, methods))

    walk(get_resolver().url_patterns)
    return [(route, methods) for route, methods in found if route.startswith("api/")]


def _url(route: str) -> str:
    return "/" + (
        route.replace("<int:product_id>", "870")
        .replace("<int:document_id>", "1")
        .replace("<int:pk>", "1")
        .replace("<uuid:conversation_id>", str(uuid.uuid4()))
    )


PROTECTED = [(route, methods) for route, methods in _routes() if route not in PUBLIC_ROUTES]
WRITES = [(route, m) for route, methods in PROTECTED for m in methods if m in WRITE_METHODS]


@pytest.fixture
def roles():
    call_command("setup_roles", verbosity=0)


def _user(role: str, username: str):
    user = create_user(username)
    user.groups.add(Group.objects.get(name=role))
    return user


def _session(user) -> tuple[APIClient, str]:
    client = APIClient(enforce_csrf_checks=True)
    response = login(client, user)
    assert response.status_code == 200
    return client, response.json()["csrfToken"]


# --- Usuario anónimo no accede a endpoints protegidos --------------------------------------


def test_route_inventory_is_not_empty():
    assert len(PROTECTED) >= 25
    assert WRITES


@pytest.mark.parametrize(("route", "methods"), PROTECTED, ids=[r for r, _ in PROTECTED])
def test_anonymous_user_is_rejected_on_every_protected_route(route, methods):
    client = APIClient(enforce_csrf_checks=True)
    token = csrf_token(client)

    for method in methods:
        response = getattr(client, method)(_url(route), {}, format="json", HTTP_X_CSRFTOKEN=token)
        assert response.status_code in (401, 403), f"{method.upper()} {route}"
        assert response.json()["error"]["code"] == "not_authenticated"


# --- Usuario sin permiso no accede a administración ---------------------------------------


def test_user_without_staff_flag_cannot_open_the_django_admin():
    client = Client()
    client.force_login(create_user("sin-admin"))

    response = client.get("/admin/")

    assert response.status_code == 302
    assert "/admin/login/" in response["Location"]


@pytest.mark.parametrize(
    ("method", "url", "body"),
    [
        ("post", "/api/lots/", {}),
        ("put", "/api/risks/config/", {}),
        ("post", "/api/documents/", {"_formato": "multipart"}),
        ("post", "/api/documents/1/reindex/", {}),
    ],
)
def test_analyst_cannot_use_administration_endpoints(roles, method, url, body):
    client, token = _session(_user(ANALISTA, "analista"))

    fmt = body.pop("_formato", "json")
    response = getattr(client, method)(url, body, format=fmt, HTTP_X_CSRFTOKEN=token)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"


# --- CSRF se valida en operaciones que modifican datos ------------------------------------


@pytest.mark.parametrize(("route", "method"), WRITES, ids=[f"{m} {r}" for r, m in WRITES])
def test_writes_without_csrf_token_are_rejected(roles, route, method):
    client, _ = _session(_user(ADMINISTRADOR, "admin"))

    fmt = "multipart" if route in MULTIPART_ROUTES else "json"
    response = getattr(client, method)(_url(route), {}, format=fmt)

    assert response.status_code == 403, f"{method.upper()} {route}"
    assert response.json()["error"]["code"] == "csrf_failed"


def test_login_also_requires_csrf():
    user = create_user("analista")
    client = APIClient(enforce_csrf_checks=True)

    response = client.post(
        "/api/auth/login/", {"username": user.username, "password": "x"}, format="json"
    )

    assert response.status_code == 403


# --- No se puede inyectar SQL mediante filtros o mensajes ---------------------------------


FILTERED_LISTS = (
    "/api/products/?search={p}",
    "/api/products/?category_id={p}",
    "/api/inventory/?product_id={p}",
    "/api/suppliers/?search={p}",
    "/api/movements/?product_id={p}&date_from=2014-04-01&date_to=2014-04-30",
    "/api/sales/?date_from={p}&date_to=2014-03-31",
    "/api/purchase-orders/?status={p}",
    "/api/risks/?level={p}",
)


@pytest.mark.parametrize("template", FILTERED_LISTS)
@pytest.mark.parametrize("payload", SQL_PAYLOADS)
def test_sql_in_filters_is_treated_as_data(template, payload):
    client = APIClient()
    client.force_login(create_user("analista"))

    response = client.get(template.format(p=payload))

    # 200 sin coincidencias o 400 por valor inválido; nunca un error de base de datos.
    assert response.status_code in (200, 400), template
    body = response.content.decode().lower()
    for leak in ("syntax error", "psycopg", "traceback", "programmingerror"):
        assert leak not in body


def test_sql_in_a_chat_message_reaches_the_tool_as_plain_text(monkeypatch):
    payload = SQL_PAYLOADS[0]
    provider = scripted_provider(
        tool_call("buscar_productos", {"texto": payload}),
        AIMessage(content="No encontré productos con ese nombre."),
    )
    monkeypatch.setattr("apps.assistant.services.build_provider", lambda: provider)
    user = create_user("analista")
    client, token = _session(user)

    response = client.post(
        "/api/agent/chat/", {"message": payload}, format="json", HTTP_X_CSRFTOKEN=token
    )

    assert response.status_code == 200
    item = response.json()["data"]["items"][0]
    assert item["ok"] is True
    assert item["filtros"]["texto"] == payload
    # La tabla sigue ahí: la búsqueda normal devuelve el catálogo.
    assert client.get("/api/products/?search=bottle").json()["count"] >= 0


# --- El agente no ejecuta SQL arbitrario --------------------------------------------------


def test_no_tool_accepts_sql_or_writes():
    for spec in TOOLS:
        fields = set(spec.schema.model_fields)
        assert not fields & {"sql", "query", "consulta_sql", "sentencia"}, spec.name
        assert not spec.name.startswith(("ejecutar", "borrar", "eliminar", "actualizar")), spec.name
    # El análisis estático de que las herramientas no usan ORM ni SQL está en
    # apps/assistant/tests/test_tools_architecture.py (H17).


# --- Las claves API no aparecen en logs ---------------------------------------------------


def test_api_keys_never_reach_the_logs(settings, caplog, monkeypatch):
    settings.GEMINI_API_KEY = SECRET
    settings.OPENROUTER_API_KEY = SECRET
    provider = scripted_provider(
        tool_call("consultar_proveedores", {"texto": "Bike"}), AIMessage(content="Listo.")
    )
    monkeypatch.setattr("apps.assistant.services.build_provider", lambda: provider)
    client, token = _session(create_user("analista"))

    with caplog.at_level(logging.DEBUG):
        client.post("/api/agent/chat/", {"message": "Hola"}, format="json", HTTP_X_CSRFTOKEN=token)
        client.get("/api/products/?search=bike")

    assert caplog.records
    assert SECRET not in caplog.text
    # La ausencia de claves en el bundle del frontend la comprueba la prueba E2E
    # e2e/tests/seguridad.spec.ts sobre los archivos que sirve la aplicación.


# --- Los documentos RAG no modifican las instrucciones -----------------------------------
# Cubierto en H20: apps/documents/tests/test_safety.py (detección y neutralización de
# instrucciones inyectadas) y apps/assistant/tests/test_rag_tool.py (los fragmentos llegan al
# agente como datos citados).


# --- Los errores no exponen trazas ni secretos --------------------------------------------


def test_unexpected_errors_return_a_generic_500(settings, monkeypatch):
    settings.DEBUG = False

    def broken(*args, **kwargs):
        raise RuntimeError(f"fallo interno con {SECRET}")

    monkeypatch.setattr("apps.catalog.views.list_categories", broken)
    client = Client(raise_request_exception=False)
    client.force_login(create_user("analista"))

    response = client.get("/api/categories/")

    assert response.status_code == 500
    body = response.content.decode()
    assert SECRET not in body
    assert "Traceback" not in body
    assert "RuntimeError" not in body


def test_agent_failures_do_not_expose_details(monkeypatch):
    # El proveedor falla con un error no transitorio cuyo mensaje lleva un secreto.
    model = FlakyChatModel(script=[AIMessage(content="No llega.")], failures=1, transient=False)
    provider = LangChainProvider(name="guion", model="guion", chat_model=model)
    monkeypatch.setattr("apps.assistant.services.build_provider", lambda: provider)
    monkeypatch.setattr(
        FlakyChatModel,
        "_generate",
        lambda self, *a, **k: (_ for _ in ()).throw(ValueError(f"clave {SECRET} rechazada")),
    )
    client, token = _session(create_user("analista"))

    response = client.post(
        "/api/agent/chat/", {"message": "Hola"}, format="json", HTTP_X_CSRFTOKEN=token
    )

    assert response.status_code >= 500
    body = response.content.decode()
    assert SECRET not in body
    assert "Traceback" not in body
