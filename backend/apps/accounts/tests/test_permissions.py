from io import StringIO
from types import SimpleNamespace

import pytest
from django.contrib.auth.models import AnonymousUser, Group
from django.core.management import call_command
from django.test import Client
from rest_framework.test import APIRequestFactory

from apps.accounts.permissions import HasRole
from apps.accounts.roles import ADMINISTRADOR, ANALISTA
from apps.accounts.tests.helpers import create_user

pytestmark = pytest.mark.django_db


class AdminOnlyView:
    allowed_roles = (ADMINISTRADOR,)


def request_for(user):
    request = APIRequestFactory().get("/")
    request.user = user
    return request


def user_with_role(role: str, username: str, **extra):
    user = create_user(username, **extra)
    user.groups.add(Group.objects.get(name=role))
    return user


def test_has_role_allows_administrador():
    call_command("setup_roles", stdout=StringIO())
    user = user_with_role(ADMINISTRADOR, "admin")

    assert HasRole().has_permission(request_for(user), AdminOnlyView()) is True


def test_has_role_denies_other_roles():
    call_command("setup_roles", stdout=StringIO())
    user = user_with_role(ANALISTA, "analista")

    assert HasRole().has_permission(request_for(user), AdminOnlyView()) is False


def test_has_role_denies_anonymous():
    assert HasRole().has_permission(request_for(AnonymousUser()), AdminOnlyView()) is False


def test_has_role_denies_when_view_does_not_declare_roles():
    call_command("setup_roles", stdout=StringIO())
    user = user_with_role(ADMINISTRADOR, "admin")

    assert HasRole().has_permission(request_for(user), SimpleNamespace()) is False


def test_analista_cannot_access_django_admin():
    call_command("setup_roles", stdout=StringIO())
    user = user_with_role(ANALISTA, "analista")
    client = Client()
    client.force_login(user)

    response = client.get("/admin/")

    assert response.status_code == 302
    assert response["Location"].startswith("/admin/login/")


def test_administrador_staff_can_access_django_admin():
    call_command("setup_roles", stdout=StringIO())
    user = user_with_role(ADMINISTRADOR, "admin", is_staff=True)
    client = Client()
    client.force_login(user)

    assert client.get("/admin/").status_code == 200
