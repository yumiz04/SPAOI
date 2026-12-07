-- Habilita pgvector en la base de datos de la aplicación.
-- Se ejecuta solo al crear el volumen db_data por primera vez.
CREATE EXTENSION IF NOT EXISTS vector;
