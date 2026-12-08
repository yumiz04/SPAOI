import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

pytestmark = pytest.mark.django_db

EXTENSION_TABLES = {
    "app_lote",
    "app_alerta",
    "app_configuracion_riesgo",
    "app_evaluacion_riesgo",
    "app_pronostico",
    "app_conversacion",
    "app_mensaje",
    "app_evento_agente",
    "app_documento",
    "app_fragmento_documento",
}

EXPECTED_CHECK_CONSTRAINTS = {
    "app_lote": {
        "app_lote_cantidad_no_negativa",
        "app_lote_caducidad_posterior",
    },
    "app_alerta": {
        "app_alerta_tipo_valido",
        "app_alerta_severidad_valida",
        "app_alerta_estado_valido",
    },
    "app_configuracion_riesgo": {
        "app_config_riesgo_cobertura_no_negativa",
        "app_config_riesgo_critica_no_negativa",
        "app_config_riesgo_variabilidad_no_negativa",
        "app_config_riesgo_critica_menor",
    },
    "app_evaluacion_riesgo": {
        "app_eval_riesgo_score_rango",
        "app_eval_riesgo_nivel_valido",
    },
    "app_pronostico": {
        "app_pronostico_horizonte_positivo",
        "app_pronostico_demanda_no_negativa",
        "app_pronostico_metodo_valido",
        "app_pronostico_ventana_positiva",
    },
    "app_mensaje": {"app_mensaje_rol_valido"},
    "app_documento": {
        "app_documento_tipo_valido",
        "app_documento_estado_valido",
        "app_documento_version_positiva",
        "app_documento_vigente_indexado",
    },
}

EXPECTED_INDEXES = {
    "app_lote": {
        "app_lote_producto_idx",
        "app_lote_ubicacion_idx",
        "app_lote_caducidad_idx",
        "app_lote_codigo_unico",
    },
    "app_alerta": {
        "app_alerta_producto_idx",
        "app_alerta_ubicacion_idx",
        "app_alerta_estado_idx",
        "app_alerta_creada_idx",
        "app_alerta_prod_ubic_idx",
        "app_alerta_estado_sev_idx",
    },
    "app_configuracion_riesgo": {"app_config_riesgo_una_activa"},
    "app_evaluacion_riesgo": {
        "app_eval_riesgo_producto_idx",
        "app_eval_riesgo_ubicacion_idx",
        "app_eval_riesgo_fecha_idx",
        "app_eval_riesgo_nivel_idx",
        "app_eval_riesgo_prod_ubic_idx",
    },
    "app_pronostico": {
        "app_pronostico_producto_idx",
        "app_pronostico_ubicacion_idx",
        "app_pronostico_fecha_idx",
        "app_pronostico_prod_ubic_idx",
    },
    "app_conversacion": {"app_conv_usuario_fecha_idx"},
    "app_mensaje": {"app_mensaje_conv_fecha_idx"},
    "app_evento_agente": {
        "app_evento_herramienta_idx",
        "app_evento_fecha_idx",
        "app_evento_ok_idx",
        "app_evento_mensaje_orden",
    },
    "app_documento": {
        "app_documento_version_unica",
        "app_documento_una_vigente",
        "app_documento_estado_idx",
        "app_documento_fecha_idx",
    },
    "app_fragmento_documento": {"app_fragmento_orden_unico", "app_fragmento_embedding_idx"},
}


def test_extension_tables_live_in_the_app_schema():
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'app'"
        )
        names = {row[0] for row in cursor.fetchall()}
    assert EXTENSION_TABLES <= names


def test_extension_tables_have_expected_check_constraints():
    with connection.cursor() as cursor:
        cursor.execute(
            """
            SELECT c.relname, con.conname
            FROM pg_constraint AS con
            JOIN pg_class AS c ON c.oid = con.conrelid
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
            WHERE n.nspname = 'app' AND con.contype = 'c'
            """
        )
        found: dict[str, set[str]] = {}
        for table, constraint in cursor.fetchall():
            found.setdefault(table, set()).add(constraint)
    for table, expected in EXPECTED_CHECK_CONSTRAINTS.items():
        assert expected <= found.get(table, set()), table


def test_extension_tables_have_expected_indexes():
    with connection.cursor() as cursor:
        cursor.execute("SELECT tablename, indexname FROM pg_indexes WHERE schemaname = 'app'")
        found: dict[str, set[str]] = {}
        for table, index in cursor.fetchall():
            found.setdefault(table, set()).add(index)
    for table, expected in EXPECTED_INDEXES.items():
        assert expected <= found.get(table, set()), table


def test_extension_migrations_are_applied():
    executor = MigrationExecutor(connection)
    applied = set(executor.loader.applied_migrations)
    assert ("core", "0001_crear_esquema_app") in applied
    for app_label in ("alerts", "assistant", "documents", "forecasting", "lots", "risk"):
        assert (app_label, "0001_initial") in applied


def test_pgvector_extension_and_column_are_available():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
        assert cursor.fetchone() is not None
        cursor.execute(
            """
            SELECT format_type(a.atttypid, a.atttypmod)
            FROM pg_attribute AS a
            JOIN pg_class AS c ON c.oid = a.attrelid
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
            WHERE n.nspname = 'app' AND c.relname = 'app_fragmento_documento'
              AND a.attname = 'embedding'
            """
        )
        assert cursor.fetchone() == ("vector(768)",)
