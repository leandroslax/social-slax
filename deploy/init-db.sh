#!/bin/sh
set -eu
# Entrypoint sources this once for a new volume. The generated secret is URL-safe.
# SQL travels through stdin; credentials are never printed or passed as process arguments.
app_password=$(cat /run/secrets/app_password)
printf "CREATE ROLE slax_social LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION PASSWORD '%s';\nGRANT CONNECT ON DATABASE slax_social TO slax_social;\nGRANT USAGE, CREATE ON SCHEMA public TO slax_social;\n" "$app_password" |
    psql --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" --set ON_ERROR_STOP=1
unset app_password
