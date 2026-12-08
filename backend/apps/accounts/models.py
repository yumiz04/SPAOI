from django.contrib.auth.models import AbstractUser


class User(AbstractUser):
    """Usuario del sistema.

    Se define desde el inicio para poder añadir campos sin migraciones
    delicadas. Los roles no son una columna: son grupos de Django
    (`administrador`, `encargado`, `analista`), creados por `setup_roles`.
    """

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self) -> str:
        return self.get_full_name() or self.username

    @property
    def role_names(self) -> list[str]:
        return sorted(self.groups.values_list("name", flat=True))
