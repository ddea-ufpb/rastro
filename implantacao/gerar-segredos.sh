#!/usr/bin/env bash
# Gera os segredos da implantação em implantacao/segredos/ (fora do Git).
# Não sobrescreve segredos existentes.
#
# Permissões: a pasta é 0700 (protege dos outros usuários do host). Os arquivos são
# 0644 porque o Compose sem swarm monta cada segredo por bind, mantendo dono e modo
# do host, e os contêineres leem com outro uid (postgres, 10001).
set -euo pipefail
pasta="$(dirname "$0")/segredos"
mkdir -p "$pasta"
chmod 0700 "$pasta"
for nome in senha_postgres senha_migrador senha_api senha_carga; do
  arquivo="$pasta/$nome"
  if [ ! -s "$arquivo" ]; then
    openssl rand -hex 32 | tr -d '\n' > "$arquivo"
  fi
  chmod 0644 "$arquivo"
done
echo "Segredos em $pasta"
