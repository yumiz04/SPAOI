"""Documentos para RAG y sus fragmentos indexados (H19).

``app_documento`` conserva cada versión cargada con su fecha, el texto extraído
y el estado de indexación; ``app_fragmento_documento`` guarda los fragmentos
con su embedding en una columna ``vector`` de pgvector. Sólo una versión por
nombre es la vigente: la última indexada correctamente.
"""

from __future__ import annotations

from django.conf import settings
from django.db import models
from pgvector.django import HnswIndex, VectorField

# Dimensión fija de la columna; todos los proveedores de embeddings la respetan.
EMBEDDING_DIMENSIONS = 768


class Documento(models.Model):
    """Versión cargada de un documento de políticas o manuales."""

    class Tipo(models.TextChoices):
        TXT = "txt", "Texto"
        MD = "md", "Markdown"
        PDF = "pdf", "PDF"

    class Estado(models.TextChoices):
        PROCESANDO = "procesando", "Procesando"
        INDEXADO = "indexado", "Indexado"
        ERROR = "error", "Error"

    nombre = models.CharField(max_length=150)
    nombre_archivo = models.CharField(max_length=255)
    tipo = models.CharField(max_length=4, choices=Tipo.choices)
    version = models.PositiveIntegerField()
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PROCESANDO)
    vigente = models.BooleanField(default=False)
    tamano_bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64)
    texto = models.TextField(help_text="Texto extraído; se reutiliza al reindexar.")
    proveedor_embeddings = models.CharField(max_length=20, blank=True)
    total_fragmentos = models.PositiveIntegerField(default=0)
    error = models.CharField(max_length=300, blank=True)
    cargado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="documentos_cargados",
    )
    fecha_carga = models.DateTimeField(auto_now_add=True)
    fecha_indexacion = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = '"app"."app_documento"'
        verbose_name = "documento"
        verbose_name_plural = "documentos"
        ordering = ["-fecha_carga", "-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["nombre", "version"], name="app_documento_version_unica"
            ),
            models.UniqueConstraint(
                fields=["nombre"],
                condition=models.Q(vigente=True),
                name="app_documento_una_vigente",
            ),
            models.CheckConstraint(
                condition=models.Q(tipo__in=["txt", "md", "pdf"]),
                name="app_documento_tipo_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(estado__in=["procesando", "indexado", "error"]),
                name="app_documento_estado_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(version__gte=1), name="app_documento_version_positiva"
            ),
            models.CheckConstraint(
                condition=models.Q(vigente=False) | models.Q(estado="indexado"),
                name="app_documento_vigente_indexado",
            ),
        ]
        indexes = [
            models.Index(fields=["estado"], name="app_documento_estado_idx"),
            models.Index(fields=["fecha_carga"], name="app_documento_fecha_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.nombre} v{self.version}"


class FragmentoDocumento(models.Model):
    """Fragmento de texto de un documento con su embedding."""

    documento = models.ForeignKey(Documento, on_delete=models.CASCADE, related_name="fragmentos")
    orden = models.PositiveIntegerField(help_text="Posición del fragmento en el documento.")
    pagina = models.PositiveIntegerField(null=True, blank=True, help_text="Sólo en PDF.")
    contenido = models.TextField()
    embedding = VectorField(dimensions=EMBEDDING_DIMENSIONS)

    class Meta:
        db_table = '"app"."app_fragmento_documento"'
        verbose_name = "fragmento de documento"
        verbose_name_plural = "fragmentos de documento"
        ordering = ["documento_id", "orden"]
        constraints = [
            models.UniqueConstraint(
                fields=["documento", "orden"], name="app_fragmento_orden_unico"
            ),
        ]
        indexes = [
            HnswIndex(
                name="app_fragmento_embedding_idx",
                fields=["embedding"],
                opclasses=["vector_cosine_ops"],
            ),
        ]

    def __str__(self) -> str:
        return f"{self.documento} · fragmento {self.orden}"
