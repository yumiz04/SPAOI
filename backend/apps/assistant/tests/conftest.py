import pytest
from rest_framework.test import APIClient

from apps.accounts.tests.helpers import create_user


@pytest.fixture
def client():
    return APIClient(enforce_csrf_checks=True)


@pytest.fixture
def user():
    return create_user("analista")
