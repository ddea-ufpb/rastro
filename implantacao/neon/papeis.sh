#!/usr/bin/env bash
# Cria no Neon os mesmos papéis de implantacao/postgres/01-papeis.sh.
# Roda uma vez, na máquina de quem administra o projeto Neon (não no CI).
#
#   NEON_URL_DONO='postgresql://neondb_owner:...@ep-xxx.us-east-1.aws.neon.tech/rastro?sslmode=require' \
#     implantacao/neon/papeis.sh
#
# Use o host direto (sem "-pooler"): a migração usa advisory lock de sessão, que o
# pooler do Neon (PgBouncer em modo transação) não mantém.
#
# Gera uma senha para cada login, guarda em implantacao/segredos/neon_* (fora do Git)
# e imprime as três URLs para os segredos do GitHub e do Render. Não imprime de novo:
# se os arquivos já existem, reaproveita as senhas e só confere os papéis.
set -euo pipefail
cd "$(dirname "$0")/../.."

: "${NEON_URL_DONO:?Defina NEON_URL_DONO com a URL do dono do banco (host direto).}"
case "$NEON_URL_DONO" in
  *-pooler.*) echo "Use o host direto, sem -pooler." >&2; exit 2 ;;
esac

umask 077
mkdir -p implantacao/segredos
for papel in migrador api carga; do
  arquivo=implantacao/segredos/neon_$papel
  [ -s "$arquivo" ] || openssl rand -hex 24 > "$arquivo"
done

# As senhas entram pelo ambiente do psql, lidas com \getenv: não aparecem em `ps`.
RASTRO_SENHA_MIGRADOR=$(cat implantacao/segredos/neon_migrador) \
RASTRO_SENHA_API=$(cat implantacao/segredos/neon_api) \
RASTRO_SENHA_CARGA=$(cat implantacao/segredos/neon_carga) \
psql "$NEON_URL_DONO" -v ON_ERROR_STOP=1 -q <<'SQL'
\getenv senha_migrador RASTRO_SENHA_MIGRADOR
\getenv senha_api RASTRO_SENHA_API
\getenv senha_carga RASTRO_SENHA_CARGA
SELECT current_database() AS banco \gset

SELECT format('CREATE ROLE %I NOLOGIN', r)
FROM unnest(ARRAY['rastro_carga', 'rastro_leitura', 'rastro_assinatura']) AS r
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) \gexec

SELECT format('CREATE ROLE %I LOGIN NOCREATEDB NOCREATEROLE NOREPLICATION', r)
FROM unnest(ARRAY['rastro_migrador', 'rastro_api', 'rastro_carga_app']) AS r
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = r) \gexec

ALTER ROLE rastro_migrador PASSWORD :'senha_migrador';
ALTER ROLE rastro_api PASSWORD :'senha_api';
ALTER ROLE rastro_carga_app PASSWORD :'senha_carga';
GRANT rastro_leitura, rastro_assinatura TO rastro_api;
GRANT rastro_carga TO rastro_carga_app;

-- O migrador cria os schemas dos módulos; ninguém mais cria nada.
GRANT CREATE ON DATABASE :"banco" TO rastro_migrador;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
REVOKE ALL ON DATABASE :"banco" FROM PUBLIC;
GRANT CONNECT ON DATABASE :"banco" TO rastro_migrador, rastro_api, rastro_carga_app;
SQL

python3 - "$NEON_URL_DONO" <<'PY'
import sys
from pathlib import Path
from urllib.parse import quote, urlsplit, urlunsplit

dono = urlsplit(sys.argv[1])
host = dono.hostname + (f":{dono.port}" if dono.port else "")
for papel, login, destino in (
    ("migrador", "rastro_migrador", "GitHub, ambiente producao: RASTRO_URL_MIGRADOR"),
    ("carga", "rastro_carga_app", "GitHub, ambiente producao: RASTRO_URL_CARGA"),
    ("api", "rastro_api", "Render, serviço rastro-api: RASTRO_DATABASE_URL"),
):
    senha = Path(f"implantacao/segredos/neon_{papel}").read_text().strip()
    url = urlunsplit(("postgresql+psycopg", f"{login}:{quote(senha)}@{host}", dono.path,
                      "sslmode=require", ""))
    print(f"{destino}\n  {url}\n")
PY
