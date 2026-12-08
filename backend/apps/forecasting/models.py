from __future__ import annotations

from django.db import models
from django.utils import timezone


class Pronostico(models.Model):
    """Resultado de pronóstico de demanda (tabla ``app.app_pronostico``).

    Es un cálculo reproducible, no un dato histórico: guarda el método, la
    ventana usada, la fecha de generación y el horizonte para poder auditarlo.
    """

    class Metodo(models.TextChoices):
        PROMEDIO_MOVIL = "promedio_movil", "Promedio móvil"
        INGENUO = "ingenuo", "Ingenuo (último periodo)"

    product_id = models.PositiveIntegerField(help_text="productid de AdventureWorks")
    location_id = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text=(
            "locationid de AdventureWorks; nulo cuando el pronóstico es del producto en "
            "todas las ubicaciones (las ventas no registran ubicación)."
        ),
    )
    fecha_generacion = models.DateTimeField(default=timezone.now)
    horizonte = models.PositiveSmallIntegerField(help_text="Días hacia adelante.")
    demanda_estimada = models.DecimalField(max_digits=12, decimal_places=2)
    metodo = models.CharField(max_length=20, choices=Metodo.choices)
    ventana = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        help_text="Número de periodos usados; nulo cuando el método no la requiere.",
    )
    fecha_corte = models.DateField(
        null=True,
        blank=True,
        help_text=(
            "Último día de datos históricos usados (los datos de AdventureWorks son de 2011–2014)."
        ),
    )
    detalle = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Periodo, meses usados, demanda diaria, historial, evaluación con meses reservados "
            "y notas del cálculo."
        ),
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = '"app"."app_pronostico"'
        verbose_name = "pronóstico"
        verbose_name_plural = "pronósticos"
        ordering = ["-fecha_generacion"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(horizonte__gt=0),
                name="app_pronostico_horizonte_positivo",
            ),
            models.CheckConstraint(
                condition=models.Q(demanda_estimada__gte=0),
                name="app_pronostico_demanda_no_negativa",
            ),
            models.CheckConstraint(
                condition=models.Q(metodo__in=["promedio_movil", "ingenuo"]),
                name="app_pronostico_metodo_valido",
            ),
            models.CheckConstraint(
                condition=models.Q(ventana__isnull=True) | models.Q(ventana__gt=0),
                name="app_pronostico_ventana_positiva",
            ),
        ]
        indexes = [
            models.Index(fields=["product_id"], name="app_pronostico_producto_idx"),
            models.Index(fields=["location_id"], name="app_pronostico_ubicacion_idx"),
            models.Index(fields=["fecha_generacion"], name="app_pronostico_fecha_idx"),
            models.Index(
                fields=["product_id", "location_id", "fecha_generacion"],
                name="app_pronostico_prod_ubic_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Pronóstico producto {self.product_id} (+{self.horizonte} días)"
