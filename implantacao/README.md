# Implantação

O Rastro sobe com Docker Compose: banco (PostgreSQL 16), migração, API (FastAPI), carga diária dos dados e web (Next.js).

## Subir localmente

```bash
implantacao/gerar-segredos.sh       # uma vez; não sobrescreve segredos existentes
docker compose up -d --wait --build
implantacao/smoke.sh                # confere que está tudo de pé e com os privilégios certos
```

- API: http://127.0.0.1:8000/health
- Web: http://127.0.0.1:3000/

As portas só abrem em 127.0.0.1. Para trocar, use `RASTRO_PORTA_API` e `RASTRO_PORTA_WEB` (veja `.env.example`). O banco não publica porta.

Outros comandos:

```bash
docker compose logs -f api              # logs de um serviço
docker compose run --rm migrar          # roda a migração de novo (idempotente)
docker compose down                     # derruba e mantém os dados
docker compose down -v                  # derruba e APAGA o volume do banco
```

## Serviços e papéis do banco

| Serviço | Papel no banco | Pode |
|---------|----------------|------|
| `migrar` | `rastro_migrador` | Criar os schemas dos módulos e ser dono deles. Não é superusuário e não cria papéis |
| `api` | `rastro_api` (herda `rastro_leitura`) | Ler só as views de leitura (ex.: `ingestao.emenda_vigente`) |
| `carga` | `rastro_carga_app` (herda `rastro_carga`) | INSERT/UPDATE/DELETE nas tabelas. Não pode TRUNCATE, desligar trigger nem DROP |

O superusuário `postgres` só existe para administrar. Nenhum serviço da aplicação usa esse papel, e o `smoke.sh` falha se algum deles usar.

Os papéis são criados por `postgres/01-papeis.sh`. **Esse script só roda quando o volume é novo.** Para trocar uma senha num banco que já existe:

```bash
docker compose exec db psql -U postgres -d rastro -c "\password rastro_api"
# e grave a mesma senha em implantacao/segredos/senha_api
```

## Carga dos dados

O serviço `carga` verifica a fonte da CGU todo dia às 04:00 (America/Recife) e só baixa o arquivo se ele mudou. Um arquivo ruim é recusado, e os dados anteriores continuam no ar.

**Ao subir:** por padrão, o serviço espera as 04:00. Com `RASTRO_CARGA_AO_SUBIR=sim`, ele roda logo se não houve verificação bem-sucedida desde a última 04:00. Use `sim` em produção.

**Atualizar agora:**

```bash
docker compose exec carga sh -c 'RASTRO_DATABASE_URL="postgresql://rastro_carga_app:$(cat /run/secrets/senha_carga)@db:5432/rastro" python -m rastro_ingestao atualizar'
```

O comando mostra o relatório. Saída 0: publicou ou nada mudou. Saída 1: falhou ou recusou o arquivo. Saída 3: outra importação está em andamento. Rodar de novo não duplica dados.

**Ver as últimas verificações:**

```bash
docker compose exec db psql -U postgres -d rastro -c \
  "SELECT iniciada_em, resultado, motivo, lote_id FROM ingestao.verificacao ORDER BY id DESC LIMIT 10"
```

| Resultado | Significa |
|---|---|
| `nova_versao` | Lote novo publicado |
| `sem_mudanca` | A fonte não mudou |
| `falhou` | Veja `motivo`. Duas falhas seguidas geram uma linha `ERROR` no log do serviço |
| `ocupado` | Outra importação estava em andamento |

**Voltar para um lote anterior**, trocando `<id>` por um lote publicado:

```bash
docker compose exec db psql -U postgres -d rastro -c \
  "SET ROLE rastro_carga; UPDATE ingestao.lote_vigente SET lote_id = <id>, trocado_em = now() WHERE id = 1"
```

A troca dura até a fonte publicar um arquivo novo.

## Segredos

Os segredos ficam em `implantacao/segredos/`, pasta que está fora do Git (`.gitignore`). Cada arquivo guarda uma senha e entra no contêiner como `/run/secrets/<nome>`. Nenhuma senha fica em `compose.yaml`, em `.env` ou em variável de ambiente: o comando de cada serviço lê o arquivo na hora de montar a URL do banco.

A pasta tem permissão 0700, o que a protege dos outros usuários do host. Os arquivos têm permissão 0644 porque o Compose sem swarm monta cada segredo por bind e mantém o dono e o modo do host. Os contêineres leem esses arquivos com outro uid (`postgres`, 10001 na API, `node` no web).

## Publicação (deploy)

O workflow `.github/workflows/publicar.yml` publica as imagens no GHCR **só depois de o CI passar num push na `main`**:

- `ghcr.io/ddea-ufpb/rastro-api:sha-<commit>` e `:main`
- `ghcr.io/ddea-ufpb/rastro-web:sha-<commit>` e `:main`

As imagens são construídas a partir do mesmo commit que o CI testou. PRs, CI vermelho e forks não publicam nada. O grupo vai escolher a hospedagem entre as [opções levantadas](../.paul/hospedagem-para-alunos.md). Depois da escolha, o passo de deploy no host entra nesse mesmo job, protegido pela mesma condição.

Para usar uma imagem publicada em vez de construir localmente, defina `RASTRO_IMAGEM_API` e `RASTRO_IMAGEM_WEB` (veja `.env.example`).

## Proteção da `main`

O ruleset `main-protegida` vale para todos, inclusive para administradores:

- não aceita push direto, force-push nem deleção da `main`;
- o merge só acontece por PR, com os checks `python`, `web` e `compose` verdes (do GitHub Actions) e o branch atualizado com a `main`.

### Emergência: o CI quebrou por causa externa

Isso vale para casos como o Docker Hub fora do ar ou uma mudança no runner. Se nenhum PR consegue ficar verde, inclusive o que conserta o problema:

1. Um administrador desativa o ruleset: *Settings → Rules → main-protegida → Enforcement: Disabled*.
2. O administrador mescla só o PR do conserto.
3. O administrador reativa o ruleset na hora.
4. O administrador registra no PR o motivo e o horário em que o ruleset ficou desligado.
