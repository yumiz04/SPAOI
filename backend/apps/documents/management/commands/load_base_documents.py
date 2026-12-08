"""Carga los documentos base de RAG (H20): políticas, caducidad e indicadores.

Cada archivo ``.md`` de ``apps/documents/base_documents/`` se registra como un
documento con su nombre de archivo. Es idempotente: si la versión vigente ya
tiene el mismo contenido (sha256) no crea otra. Con ``--force`` crea una versión
nueva de todos.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from apps.documents.extraction import ExtractionError, extract_text
from apps.documents.models import Documento
from apps.documents.services import register_document

BASE_DIR = Path(__file__).resolve().parents[2] / "base_documents"


class Command(BaseCommand):
    help = "Carga o actualiza los documentos base de políticas e indicadores para RAG."

    def add_arguments(self, parser):
        parser.add_argument(
            "--force", action="store_true", help="Crea una versión nueva aunque no haya cambios."
        )

    def handle(self, *args, **options):
        files = sorted(BASE_DIR.glob("*.md"))
        if not files:
            raise CommandError(f"No hay documentos base en {BASE_DIR}.")
        failed = 0
        for path in files:
            data = path.read_bytes()
            nombre = path.stem
            current = Documento.objects.filter(nombre=nombre, vigente=True).first()
            if (
                current
                and current.sha256 == hashlib.sha256(data).hexdigest()
                and not options["force"]
            ):
                self.stdout.write(f"{nombre}: sin cambios (v{current.version} vigente).")
                continue
            try:
                text = extract_text(data, "md")
            except ExtractionError as exc:
                raise CommandError(f"{path.name}: {exc}") from exc
            documento = register_document(
                nombre=nombre,
                nombre_archivo=path.name,
                tipo=Documento.Tipo.MD,
                data=data,
                texto=text,
                user=None,
            )
            if documento.estado == Documento.Estado.INDEXADO:
                self.stdout.write(
                    self.style.SUCCESS(
                        f"{nombre}: v{documento.version} indexado en "
                        f"{documento.total_fragmentos} fragmentos."
                    )
                )
            else:
                failed += 1
                self.stdout.write(
                    self.style.WARNING(
                        f"{nombre}: v{documento.version} sin indexar: {documento.error}"
                    )
                )
        if failed:
            raise CommandError(
                f"{failed} documento(s) no se indexaron; revisa EMBEDDING_PROVIDER y reindexa."
            )
