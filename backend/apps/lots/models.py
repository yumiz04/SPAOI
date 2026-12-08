from __future__ import annotations

from django.db import models
from django.utils import timezone


class Lote(models.Model):
    """Lote de un producto en una ubicación (tabla ``app.app_lote``).

    AdventureWorks no tiene fechas de caducidad: este dato solo existe si un
    usuario lo registró. ``cantidad`` es la cantidad **restante** del lote y no
    se infiere a partir de las existencias de la fuente operativa.
    """

    product_id = models.PositiveIntegerField(help_text="productid de AdventureWorks")
    location_id = models.PositiveIntegerField(help_text="locationid de AdventureWorks")
    codigo_lote = models.CharField(max_length=50)
    fecha_ingreso = models.DateTimeField(default=timezone.now)
    fecha_caducidad = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Opcional: no se infiere cuando no fue registrada.",
    )
    cantidad = models.PositiveIntegerField(help_text="Cantidad restante del lote.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = '"app"."app_lote"'
        verbose_name = "lote"
        verbose_name_plural = "lotes"
        ordering = ["fecha_caducidad", "product_id", "location_id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gte=0),
                name="app_lote_cantidad_no_negativa",
            ),
            models.CheckConstraint(
                condition=models.Q(fecha_caducidad__isnull=True)
                | models.Q(fecha_caducidad__gte=models.F("fecha_ingreso")),
                name="app_lote_caducidad_posterior",
            ),
            models.UniqueConstraint(
                fields=["product_id", "location_id", "codigo_lote"],
                name="app_lote_codigo_unico",
            ),
        ]
        indexes = [
            models.Index(fields=["product_id"], name="app_lote_producto_idx"),
            models.Index(fields=["location_id"], name="app_lote_ubicacion_idx"),
            models.Index(fields=["fecha_caducidad"], name="app_lote_caducidad_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.codigo_lote} (producto {self.product_id})"
