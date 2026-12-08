"""Modelos base compartidos por las apps de dominio."""

from django.db import models


class AdventureWorksModel(models.Model):
    """Base para las tablas de solo lectura de AdventureWorks.

    ``managed = False`` deja estas tablas fuera del esquema administrado por
    Django: nunca se crean, alteran ni eliminan con ``migrate``. El router
    ``AdventureWorksRouter`` las dirige al alias ``aw``, cuya conexión usa el
    rol ``aw_reader`` y ``default_transaction_read_only = on``.

    No declarar ``ForeignKey`` hacia tablas ``app_*`` desde estos modelos: la
    separación es por permisos y la fuente operativa es de solo lectura.
    """

    class Meta:
        abstract = True
        managed = False
