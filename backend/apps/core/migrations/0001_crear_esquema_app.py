from django.db import migrations


class Migration(migrations.Migration):
    """Crea el esquema PostgreSQL donde viven las tablas propias del sistema.

    AdventureWorks ocupa los esquemas originales (person, production, sales…);
    las extensiones de SPAOI se aíslan en ``app``. Las migraciones de las apps
    ``lots``, ``alerts``, ``risk`` y ``forecasting`` dependen de esta.
    """

    initial = True

    dependencies = []

    operations = [
        migrations.RunSQL(
            sql="CREATE SCHEMA IF NOT EXISTS app",
            reverse_sql=migrations.RunSQL.noop,
        ),
    ]
