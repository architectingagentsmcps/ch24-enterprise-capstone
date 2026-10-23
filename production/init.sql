SELECT format('CREATE ROLE coach_owner LOGIN PASSWORD %L', btrim(pg_read_file('/run/secrets/owner'), E' \t\n\r')) \gexec
SELECT format('CREATE ROLE coach_app LOGIN PASSWORD %L', btrim(pg_read_file('/run/secrets/app'), E' \t\n\r')) \gexec
SELECT format('CREATE ROLE coach_identity LOGIN PASSWORD %L', btrim(pg_read_file('/run/secrets/identity'), E' \t\n\r')) \gexec
SELECT format('CREATE ROLE coach_temporal LOGIN CREATEDB PASSWORD %L', btrim(pg_read_file('/run/secrets/temporal'), E' \t\n\r')) \gexec
CREATE DATABASE coach OWNER coach_owner;
CREATE DATABASE identity OWNER coach_identity;
CREATE DATABASE temporal OWNER coach_temporal;
CREATE DATABASE temporal_visibility OWNER coach_temporal;
\connect coach
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT CONNECT ON DATABASE coach TO coach_app;
