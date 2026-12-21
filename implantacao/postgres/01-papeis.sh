#!/usr/bin/env bash
# Papéis do Rastro. O entrypoint do Postgres roda este script uma vez, no volume novo.
# Senhas lidas dos segredos pelo próprio psql (\set com crase): não passam pela
# linha de comando nem pelo ambiente.
#
# - rastro_carga / rastro_leitura / rastro_assinatura: grupos sem login. Cada migração de módulo concede
#   privilégios a eles (ver modulos/ingestao/.../0001_lote_publicado.py).
# - rastro_migrador: roda as migrações e é dono dos schemas. Não é superusuário
#   nem cria papéis.
# - rastro_api: login da API, herda rastro_leitura e rastro_assinatura (grava só as
#   assinaturas e os avisos da saída).
# - rastro_carga_app: login da carga (Fase 2), só herda rastro_carga.
set -euo pipefail

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<'SQL'
\set senha_migrador `cat /run/secrets/senha_migrador`
\set senha_api `cat /run/secrets/senha_api`
\set senha_carga `cat /run/secrets/senha_carga`

CREATE ROLE rastro_carga NOLOGIN;
CREATE ROLE rastro_leitura NOLOGIN;
CREATE ROLE rastro_assinatura NOLOGIN;
CREATE ROLE rastro_migrador LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION
    PASSWORD :'senha_migrador';
CREATE ROLE rastro_api LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION
    IN ROLE rastro_leitura, rastro_assinatura PASSWORD :'senha_api';
CREATE ROLE rastro_carga_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION
    IN ROLE rastro_carga PASSWORD :'senha_carga';

-- O migrador cria os schemas dos módulos; ninguém mais cria nada.
GRANT CREATE ON DATABASE :"DBNAME" TO rastro_migrador;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON DATABASE :"DBNAME" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"DBNAME" TO rastro_migrador, rastro_api, rastro_carga_app;
SQL
