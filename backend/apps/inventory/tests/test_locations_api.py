"""Pruebas de H12: lista de ubicaciones para filtrar existencias."""

from __future__ import annotations

import pytest

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def test_anonymous_cannot_list_locations(client):
    response = client.get("/api/locations/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_list_returns_all_locations_sorted_by_name(auth_client):
    response = auth_client.get("/api/locations/", {"page_size": 100})

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 14
    names = [row["name"] for row in body["results"]]
    assert names == sorted(names)
    assert {"id": 7, "name": "Finished Goods Storage"} in body["results"]
    assert set(body["results"][0]) == {"id", "name"}


def test_list_is_paginated(auth_client):
    response = auth_client.get("/api/locations/", {"page_size": 5})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 14
    assert len(body["results"]) == 5
    assert body["next"] is not None
