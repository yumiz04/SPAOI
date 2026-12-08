from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

PASSWORD = "Clave-segura-123"


def create_user(username: str, **extra):
    return get_user_model().objects.create_user(username=username, password=PASSWORD, **extra)


def csrf_token(client: APIClient) -> str:
    response = client.get("/api/auth/csrf/")
    assert response.status_code == 200
    return response.json()["csrfToken"]


def login(client: APIClient, user, token: str | None = None):
    token = token or csrf_token(client)
    return client.post(
        "/api/auth/login/",
        {"username": user.username, "password": PASSWORD},
        HTTP_X_CSRFTOKEN=token,
    )
