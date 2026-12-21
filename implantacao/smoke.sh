#!/usr/bin/env bash
# Teste de fumaça do Compose de pé. Usado no CI (job compose) e localmente.
# Sai com código ≠ 0 na primeira falha e mostra os logs.
set -euo pipefail
cd "$(dirname "$0")/.."

falha() {
  echo "FALHOU: $*" >&2
  docker compose logs --no-color --tail=50 >&2 || true
  exit 1
}

# psql dentro do contêiner do banco; senha lida do segredo lá dentro.
# uso: sql <papel> <arquivo-de-segredo> <comando>
sql() {
  docker compose exec -T db sh -c \
    "PGPASSWORD=\$(cat /run/secrets/$2) psql -h 127.0.0.1 -U $1 -d rastro -v ON_ERROR_STOP=1 -v VERBOSITY=verbose -Atc \"\$0\"" "$3"
}
sql_admin() { sql postgres senha_postgres "$1"; }

API=http://127.0.0.1:${RASTRO_PORTA_API:-8000}
echo "1. API /health, /api/v1/saude e rotas que leem o banco"
corpo=$(curl -fsS $API/health) || falha "API não respondeu"
[ "$corpo" = '{"status":"ok"}' ] || falha "/health devolveu $corpo"
curl -fsS $API/api/v1/saude | grep -q '"status":"ok"' || falha "/api/v1/saude"
curl -fsS "$API/api/v1/municipios?q=joao" | grep -q '"2507507"' || falha "busca de município"
curl -fsS $API/api/v1/termos | grep -q '"versao":1' || falha "tabela de tradução"

echo "2. Web /"
curl -fsS http://127.0.0.1:${RASTRO_PORTA_WEB:-3000}/ | grep -q "Rastro" || falha "web sem 'Rastro'"

echo "3. Migração aplicada e pelo migrador"
for esperado in ingestao:0005 nucleo:0001 saida:0001; do
  schema=${esperado%%:*}
  versao=$(sql_admin "SELECT version_num FROM $schema.alembic_version")
  [ "$versao" = "${esperado#*:}" ] || falha "$schema na versão '$versao'"
done
dono=$(sql_admin "SELECT tableowner FROM pg_tables WHERE schemaname = 'ingestao' AND tablename = 'lote'")
[ "$dono" = "rastro_migrador" ] || falha "ingestao.lote pertence a '$dono'"
codigo=$(docker compose ps -a migrar --format '{{.ExitCode}}')
[ "$codigo" = "0" ] || falha "migrar saiu com $codigo"

echo "4. Nenhum login da aplicação é superusuário"
super=$(sql_admin "SELECT count(*) FROM pg_roles WHERE rolname IN ('rastro_migrador', 'rastro_api', 'rastro_carga_app') AND NOT rolsuper AND NOT rolcreaterole AND NOT rolbypassrls")
[ "$super" = "3" ] || falha "papéis de login com privilégio de administrador"

echo "5. rastro_api só lê pela view"
if saida=$(sql rastro_api senha_api "SELECT count(*) FROM ingestao.emenda" 2>&1); then
  falha "rastro_api leu ingestao.emenda"
fi
echo "$saida" | grep -q "42501" || falha "erro inesperado: $saida"
sql rastro_api senha_api "SELECT count(*) FROM ingestao.emenda_vigente" >/dev/null \
  || falha "rastro_api não lê a view"

if saida=$(sql rastro_api senha_api "DELETE FROM saida.aviso" 2>&1); then
  falha "rastro_api apagou avisos"
fi
echo "$saida" | grep -q "42501" || falha "erro inesperado: $saida"

echo "6. rastro_carga_app conecta"
sql rastro_carga_app senha_carga "SELECT 1" >/dev/null || falha "rastro_carga_app sem login"

echo "7. Contêineres da aplicação sem root"
for s in api web carga; do
  uid=$(docker compose exec -T "$s" id -u)
  [ "$uid" != "0" ] || falha "$s roda como root"
done

echo "8. Carga de pé, sem porta e com o papel certo"
[ "$(docker compose ps carga --format '{{.Health}}')" = "healthy" ] || falha "carga não está saudável"
portas=$(docker compose ps carga --format '{{.Ports}}')
[[ "$portas" != *"->"* ]] || falha "carga publica porta: $portas"
# A URL está no ambiente do processo principal, não no do exec.
papel=$(docker compose exec -T carga python -c "
import psycopg
linhas = open('/proc/1/environ').read().split(chr(0))
url = dict(v.split('=', 1) for v in linhas if '=' in v)['RASTRO_DATABASE_URL']
with psycopg.connect(url.replace('+psycopg', '', 1), connect_timeout=10) as c:
    print(c.execute('SELECT current_user').fetchone()[0])
") || falha "carga não conecta no banco"
[ "$papel" = "rastro_carga_app" ] || falha "carga conecta como '$papel'"

echo "smoke ok"
