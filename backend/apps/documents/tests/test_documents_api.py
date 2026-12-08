"""Carga, versionado, indexación y reindexación de documentos RAG (H19)."""

from __future__ import annotations

import hashlib

import pytest
from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from pgvector.django import CosineDistance
from rest_framework.test import APIClient

from apps.accounts.roles import ADMINISTRADOR, ANALISTA, ENCARGADO
from apps.accounts.tests.helpers import create_user, login
from apps.documents.embeddings import EmbeddingError, LocalHashingEmbeddings
from apps.documents.models import EMBEDDING_DIMENSIONS, Documento, FragmentoDocumento

from .helpers import make_pdf

pytestmark = pytest.mark.django_db

URL = "/api/documents/"

POLICY = (
    "# Política de caducidad\n\n"
    "Los lotes con caducidad en los próximos 30 días generan una alerta.\n\n"
    "Los lotes caducados se retiran del inventario disponible."
)


def user_with_role(username: str, role: str | None = None):
    user = create_user(username)
    if role:
        group, _ = Group.objects.get_or_create(name=role)
        user.groups.add(group)
    return user


@pytest.fixture
def admin_user():
    return user_with_role("admin_docs", ADMINISTRADOR)


@pytest.fixture
def admin_client(admin_user):
    client = APIClient()
    client.force_login(admin_user)
    return client


def upload(client, name="politica_caducidad.md", content=POLICY, document_name=None):
    data = content.encode() if isinstance(content, str) else content
    payload = {"file": SimpleUploadedFile(name, data)}
    if document_name is not None:
        payload["name"] = document_name
    return client.post(URL, payload, format="multipart")


class BrokenEmbeddings:
    name = "roto"

    def embed_documents(self, texts):
        raise EmbeddingError("El proveedor roto no respondió.")

    def embed_query(self, text):
        raise EmbeddingError("El proveedor roto no respondió.")


@pytest.fixture
def broken_provider(monkeypatch):
    monkeypatch.setattr(
        "apps.documents.services.build_embedding_provider", lambda: BrokenEmbeddings()
    )


# --- Permisos ---------------------------------------------------------------------------


def test_anonymous_users_are_rejected():
    client = APIClient()

    assert client.get(URL).status_code == 403
    assert upload(client).status_code == 403


@pytest.mark.parametrize("role", [ANALISTA, ENCARGADO, None])
def test_only_administrators_can_manage_documents(role):
    client = APIClient()
    client.force_login(user_with_role(f"user_{role}", role))

    assert client.get(URL).status_code == 403
    response = upload(client)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "permission_denied"
    assert not Documento.objects.exists()


def test_upload_requires_csrf(admin_user):
    client = APIClient(enforce_csrf_checks=True)
    login(client, admin_user)

    response = upload(client)

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "csrf_failed"


# --- Carga e indexación -----------------------------------------------------------------


def test_upload_indexes_markdown_document(admin_client, admin_user):
    response = upload(admin_client)

    assert response.status_code == 201
    body = response.json()
    assert body["name"] == "politica_caducidad"
    assert body["file_name"] == "politica_caducidad.md"
    assert body["file_type"] == "md"
    assert body["version"] == 1
    assert body["status"] == "indexado"
    assert body["is_current"] is True
    assert body["size_bytes"] == len(POLICY.encode())
    assert body["sha256"] == hashlib.sha256(POLICY.encode()).hexdigest()
    assert body["embedding_provider"] == "local"
    assert body["chunk_count"] == 1
    assert body["error"] == ""
    assert body["uploaded_by"] == admin_user.username
    assert body["uploaded_at"] and body["indexed_at"]
    assert body["chunks_preview"][0]["order"] == 1
    assert body["chunks_preview"][0]["page"] is None
    assert body["chunks_preview"][0]["content"].startswith("# Política de caducidad")

    fragment = FragmentoDocumento.objects.get()
    assert len(fragment.embedding) == EMBEDDING_DIMENSIONS
    assert Documento.objects.get().texto == POLICY


def test_upload_uses_the_given_name(admin_client):
    response = upload(
        admin_client, name="v1.txt", content="Regla de stock mínimo.", document_name=""
    )
    assert response.json()["name"] == "v1"

    response = upload(admin_client, content="Texto", document_name="  Manual de recepción  ")
    assert response.json()["name"] == "Manual de recepción"


def test_pdf_upload_keeps_page_numbers(admin_client):
    pdf = make_pdf(["Politica de inventario minimo", "Politica de caducidad de lotes"])

    response = upload(admin_client, name="manual.pdf", content=pdf)

    assert response.status_code == 201
    body = response.json()
    assert body["file_type"] == "pdf"
    assert [(c["page"], c["content"]) for c in body["chunks_preview"]] == [
        (1, "Politica de inventario minimo"),
        (2, "Politica de caducidad de lotes"),
    ]


def test_long_document_is_split_into_several_chunks(admin_client):
    content = "\n\n".join(f"Sección {i}. " + "texto de política " * 30 for i in range(20))

    body = upload(admin_client, name="largo.txt", content=content).json()

    assert body["chunk_count"] == FragmentoDocumento.objects.count() > 1
    assert len(body["chunks_preview"]) == 3
    assert all(len(c["content"]) <= 300 for c in body["chunks_preview"])


def test_new_upload_with_same_name_creates_a_new_current_version(admin_client):
    first = upload(admin_client).json()
    second = upload(admin_client, content=POLICY + "\n\nRevisión 2.").json()

    assert second["version"] == 2
    assert second["is_current"] is True
    previous = Documento.objects.get(pk=first["id"])
    assert previous.vigente is False
    assert previous.fragmentos.exists()
    assert Documento.objects.filter(nombre="politica_caducidad", vigente=True).count() == 1


# --- Validación de formato y tamaño -----------------------------------------------------


@pytest.mark.parametrize("filename", ["politica.docx", "politica.exe", "politica"])
def test_unsupported_formats_are_rejected(admin_client, filename):
    response = upload(admin_client, name=filename)

    assert response.status_code == 400
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert "Formato no admitido" in error["details"]["file"][0]
    assert not Documento.objects.exists()


def test_file_over_the_size_limit_is_rejected(admin_client, settings):
    settings.DOCUMENT_MAX_UPLOAD_MB = 1

    response = upload(admin_client, name="grande.txt", content="a " * (600 * 1024))

    assert response.status_code == 400
    assert "1 MB" in response.json()["error"]["details"]["file"][0]


def test_empty_file_is_rejected(admin_client):
    response = upload(admin_client, name="vacio.txt", content=b"")

    assert response.status_code == 400
    assert "file" in response.json()["error"]["details"]


def test_file_without_text_is_rejected(admin_client):
    response = upload(admin_client, name="blanco.md", content="   \n\n  ")

    assert response.status_code == 400
    assert "vacío" in response.json()["error"]["details"]["file"][0]


def test_fake_pdf_is_rejected(admin_client):
    response = upload(admin_client, name="falso.pdf", content="no soy un pdf")

    assert response.status_code == 400
    assert "PDF válido" in response.json()["error"]["details"]["file"][0]


def test_missing_file_is_rejected(admin_client):
    response = admin_client.post(URL, {"name": "Sin archivo"}, format="multipart")

    assert response.status_code == 400
    assert "file" in response.json()["error"]["details"]


def test_json_body_is_not_accepted(admin_client):
    response = admin_client.post(URL, {"name": "x"}, format="json")

    assert response.status_code == 415


# --- Fallos del proveedor y reindexación ------------------------------------------------


def test_provider_failure_keeps_the_version_in_error(admin_client, broken_provider):
    response = upload(admin_client)

    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "error"
    assert body["is_current"] is False
    assert body["chunk_count"] == 0
    assert "proveedor" in body["error"]
    assert not FragmentoDocumento.objects.exists()


def test_failed_new_version_keeps_the_previous_current(admin_client, monkeypatch):
    first = upload(admin_client).json()
    monkeypatch.setattr(
        "apps.documents.services.build_embedding_provider", lambda: BrokenEmbeddings()
    )

    second = upload(admin_client, content=POLICY + " v2").json()

    assert second["status"] == "error"
    assert Documento.objects.get(pk=first["id"]).vigente is True


def test_reindex_recovers_a_failed_version(admin_client, monkeypatch):
    first = upload(admin_client).json()
    monkeypatch.setattr(
        "apps.documents.services.build_embedding_provider", lambda: BrokenEmbeddings()
    )
    failed = upload(admin_client, content=POLICY + " v2").json()
    monkeypatch.setattr(
        "apps.documents.services.build_embedding_provider", lambda: LocalHashingEmbeddings()
    )

    response = admin_client.post(f"{URL}{failed['id']}/reindex/")

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "indexado"
    assert body["is_current"] is True
    assert body["error"] == ""
    assert Documento.objects.get(pk=first["id"]).vigente is False


def test_reindex_replaces_fragments(admin_client):
    document = upload(admin_client).json()
    before = set(FragmentoDocumento.objects.values_list("id", flat=True))

    response = admin_client.post(f"{URL}{document['id']}/reindex/")

    assert response.status_code == 200
    after = set(FragmentoDocumento.objects.values_list("id", flat=True))
    assert len(after) == response.json()["chunk_count"] == 1
    assert before.isdisjoint(after)


def test_reindex_failure_changes_nothing(admin_client, monkeypatch):
    document = upload(admin_client).json()
    fragments = list(FragmentoDocumento.objects.values_list("id", flat=True))
    monkeypatch.setattr(
        "apps.documents.services.build_embedding_provider", lambda: BrokenEmbeddings()
    )

    response = admin_client.post(f"{URL}{document['id']}/reindex/")

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "indexing_unavailable"
    stored = Documento.objects.get(pk=document["id"])
    assert stored.estado == "indexado"
    assert stored.vigente is True
    assert list(FragmentoDocumento.objects.values_list("id", flat=True)) == fragments


def test_reindex_of_an_old_version_does_not_change_the_current(admin_client):
    first = upload(admin_client).json()
    second = upload(admin_client, content=POLICY + " v2").json()

    admin_client.post(f"{URL}{first['id']}/reindex/")

    assert Documento.objects.get(pk=second["id"]).vigente is True
    assert Documento.objects.get(pk=first["id"]).vigente is False


def test_reindex_requires_admin_and_existing_document(admin_client):
    assert admin_client.post(f"{URL}9999/reindex/").status_code == 404
    document = upload(admin_client).json()
    client = APIClient()
    client.force_login(user_with_role("analista_docs", ANALISTA))

    assert client.post(f"{URL}{document['id']}/reindex/").status_code == 403


# --- Consulta ---------------------------------------------------------------------------


def test_list_filters_and_never_returns_the_text(admin_client, monkeypatch):
    upload(admin_client)
    upload(admin_client, content=POLICY + " v2")
    upload(admin_client, name="recepcion.txt", content="Procedimiento de recepción.")

    body = admin_client.get(URL).json()
    assert body["count"] == 3
    assert "texto" not in body["results"][0] and "chunks_preview" not in body["results"][0]

    current = admin_client.get(URL, {"is_current": "true"}).json()
    assert {item["name"] for item in current["results"]} == {"politica_caducidad", "recepcion"}

    search = admin_client.get(URL, {"q": "recep"}).json()
    assert [item["name"] for item in search["results"]] == ["recepcion"]

    assert admin_client.get(URL, {"status": "error"}).json()["count"] == 0
    assert admin_client.get(URL, {"status": "otro"}).status_code == 400


def test_detail_and_not_found(admin_client):
    document = upload(admin_client).json()

    response = admin_client.get(f"{URL}{document['id']}/")

    assert response.status_code == 200
    assert response.json()["id"] == document["id"]
    assert admin_client.get(f"{URL}9999/").status_code == 404


def test_fragments_support_vector_similarity_search(admin_client):
    upload(admin_client, name="caducidad.md")
    upload(admin_client, name="compras.txt", content="Las órdenes de compra se aprueban.")
    query = LocalHashingEmbeddings().embed_query("alerta de caducidad de lotes")

    nearest = (
        FragmentoDocumento.objects.annotate(distance=CosineDistance("embedding", query))
        .order_by("distance")
        .select_related("documento")
        .first()
    )

    assert nearest.documento.nombre == "caducidad"
