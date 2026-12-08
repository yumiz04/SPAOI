"""Pruebas de H11: CRUD de lotes, permisos por rol y caducidad calculada."""

from __future__ import annotations

from datetime import timedelta

import pytest
from django.contrib.auth.models import Group
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.roles import ADMINISTRADOR, ANALISTA, ENCARGADO
from apps.accounts.tests.helpers import create_user
from apps.lots.models import Lote

pytestmark = pytest.mark.django_db(databases=["default", "aw"])


def user_with_role(username: str, role: str | None = None):
    user = create_user(username)
    if role is not None:
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
    return user


@pytest.fixture
def admin_client(client):
    client.force_login(user_with_role("admin_lotes", ADMINISTRADOR))
    return client


@pytest.fixture
def encargado_client(client):
    client.force_login(user_with_role("encargado_lotes", ENCARGADO))
    return client


@pytest.fixture
def analista_client(client):
    client.force_login(user_with_role("analista_lotes", ANALISTA))
    return client


def create_lote(**overrides):
    now = timezone.now()
    data = {
        "product_id": 776,
        "location_id": 7,
        "codigo_lote": "L-001",
        "fecha_ingreso": now,
        "fecha_caducidad": now + timedelta(days=10),
        "cantidad": 10,
    }
    data.update(overrides)
    return Lote.objects.create(**data)


def lot_payload(**overrides):
    now = timezone.now()
    payload = {
        "product_id": 776,
        "location_id": 7,
        "lot_code": "L-NEW",
        "received_at": now.isoformat(),
        "expires_at": (now + timedelta(days=15)).isoformat(),
        "quantity": 25,
    }
    payload.update(overrides)
    return payload


def test_anonymous_cannot_list_lots(client):
    response = client.get("/api/lots/")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "not_authenticated"


def test_authenticated_user_can_list_lots(auth_client):
    lote = create_lote()

    response = auth_client.get("/api/lots/")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 1
    row = body["results"][0]
    assert set(row) == {
        "id",
        "lot_code",
        "product",
        "location",
        "received_at",
        "expires_at",
        "quantity",
        "days_to_expiry",
        "expiry_status",
        "created_at",
        "updated_at",
    }
    assert row["id"] == lote.id
    assert row["lot_code"] == "L-001"
    assert row["product"] == {
        "id": 776,
        "product_number": "BK-M82B-42",
        "name": "Mountain-100 Black, 42",
    }
    assert row["location"] == {"id": 7, "name": "Finished Goods Storage"}
    assert row["quantity"] == 10
    assert row["days_to_expiry"] == 10
    assert row["expiry_status"] == "proximo"


def test_lot_without_expiry_reports_no_inferred_date(auth_client):
    lote = create_lote(fecha_caducidad=None)

    response = auth_client.get(f"/api/lots/{lote.id}/")

    assert response.status_code == 200
    body = response.json()
    assert body["expires_at"] is None
    assert body["days_to_expiry"] is None
    assert body["expiry_status"] == "sin_caducidad"


@pytest.mark.parametrize(
    "days,status",
    [
        (-1, "caducado"),
        (0, "proximo"),
        (30, "proximo"),
        (31, "vigente"),
        (None, "sin_caducidad"),
    ],
)
def test_expiry_status_uses_natural_days_and_threshold(auth_client, days, status):
    expiry = None if days is None else timezone.now() + timedelta(days=days)
    lote = create_lote(
        fecha_caducidad=expiry,
        fecha_ingreso=timezone.now() - timedelta(days=120),
    )

    response = auth_client.get(f"/api/lots/{lote.id}/")

    assert response.status_code == 200
    assert response.json()["expiry_status"] == status


def test_list_orders_soonest_expiry_first_and_no_date_last(auth_client):
    later = create_lote(codigo_lote="L-LATER", fecha_caducidad=timezone.now() + timedelta(days=20))
    no_date = create_lote(codigo_lote="L-NONE", fecha_caducidad=None)
    sooner = create_lote(codigo_lote="L-SOONER", fecha_caducidad=timezone.now() + timedelta(days=2))

    response = auth_client.get("/api/lots/")

    assert response.status_code == 200
    assert [row["id"] for row in response.json()["results"]] == [
        sooner.id,
        later.id,
        no_date.id,
    ]


def test_filter_by_product_and_location(auth_client):
    create_lote(codigo_lote="L-776-07")
    create_lote(codigo_lote="L-870-07", product_id=870)
    expected = create_lote(codigo_lote="L-776-60", location_id=60)

    response = auth_client.get("/api/lots/", {"product_id": 776, "location_id": 60})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == expected.id


@pytest.mark.parametrize(
    "days,status,other_days",
    [
        (-2, "caducado", 3),
        (3, "proximo", 100),
        (40, "vigente", 3),
        (None, "sin_caducidad", 3),
    ],
)
def test_filter_by_expiry_status(auth_client, days, status, other_days):
    expiry = None if days is None else timezone.now() + timedelta(days=days)
    expected = create_lote(
        fecha_caducidad=expiry,
        fecha_ingreso=timezone.now() - timedelta(days=120),
    )
    create_lote(
        codigo_lote="L-OTHER",
        fecha_caducidad=timezone.now() + timedelta(days=other_days),
    )

    response = auth_client.get("/api/lots/", {"expiry_status": status})

    assert response.status_code == 200
    body = response.json()
    assert body["count"] == 1
    assert body["results"][0]["id"] == expected.id


@pytest.mark.parametrize(
    "params,field",
    [
        ({"product_id": "abc"}, "product_id"),
        ({"product_id": 0}, "product_id"),
        ({"location_id": "abc"}, "location_id"),
        ({"expiry_status": "inventado"}, "expiry_status"),
        ({"page": "abc"}, "page"),
    ],
)
def test_invalid_query_parameters_return_400(auth_client, params, field):
    response = auth_client.get("/api/lots/", params)

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]


def test_encargado_can_read_but_not_write(encargado_client):
    lote = create_lote()

    assert encargado_client.get("/api/lots/").status_code == 200
    created = encargado_client.post("/api/lots/", lot_payload(), format="json")
    updated = encargado_client.patch(f"/api/lots/{lote.id}/", {"quantity": 5}, format="json")
    deleted = encargado_client.delete(f"/api/lots/{lote.id}/")

    for response in (created, updated, deleted):
        assert response.status_code == 403
        assert response.json()["error"]["code"] == "permission_denied"
    assert Lote.objects.get(pk=lote.id).cantidad == 10


def test_analista_cannot_write(analista_client):
    response = analista_client.post("/api/lots/", lot_payload(), format="json")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"
    assert Lote.objects.count() == 0


def test_write_requires_csrf_token():
    client = APIClient(enforce_csrf_checks=True)
    client.force_login(user_with_role("admin_csrf", ADMINISTRADOR))

    response = client.post("/api/lots/", lot_payload(), format="json")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


def test_admin_can_create_lot(admin_client):
    response = admin_client.post("/api/lots/", lot_payload(), format="json")

    assert response.status_code == 201
    body = response.json()
    assert body["lot_code"] == "L-NEW"
    assert body["quantity"] == 25
    assert body["product"]["id"] == 776
    assert body["location"] == {"id": 7, "name": "Finished Goods Storage"}
    assert body["days_to_expiry"] == 15
    assert body["expiry_status"] == "proximo"
    lote = Lote.objects.get()
    assert lote.codigo_lote == "L-NEW"
    assert lote.cantidad == 25


def test_admin_can_create_lot_without_expiry(admin_client):
    response = admin_client.post(
        "/api/lots/",
        lot_payload(expires_at=None, lot_code="L-SIN-FECHA"),
        format="json",
    )

    assert response.status_code == 201
    body = response.json()
    assert body["expires_at"] is None
    assert body["days_to_expiry"] is None
    assert body["expiry_status"] == "sin_caducidad"
    assert Lote.objects.get().fecha_caducidad is None


def test_create_strips_lot_code(admin_client):
    response = admin_client.post(
        "/api/lots/", lot_payload(lot_code="  L-CON-ESPACIOS  "), format="json"
    )

    assert response.status_code == 201
    assert Lote.objects.get().codigo_lote == "L-CON-ESPACIOS"


@pytest.mark.parametrize(
    "overrides,field",
    [
        ({"product_id": 999999}, "product_id"),
        ({"location_id": 999999}, "location_id"),
        ({"quantity": -1}, "quantity"),
        ({"quantity": "abc"}, "quantity"),
        ({"lot_code": "   "}, "lot_code"),
    ],
)
def test_create_rejects_invalid_values(admin_client, overrides, field):
    response = admin_client.post("/api/lots/", lot_payload(**overrides), format="json")

    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert field in body["error"]["details"]
    assert Lote.objects.count() == 0


def test_create_rejects_expiry_before_received(admin_client):
    now = timezone.now()

    response = admin_client.post(
        "/api/lots/",
        lot_payload(
            received_at=now.isoformat(),
            expires_at=(now - timedelta(days=1)).isoformat(),
        ),
        format="json",
    )

    assert response.status_code == 400
    assert "expires_at" in response.json()["error"]["details"]


def test_create_rejects_duplicate_lot_code(admin_client):
    create_lote()

    response = admin_client.post("/api/lots/", lot_payload(lot_code="L-001"), format="json")

    assert response.status_code == 400
    assert "lot_code" in response.json()["error"]["details"]
    assert Lote.objects.count() == 1


def test_same_lot_code_is_allowed_in_another_location(admin_client):
    create_lote()

    response = admin_client.post(
        "/api/lots/", lot_payload(lot_code="L-001", location_id=60), format="json"
    )

    assert response.status_code == 201
    assert Lote.objects.filter(codigo_lote="L-001").count() == 2


def test_create_requires_mandatory_fields(admin_client):
    response = admin_client.post("/api/lots/", {"lot_code": "L-X"}, format="json")

    assert response.status_code == 400
    details = response.json()["error"]["details"]
    assert {"product_id", "location_id", "quantity"} <= set(details)


def test_admin_can_patch_lot(admin_client):
    lote = create_lote()

    response = admin_client.patch(
        f"/api/lots/{lote.id}/", {"quantity": 4, "lot_code": "L-EDITADO"}, format="json"
    )

    assert response.status_code == 200
    body = response.json()
    assert body["quantity"] == 4
    assert body["lot_code"] == "L-EDITADO"
    assert body["product"]["id"] == 776
    lote.refresh_from_db()
    assert lote.cantidad == 4
    assert lote.codigo_lote == "L-EDITADO"


def test_patch_can_clear_expiry(admin_client):
    lote = create_lote()

    response = admin_client.patch(f"/api/lots/{lote.id}/", {"expires_at": None}, format="json")

    assert response.status_code == 200
    body = response.json()
    assert body["expires_at"] is None
    assert body["days_to_expiry"] is None
    assert body["expiry_status"] == "sin_caducidad"
    lote.refresh_from_db()
    assert lote.fecha_caducidad is None


def test_patch_rejects_expiry_before_existing_received(admin_client):
    lote = create_lote(fecha_ingreso=timezone.now())

    response = admin_client.patch(
        f"/api/lots/{lote.id}/",
        {"expires_at": (timezone.now() - timedelta(days=3)).isoformat()},
        format="json",
    )

    assert response.status_code == 400
    assert "expires_at" in response.json()["error"]["details"]


def test_patch_rejects_duplicate_code_on_change(admin_client):
    create_lote(codigo_lote="L-OTRO")
    lote = create_lote(codigo_lote="L-PROPIO")

    response = admin_client.patch(f"/api/lots/{lote.id}/", {"lot_code": "L-OTRO"}, format="json")

    assert response.status_code == 400
    assert "lot_code" in response.json()["error"]["details"]


def test_admin_can_delete_lot(admin_client):
    lote = create_lote()

    response = admin_client.delete(f"/api/lots/{lote.id}/")

    assert response.status_code == 204
    assert not Lote.objects.filter(pk=lote.id).exists()


def test_detail_of_unknown_lot_returns_404(auth_client):
    response = auth_client.get("/api/lots/999999/")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_product_missing_from_catalog_is_reported_as_null(auth_client):
    """Un id lógico sin producto en el catálogo no inventa datos."""
    lote = create_lote(product_id=123456)

    response = auth_client.get(f"/api/lots/{lote.id}/")

    assert response.status_code == 200
    assert response.json()["product"] is None
