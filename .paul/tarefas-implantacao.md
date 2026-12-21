# Pôr o Rastro no ar: três tarefas para o grupo

O MVP v0.1 está na `main` com o CI verde, e as imagens já são publicadas no GHCR a cada merge. O
deploy automático e a carga diária só falta ligar. Para isso, alguém precisa criar as contas no Neon
(banco) e no Render (API e web), e cadastrar os segredos no GitHub. Esse trabalho fica com o grupo,
dividido em três tarefas, uma por integrante.

O passo a passo técnico está em [`implantacao/hospedagem-render-neon.md`](../implantacao/hospedagem-render-neon.md).
Este arquivo diz **quem faz o quê, em que ordem e como mostrar que terminou**.

## Regras para os segredos

As URLs do banco, os Deploy Hooks e o token do GHCR dão acesso de escrita à produção.

- Cada um cadastra no GitHub ou no Render **os segredos que ele mesmo gerou**. Ninguém precisa
  repassar segredo para ninguém, com uma exceção: a URL `rastro_api`, que vai do T1 para o T2.
- Nunca cole um segredo em issue, PR, commit, print, grupo de WhatsApp ou e-mail.
- A URL `rastro_api` passa do João Rafael para a Sarah numa chamada de vídeo: ele dita ou cola o
  valor, e ela digita direto no Render na mesma hora. Depois ninguém guarda cópia, a não ser o
  arquivo `implantacao/segredos/neon_*` dele, que fica fora do Git.
- Se um segredo vazar, avise o grupo e troque-o na hora, como descreve
  [Operação](../implantacao/hospedagem-render-neon.md#operação).

## Ordem

```
T3a João Vitor: cria o environment "producao"
        │
        ├──► T1 João Rafael: Neon ──(URL rastro_api, em chamada)──► T2 Sarah: Render
        │        └─ segredos RASTRO_URL_MIGRADOR e RASTRO_URL_CARGA     └─ segredos RENDER_GANCHO_API e RENDER_GANCHO_WEB
        │
        └──► T3b João Vitor: variáveis, RASTRO_DEPLOY=sim, primeiro deploy e primeira carga
```

O T1 e o T2 podem andar em paralelo até o ponto em que a Sarah precisa da URL `rastro_api`. O T3b
só começa depois que os quatro segredos estiverem cadastrados.

---

## T1 — Banco no Neon · João Rafael (`ingestao`)

Faz sentido ser quem cuida da ingestão: a migração e a carga escrevem neste banco.

Siga o [passo 1 do guia](../implantacao/hospedagem-render-neon.md#1-neon).

1. Crie a conta no Neon e o projeto **rastro**: Postgres 16, região AWS US East 1, banco `rastro`.
2. Copie a URL do dono **sem pooling**: o host não pode ter `-pooler`.
3. Na sua máquina, na raiz do repositório, rode `NEON_URL_DONO='…' implantacao/neon/papeis.sh`.
   O script imprime três URLs: `rastro_migrador`, `rastro_carga_app` e `rastro_api`.
4. No GitHub, abra *Settings → Environments → producao → Environment secrets* e cadastre:
   - `RASTRO_URL_MIGRADOR`: a URL `rastro_migrador`
   - `RASTRO_URL_CARGA`: a URL `rastro_carga_app`
5. Marque uma chamada com a Sarah e passe a URL `rastro_api` para ela, como descrevem as regras
   acima.

**Pronto quando:**
- [ ] O projeto Neon existe, na região US East 1.
- [ ] `papeis.sh` rodou sem erro.
- [ ] Os dois segredos aparecem no environment `producao`. O GitHub mostra só os nomes.
- [ ] A Sarah tem a URL `rastro_api`.

## T2 — API e web no Render · Sarah (`consulta`)

Faz sentido ser quem cuida da consulta: são a API e as telas que vão para o Render.

Siga os [passos 2 e 3 do guia](../implantacao/hospedagem-render-neon.md#2-credencial-do-ghcr-enquanto-as-imagens-forem-privadas).

1. No GitHub, crie um token **clássico** só com `read:packages`, com validade de até 90 dias.
2. No Render, crie a conta e cadastre esse token em *Registry credentials*.
3. Crie os dois Web Services a partir de imagem, `rastro-api` e `rastro-web`, com a configuração
   da tabela do guia: região Virginia, plano Free e o health check de cada um. Na API, cadastre a
   variável `RASTRO_DATABASE_URL` com a URL `rastro_api` que o João Rafael passou.
4. Em cada serviço, **desligue o Auto-Deploy** e copie o Deploy Hook.
5. No GitHub, abra *Settings → Environments → producao → Environment secrets* e cadastre:
   - `RENDER_GANCHO_API`: o Deploy Hook da API
   - `RENDER_GANCHO_WEB`: o Deploy Hook da web
6. Avise o João Vitor dos endereços finais. Se `rastro-api` ou `rastro-web` já estavam tomados no
   Render, os endereços serão outros.

Se o Render não conseguir baixar a imagem (erro 401 ou 403), peça ao professor para lhe dar acesso
ao pacote no GHCR (*Package settings → Manage access*).

**Pronto quando:**
- [ ] `https://rastro-api.onrender.com/health` responde `{"status":"ok"}`.
- [ ] `https://rastro-web.onrender.com/` abre a página inicial. Os dados podem faltar até a
  primeira carga.
- [ ] O Auto-Deploy está desligado nos dois serviços.
- [ ] Os dois segredos aparecem no environment `producao`.

## T3 — Ligar o deploy e a carga · João Vitor (`nucleo`)

Faz sentido ser quem cuida do núcleo, que fica entre a ingestão e a consulta: esta tarefa junta o
trabalho dos dois outros e confere o resultado de ponta a ponta.

### T3a, antes dos outros

1. Em *Settings → Environments → New environment*, crie o **producao**.
2. Em *Deployment branches and tags*, escolha *Selected branches* e cadastre só a `main`.
3. Avise o grupo que o environment existe.

### T3b, depois do T1 e do T2

Siga os [passos 4 e 5 do guia](../implantacao/hospedagem-render-neon.md#4-github).

1. Confira se o environment `producao` tem os quatro segredos: `RASTRO_URL_MIGRADOR`,
   `RASTRO_URL_CARGA`, `RENDER_GANCHO_API` e `RENDER_GANCHO_WEB`.
2. Em *Settings → Secrets and variables → Actions → Variables*, cadastre as variáveis do
   repositório `RASTRO_URL_API` e `RASTRO_URL_WEB`, com os endereços que a Sarah passou.
3. Por último, cadastre `RASTRO_DEPLOY` = `sim`.
4. Rode *Actions → Publicar → último run da main → Re-run all jobs*. O job `implantar` precisa
   ficar verde.
5. Rode *Actions → Carga → Run workflow*. A carga precisa ficar verde e publicar o lote 1.
6. Abra o Rastro público e confira se "Origem dos dados" mostra a data do lote. Confira também uma
   cidade, por exemplo João Pessoa.
7. Atualize o `README.md` com o endereço real, se não for `rastro-web.onrender.com`, e marque as
   caixas deste arquivo no mesmo PR.

**Pronto quando:**
- [ ] O environment `producao` existe e aceita só a `main`.
- [ ] `RASTRO_DEPLOY=sim` está cadastrada.
- [ ] O job `implantar` do *Publicar* está verde.
- [ ] O *Carga* está verde e publicou o lote 1.
- [ ] `/api/v1/saude` no endereço público devolve, em `versao`, o commit da `main`.

---

## Como registrar a entrega

Quem termina uma tarefa abre um PR que só marca as caixas dela neste arquivo, com o link do run do
GitHub Actions ou o endereço que comprova cada caixa. Nunca coloque segredo no PR. O PR de cada
tarefa é o registro de quem fez.

Dúvidas sobre o passo a passo: comente no PR da tarefa ou fale com o professor.
