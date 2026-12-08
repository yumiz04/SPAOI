import pytest
from rest_framework import exceptions
from rest_framework.request import Request
from rest_framework.test import APIRequestFactory

from apps.accounts.models import User
from apps.core.pagination import StandardPagination

pytestmark = pytest.mark.django_db


def request_with(**params) -> Request:
    return Request(APIRequestFactory().get("/", params))


def test_page_size_defaults_to_20():
    assert StandardPagination().get_page_size(request_with()) == 20


def test_page_size_is_capped_at_100():
    assert StandardPagination().get_page_size(request_with(page_size="1000")) == 100


def test_invalid_page_returns_validation_error():
    with pytest.raises(exceptions.ValidationError):
        StandardPagination().paginate_queryset(
            User.objects.order_by("id"), request_with(page="abc")
        )
