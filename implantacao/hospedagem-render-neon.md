# Hospedagem: Render (API e web) + Neon (banco)

Decisão do professor em 20/12/2026: o MVP sai no ar em **Render + Neon, planos gratuitos**,
sem VM. É a opção F de `.paul/hospedagem-para-alunos.md`. A migração para o servidor do
LAViD continua possível: as imagens e o Compose são os mesmos.

## Como funciona

```
push na main ─► CI verde ─► Publicar
                              ├─ imagens: build e push no GHCR (sha-<commit> e main)
                              └─ implantar (ambiente "producao")
                                   1. migra o Neon com a imagem nova (rastro_migrador)
                                   2. gancho do Render da API com imgURL=…:sha-<commit>
                                   3. espera /api/v1/saude responder "versao": <commit>
                                   4. gancho do Render da web
                                   5. confere a página inicial

todo dia 07:00 UTC ─► Carga: imagem :main, `python -m rastro_ingestao atualizar` (rastro_carga_app)
```

- Nada chega à produção sem passar pelo CI, e o que vai ao ar é a imagem que o CI testou.
- O Render só troca a instância quando a nova responde ao *health check* (`/health`).
  Se a nova não sobe, a antiga continua no ar.
- Sem `vars.RASTRO_DEPLOY = sim`, os jobs `implantar` e `atualizar` não rodam. Assim o CI
  não falha antes de as contas existirem.

## Limites do plano gratuito (o que o usuário percebe)

| Item | Limite | Efeito |
|---|---|---|
| Render web service | dorme após 15 min sem acesso; 750 h/mês por conta | o primeiro acesso depois de um tempo leva ~1 min |
| Neon | 0,5 GB a 1 GB de dados; computação suspensa sem uso | primeira consulta após a pausa leva ~1 s |
| GitHub Actions agendado | pode atrasar; desligado após 60 dias sem atividade no repositório | a data da última verificação aparece em "Origem dos dados" |

O banco ocupa ~9 MB por lote importado.

## Passo a passo (uma vez, feito por quem administra)

Quem faz cada passo, e em que ordem, está em [`.paul/tarefas-implantacao.md`](../.paul/tarefas-implantacao.md).

### 1. Neon

1. Crie a conta em neon.tech e um projeto **rastro**, Postgres 16, região **AWS US East 1
   (N. Virginia)**. Ela fica perto da região Virginia do Render.
2. Em *Connection details*, copie a URL do dono (`neondb_owner`) com **"Connection pooling"
   desligado**. O host não pode ter `-pooler`, porque a migração usa advisory lock de
   sessão. Troque o nome do banco para `rastro` (crie-o em *Databases* se preciso).
3. Na sua máquina, na raiz do repositório:

   ```sh
   NEON_URL_DONO='postgresql://neondb_owner:…@ep-….us-east-1.aws.neon.tech/rastro?sslmode=require' \
     implantacao/neon/papeis.sh
   ```

   O script cria os mesmos papéis do Compose e guarda as senhas em
   `implantacao/segredos/neon_*` (fora do Git). Depois imprime três URLs. Não cole essas
   URLs em issue, PR ou chat.

### 2. Credencial do GHCR (enquanto as imagens forem privadas)

As imagens `rastro-api` e `rastro-web` estão privadas (H-05 ainda sem resposta de todos).
O Render precisa de uma credencial para baixá-las:

1. No GitHub: *Settings → Developer settings → Personal access tokens → Tokens (classic)*.
   Crie um token só com **`read:packages`** e com validade.
2. No Render: *Account settings → Registry credentials → Add*. Registry **GitHub**, com o
   seu usuário e o token.

Se o grupo decidir tornar as imagens públicas, esta credencial deixa de ser necessária.

### 3. Render: dois Web Services a partir de imagem

Para cada serviço: *New → Web Service → Existing image*.

| Campo | rastro-api | rastro-web |
|---|---|---|
| Image URL | `ghcr.io/ddea-ufpb/rastro-api:main` | `ghcr.io/ddea-ufpb/rastro-web:main` |
| Credential | a do passo 2 | a do passo 2 |
| Region | Virginia (US East) | Virginia (US East) |
| Instance type | Free | Free |
| Health check path | `/health` | `/` |
| Variáveis | `PORT=8000`<br>`RASTRO_DATABASE_URL=<URL rastro_api do passo 1>`<br>`RASTRO_URL_PUBLICA=https://rastro-web.onrender.com` | `PORT=3000`<br>`RASTRO_API_URL=https://rastro-api.onrender.com` |

O nome do serviço define o endereço. Se `rastro-api` ou `rastro-web` já estiverem tomados,
ajuste as URLs acima e as variáveis do passo 4.

Em *Settings → Deploy*, deixe **Auto-Deploy desligado** e copie o **Deploy Hook** de cada
serviço. Quem implanta é o GitHub, depois do CI.

### 4. GitHub

1. *Settings → Environments → New environment* **producao**:
   - *Deployment branches*: só `main`.
   - Secrets do ambiente:
     - `RASTRO_URL_MIGRADOR`: URL `rastro_migrador` do passo 1
     - `RASTRO_URL_CARGA`: URL `rastro_carga_app` do passo 1
     - `RENDER_GANCHO_API`: Deploy Hook da API
     - `RENDER_GANCHO_WEB`: Deploy Hook da web
2. *Settings → Secrets and variables → Actions → Variables* (do repositório):
   - `RASTRO_URL_API` = `https://rastro-api.onrender.com`
   - `RASTRO_URL_WEB` = `https://rastro-web.onrender.com`
   - `RASTRO_DEPLOY` = `sim` (só por último: liga o deploy e a carga)

### 5. Primeiro deploy e primeira carga

1. *Actions → Publicar → último run da main → Re-run all jobs* (ou faça merge de um PR).
   O job `implantar` migra o Neon e põe as duas imagens no ar.
2. *Actions → Carga → Run workflow*. A primeira carga baixa o ZIP da CGU (~47 MB) e publica
   o lote 1.
3. Abra `https://rastro-web.onrender.com`. "Origem dos dados" deve mostrar a data do lote.

## Operação

- **Ver o que está no ar:** `curl https://rastro-api.onrender.com/api/v1/saude` devolve o
  commit em `versao`.
- **Voltar uma versão:** rode de novo o *Publicar* de um commit anterior. As migrações só
  acrescentam, então a API antiga funciona no banco novo.
- **Carga fora de hora:** *Actions → Carga → Run workflow*.
- **Trocar uma senha:** apague `implantacao/segredos/neon_<papel>` e rode `papeis.sh` de
  novo. Depois atualize o segredo correspondente no GitHub ou no Render.
- **Desligar tudo:** `RASTRO_DEPLOY` diferente de `sim`. Os serviços continuam no Render
  até serem apagados lá.
