from __future__ import annotations

from django.db import models


class Alerta(models.Model):
    """Alerta operativa de inventario (tabla ``app.app_alerta``).

    ``location_id`` es obligatorio: las reglas de inventario y caducidad se
    evalúan por producto y ubicación.
    """

    class Tipo(models.TextChoices):
        CADUCIDAD = "caducidad", "Caducidad"
        DESABASTO = "desabasto", "Riesgo de desabasto"
        STOCK_BAJO = "stock_bajo", "Stock bajo"
        EXCESO = "exceso", "Exceso de stock"

    class Severidad(models.TextChoices):
        BAJA = "baja", "Baja"
        MEDIA = "media", "Media"
        ALTA = "alta", "Alta"
        CRITICA = "critica", "Crítica"

    class Estado(models.TextChoices):
        PENDIENTE = "pendiente", "Pendiente"
        REVISADA = "revisada", "Revisada"
        RESUELTA = "resuelta", "Resuelta"

    product_id = models.PositiveIntegerField(help_text="productid de AdventureWorks")
    location_id = models.PositiveIntegerField(help_text="locationid de AdventureWorks")
    tipo = models.CharField(max_length=20, choices=Tipo.choices)
    severidad = models.CharField(max_length=10, choices=Severidad.choices)
    mensaje = models.TextField()
    estado = models.CharField(max_length=12, choices=Estado.choices, default=Estado.PENDIENTE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = '"app"."app_alerta"'
        verbose_name = "alerta"
        verbose_name_plural = "alertas"
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(tipo__in=["caducidad", "desabasto", "stock_bajo", "exceso"]),
                name="app_alerta_tipo_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(severidad__in=["baja", "media", "alta", "critica"]),
                name="app_alerta_severidad_valida",
            ),
            models.CheckConstraint(
                condition=models.Q(estado__in=["pendiente", "revisada", "resuelta"]),
                name="app_alerta_estado_valido",
            ),
        ]
        indexes = [
            models.Index(fields=["product_id"], name="app_alerta_producto_idx"),
            models.Index(fields=["location_id"], name="app_alerta_ubicacion_idx"),
            models.Index(fields=["estado"], name="app_alerta_estado_idx"),
            models.Index(fields=["severidad"], name="app_alerta_severidad_idx"),
            models.Index(fields=["created_at"], name="app_alerta_creada_idx"),
            models.Index(fields=["product_id", "location_id"], name="app_alerta_prod_ubic_idx"),
            models.Index(fields=["estado", "severidad"], name="app_alerta_estado_sev_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.get_tipo_display()} · producto {self.product_id}"
