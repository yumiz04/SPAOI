from io import StringIO

import pytest
from django.contrib.auth.models import Group
from django.core.management import call_command

from apps.accounts.roles import ADMINISTRADOR, ANALISTA, ENCARGADO, ROLES

pytestmark = pytest.mark.django_db


def run_setup_roles() -> None:
    call_command("setup_roles", stdout=StringIO())


def test_setup_roles_creates_the_three_groups():
    run_setup_roles()

    assert set(Group.objects.values_list("name", flat=True)) == set(ROLES)
    assert Group.objects.count() == len(ROLES)


def test_setup_roles_is_idempotent():
    run_setup_roles()
    run_setup_roles()

    assert Group.objects.count() == len(ROLES)


def test_setup_roles_assigns_permissions_by_role():
    run_setup_roles()

    def permissions_of(role: str) -> set[tuple[str, str]]:
        group = Group.objects.get(name=role)
        return set(group.permissions.values_list("content_type__app_label", "codename"))

    assert permissions_of(ADMINISTRADOR) == {
        ("accounts", "add_user"),
        ("accounts", "change_user"),
        ("accounts", "delete_user"),
        ("accounts", "view_user"),
        ("alerts", "change_alerta"),
        ("alerts", "view_alerta"),
        ("documents", "view_documento"),
        ("documents", "view_fragmentodocumento"),
        ("lots", "add_lote"),
        ("lots", "change_lote"),
        ("lots", "delete_lote"),
        ("lots", "view_lote"),
    }
    assert permissions_of(ENCARGADO) == {
        ("accounts", "view_user"),
        ("alerts", "change_alerta"),
        ("alerts", "view_alerta"),
        ("lots", "view_lote"),
    }
    assert permissions_of(ANALISTA) == {
        ("alerts", "view_alerta"),
        ("lots", "view_lote"),
    }
