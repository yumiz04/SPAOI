import pytest
from rest_framework.test import APIClient

from apps.accounts.tests.helpers import create_user

pytestmark = pytest.mark.django_db


@pytest.fixture
def client():
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def user():
    return create_user("analista")


@pytest.fixture
def admin_user():
    return create_user("admin", is_staff=True)
