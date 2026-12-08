import pytest
from rest_framework.test import APIClient

from apps.accounts.tests.helpers import create_user, csrf_token, login

pytestmark = pytest.mark.django_db


def test_csrf_endpoint_returns_token_and_sets_readable_cookie():
    client = APIClient(enforce_csrf_checks=True)

    response = client.get("/api/auth/csrf/")

    assert response.status_code == 200
    assert response.json()["csrfToken"]
    assert response.cookies["csrftoken"].value
    # El frontend debe poder leer la cookie para enviar X-CSRFToken.
    assert not response.cookies["csrftoken"]["httponly"]


def test_anonymous_me_returns_403_with_error_envelope(client):
    response = client.get("/api/auth/me/")

    assert response.status_code == 403
    error = response.json()["error"]
    assert error["code"] == "not_authenticated"
    assert error["message"] == "Se requiere autenticación."
    assert "detail" in error["details"]


def test_anonymous_logout_with_valid_csrf_returns_not_authenticated(client):
    token = csrf_token(client)

    response = client.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=token)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_login_requires_csrf_token(client, user):
    response = client.post(
        "/api/auth/login/",
        {"username": user.username, "password": "Clave-segura-123"},
    )

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_login_with_invalid_credentials_returns_400(client, user):
    token = csrf_token(client)

    response = client.post(
        "/api/auth/login/",
        {"username": user.username, "password": "incorrecta"},
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "invalid_credentials"
    assert error["message"] == "Credenciales inválidas."


def test_login_with_missing_fields_returns_validation_error(client):
    token = csrf_token(client)

    response = client.post("/api/auth/login/", {}, HTTP_X_CSRFTOKEN=token)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert "username" in error["details"]
    assert "password" in error["details"]


def test_login_returns_user_and_keeps_session(client, user):
    response = login(client, user)

    assert response.status_code == 200
    payload = response.json()
    assert payload["user"]["username"] == user.username
    assert payload["user"]["roles"] == []
    assert payload["csrfToken"]
    # La cookie de sesión no es accesible desde JavaScript.
    assert response.cookies["sessionid"]["httponly"]

    me = client.get("/api/auth/me/")

    assert me.status_code == 200
    assert me.json()["id"] == user.id
    assert me.json()["username"] == user.username


def test_logout_with_returned_rotated_token_closes_session(client, user):
    response = login(client, user)
    rotated_token = response.json()["csrfToken"]

    logout = client.post("/api/auth/logout/", HTTP_X_CSRFTOKEN=rotated_token)

    assert logout.status_code == 204
    assert client.get("/api/auth/me/").status_code == 403


def test_logout_without_csrf_token_is_rejected(client, user):
    login(client, user)

    response = client.post("/api/auth/logout/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_inactive_user_cannot_login(client):
    inactive = create_user("inactivo", is_active=False)
    token = csrf_token(client)

    response = client.post(
        "/api/auth/login/",
        {"username": inactive.username, "password": "Clave-segura-123"},
        HTTP_X_CSRFTOKEN=token,
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "invalid_credentials"


def test_login_get_is_not_allowed(client):
    response = client.get("/api/auth/login/")

    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"
