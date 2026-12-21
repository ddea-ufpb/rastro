# Rastro

Acompanhamento das emendas parlamentares federais destinadas a um município, com o estado de
execução traduzido para linguagem que o morador entende.

> **Status:** MVP v0.1 completo: carga diária da CGU, API `/api/v1` e telas públicas para os 223
> municípios da Paraíba. Falta criar as contas de hospedagem para os endereços públicos responderem.
> Andamento detalhado em [`.paul/STATE.md`](.paul/STATE.md) e [`.paul/ROADMAP.md`](.paul/ROADMAP.md).
>
> **Disciplina:** DINF00071 — Desenvolvimento Dirigido por Especificação com Agentes · CI/UFPB · 2026.2

## Acesso

| Ambiente | Web | API |
|---|---|---|
| Local, com Docker Compose | <http://127.0.0.1:3000/> | <http://127.0.0.1:8000/api/v1/saude> · Swagger em <http://127.0.0.1:8000/docs> |
| Público (Render + Neon) | <https://rastro-web.onrender.com/> | <https://rastro-api.onrender.com/api/v1/saude> |

Depois do CI verde na `main`, o workflow *Publicar* gera as imagens
`ghcr.io/ddea-ufpb/rastro-api` e `rastro-web` (por enquanto privadas). Em seguida migra o banco no
Neon e implanta essas imagens no Render. O *Carga* atualiza os dados da CGU todo dia às 04:00 de
Recife. Os endereços públicos passam a responder depois que as contas forem criadas, como descreve o
[guia de hospedagem](implantacao/hospedagem-render-neon.md). Até lá, só o ambiente local funciona.
A divisão desse trabalho no grupo está em [`.paul/tarefas-implantacao.md`](.paul/tarefas-implantacao.md).
No plano gratuito, o primeiro acesso depois de 15 minutos parado leva cerca de 1 minuto. Para subir
o ambiente local, veja [Como rodar](#como-rodar).

---

## Telas

As telas são renderizadas no servidor e funcionam sem JavaScript e em celular. As imagens abaixo mostram
os dados reais da CGU de 18/12/2026. Há mais telas em [`docs/telas/`](docs/telas/).

| | |
|---|---|
| **Início:** busca por cidade ou por código de emenda.<br>![Início](docs/telas/01-inicio.png) | **Município:** quanto foi reservado e pago, a fase do dinheiro, as áreas e quem mais recebeu.<br>![Município](docs/telas/02-municipio.png) |
| **Emendas do município:** lista com filtros por área, ano e fase.<br>![Lista de emendas](docs/telas/03-emendas.png) | **Emenda:** a frase que responde para onde foi o dinheiro, os valores, os favorecidos e a origem de cada dado.<br>![Detalhe da emenda](docs/telas/04-emenda.png) |
| **Origem dos dados:** versão publicada e verificações diárias.<br>![Origem dos dados](docs/telas/06-dados.png) | **Termos:** o que cada fase quer dizer, com a fonte oficial.<br>![Termos](docs/telas/07-termos.png) |
| **Avisos:** assinatura anônima por município.<br>![Avisos](docs/telas/08-avisos.png) | **No celular** (390 px).<br>![Emenda no celular](docs/telas/09-emenda-celular.png) |

## API

A API pública só lê, não pede cadastro e responde em JSON. Os valores em reais vêm como texto
decimal. A referência completa, com exemplos reais, está em [`docs/API.md`](docs/API.md). O contrato
OpenAPI 3.1 está em [`contratos/openapi.json`](contratos/openapi.json), e o CI barra qualquer
divergência entre ele e o código.

```bash
curl -s "http://127.0.0.1:8000/api/v1/municipios?q=joao"
curl -s "http://127.0.0.1:8000/api/v1/municipios/2507507" | jq .manchete
# "Desde 2014, 263 emendas tiveram João Pessoa como destino: R$ 192.706.767,94 reservados, R$ 140.175.058,86 já pagos."
curl -s "http://127.0.0.1:8000/api/v1/emendas/202641410005" | jq .resposta
# "R$ 448.500,00 desta emenda já foram pagos a INSTITUTO SAO JOSE, em nov/2026. Faltam R$ 51.500,00."
```

| Rotas | O que devolvem |
|---|---|
| `/municipios`, `/municipios/{ibge}`, `/municipios/{ibge}/emendas` | Busca, resumo e lista filtrada por município |
| `/emendas/{id}`, `/emendas/{id}/citacao`, `/emendas?codigo=`, `/emendas-sem-municipio` | Detalhe com favorecidos e origem, citação e emendas sem município único |
| `/termos`, `/mudancas` | Glossário versionado e o que mudou no último lote |
| `/dados/versao-ativa`, `/dados/verificacoes` | Frescor e origem dos dados |
| `/assinaturas`, `/assinaturas/avisos` | Avisos anônimos por município |

## O problema

Emendas parlamentares destinam dinheiro federal a municípios, e o dado é público por obrigação
legal. Ainda assim, o morador não consegue responder a pergunta que importa: *aquela emenda para a
minha cidade virou alguma coisa?* O dado existe em CSV de dezenas de colunas, e o estado da execução
é descrito em vocabulário orçamentário — empenhado, liquidado, pago — que não diz nada a quem não
trabalha com orçamento público.

A consequência é que a transparência existe no papel e não existe na prática: quem fiscalizaria não
consegue ler, e quem consegue ler já é especialista.

## O que o sistema faz

Importa os dados oficiais em lotes, normaliza e guarda a proveniência de cada registro, traduz as
fases de execução para linguagem simples, expõe consulta por município e avisa quem assinou quando
alguma coisa muda entre um lote e o seguinte.

## Quem usa

| Papel | O que precisa |
|---|---|
| Morador | Saber o que foi destinado à cidade dele e em que pé está, sem vocabulário técnico |
| Jornalista local / controle social | Rastrear um valor da indicação ao pagamento, com a fonte de cada afirmação |
| Gestor municipal | Acompanhar o que está empenhado mas não executado |

## Fora de escopo (preliminar — o grupo fecha e justifica)

- Emendas estaduais e municipais: fonte e estrutura diferentes, não cabem no prazo.
- Juízo sobre mérito ou qualidade da emenda: o sistema mostra o caminho do dinheiro, não opina.
- Cruzamento com execução de obra em campo: não há fonte confiável.
- Cadastro de usuário além do necessário para assinatura de alerta.

## Módulos

Um repositório, quatro módulos independentes. Cada módulo tem persistência, API, componente
concorrente, desempenho medido e testes — os cinco, sozinho.

| # | Módulo | Responsável | O que faz |
|---|---|---|---|
| 1 | `ingestao` | João Rafael | Baixa, valida e normaliza os lotes oficiais; guarda proveniência por registro; publica o lote de forma atômica |
| 2 | `nucleo` | João Vitor Chaves | Calcula a diferença entre lotes e o estado de execução consolidado de cada emenda |
| 3 | `consulta` | Sarah Araújo | API e busca por município, parlamentar e função; agregações; contrato versionado |
| 4 | `saida` | compartilhado | Assinaturas por filtro e limiar; disparo de alerta com entrega única por assinante |

**Contrato principal:** o lote publicado. A ingestão publica; núcleo, consulta e saída leem — e
nenhum deles sabe como o CSV da origem é lido.

## Dados e privacidade

Dado público e agregado, sem titular identificado. O risco aqui não é privacidade, é **atribuição**:
uma tradução errada de fase pode fazer o sistema afirmar que um parlamentar deixou de executar algo
que ele executou. Por isso:

- Toda informação exibida carrega a fonte, o lote e a data de extração.
- A tradução de fase é tabela versionada e auditável, nunca regra escondida no código.
- O sistema não classifica, não pontua e não ranqueia parlamentares.

**Fonte:** Portal da Transparência / CGU (arquivo único de emendas, com pagamentos por favorecido) e,
para os nomes dos municípios, o IBGE. Toda tela cita a fonte. O Siga Brasil (Senado) ficou fora da v0.1.

## Stack

Decidida no `/paul:plan` a partir das três especificações do Trabalho 1. O registro das decisões e
dos pontos ainda abertos está em [`.paul/PROJECT.md`](.paul/PROJECT.md).

| Camada | Escolha |
|---|---|
| Back-end | Python 3.12, FastAPI, uv workspace (um pacote por módulo) |
| Banco | PostgreSQL 16, um schema por módulo; os módulos leem o lote publicado só por views, com papel só-leitura |
| Migrações | Alembic com SQL explícito, por módulo |
| Front-end | Next.js + TypeScript (strict) + shadcn/ui, pnpm, Node 24 |
| Implantação | Docker Compose localmente; Render (API e web) + Neon (PostgreSQL) em produção, implantado só depois do CI verde na `main` |
| CI | GitHub Actions: ruff, import-linter, pytest isolado por módulo (cobertura ≥ 80%), contrato OpenAPI + Schemathesis, lint/tipos/build do web, smoke e axe no Compose |

Recorte do MVP: emendas federais da Paraíba, todos os anos. A expansão para Brasil 2025 fica na Fase 6.

## Estrutura do repositório

```
rastro/
├── README.md               # este arquivo — brief do projeto
├── pyproject.toml, uv.lock # raiz do uv workspace (ruff, pytest, import-linter)
├── modulos/
│   ├── ingestao/           # pacote rastro_ingestao (src/, tests/, .paul/)
│   ├── nucleo/             # pacote rastro_nucleo
│   ├── consulta/           # pacote rastro_consulta
│   └── saida/              # pacote rastro_saida
├── app/                    # rastro_app: compõe as rotas dos módulos num único FastAPI
├── web/                    # telas em Next.js
├── contratos/openapi.json  # contrato da API, gerado e conferido no CI
├── docs/                   # API.md e prints das telas
├── qualidade/              # teste de carga (Locust) e baseline
├── especificacoes/         # Trabalho 1: telas e arquitetura de cada integrante
├── .paul/                  # PAUL do sistema: PROJECT, ROADMAP, STATE, planos por fase
├── compose.yaml            # banco, migração, API e web
├── implantacao/            # segredos, papéis do banco, teste de fumaça e guia de operação
├── .github/workflows/      # ci.yml, publicar.yml (imagens + deploy) e carga.yml (diária)
├── CONTRATOS.md            # contratos entre módulos e os duplos de teste
└── REQUISITOS.md           # os 82 requisitos e a situação de cada um na v0.1
```

Os módulos não importam uns aos outros: o import-linter quebra o CI se isso acontecer, e cada módulo
roda os testes num ambiente que só contém ele mesmo.

## Como rodar

### Sistema completo

```bash
implantacao/gerar-segredos.sh          # só na primeira vez
docker compose up -d --wait --build
implantacao/smoke.sh                   # confere se está tudo de pé
```

Os endereços estão em [Acesso](#acesso). Portas, segredos, papéis do banco e publicação estão em
[`implantacao/README.md`](implantacao/README.md).

### Desenvolvimento

```bash
# Python (uv ≥ 0.11, Python 3.12)
uv sync --all-packages
uv run ruff check . && uv run ruff format --check . && uv run lint-imports
uv run --exact --package rastro-ingestao pytest modulos/ingestao/tests  # um módulo, isolado
uv run pytest app
uv run uvicorn rastro_app.main:app --reload                         # /docs (precisa de RASTRO_DATABASE_URL)

# Web (Node 24, pnpm)
cd web
export NEXT_TELEMETRY_DISABLED=1
pnpm install --frozen-lockfile
pnpm dev                                                            # http://localhost:3000
pnpm lint && pnpm typecheck && pnpm build
```

Os testes do banco precisam do Docker, que sobe o PostgreSQL 16 via testcontainers.

### Importar os dados da CGU

Baixe o [arquivo único de emendas](https://portaldatransparencia.gov.br/download-de-dados/emendas-parlamentares/UNICO)
e guarde fora do Git:

```bash
export RASTRO_DATABASE_URL=postgresql+psycopg://usuario@host/banco   # banco já migrado
uv run python -m rastro_ingestao importar \
  --arquivo EmendasParlamentares.zip --data-referencia AAAA-MM-DD    # dia do Last-Modified
```

O comando publica o lote inteiro ou recusa, com o motivo, e mantém o anterior no ar. O banco do
Compose não abre porta para o host.

No Compose, o serviço `carga` faz isso sozinho todo dia às 04:00. Veja como atualizar na hora e consultar
as verificações em [`implantacao/README.md`](implantacao/README.md#carga-dos-dados).

## Artefatos de entrada do `/paul:init`

O init de cada módulo só roda depois que isto estiver no repositório:

- [ ] **FI-01 de cada integrante**, com as seções 7 e 8 escritas no nível do módulo
- [x] **CONTRATOS.md** do grupo: os quatro módulos, os contratos entre pares que se tocam e o duplo de cada contrato. O rascunho do PR #5 foi completado pelo professor.
- [ ] **Teste de independência** respondido por cada integrante
- [x] **Telas do sistema** (Trabalho 1)
- [x] **Artefatos de arquitetura** (Trabalho 1)

As telas e a arquitetura do Trabalho 1 estão em [`especificacoes/`](especificacoes/), todas no
formato arc42 enxuto (C4, ADRs em MADR, requisitos em EARS, OpenAPI 3.1, cenários de qualidade):

| Integrante | Pasta | Telas | Requisitos | ADRs | Situação |
|---|---|---|---|---|---|
| Sarah Araújo | [`sarah-araujo/`](especificacoes/sarah-araujo/) | 15 | 82 | 9 | mesclado |
| João Vitor | [`joao-vitor/`](especificacoes/joao-vitor/) | 19 | 112 | 10 | mesclado |
| João Rafael | [`joao-rafael/`](especificacoes/joao-rafael/) | 15 | 88 | 10 | mesclado |

O PAUL da raiz (`.paul/`) junta as três especificações. Onde há consenso, ele já registra a decisão.
Onde divergem, vale a resposta do grupo às
[perguntas das Fases 2 a 6](.paul/perguntas-para-alunos.md), dada nos comentários do PR #14.

## Como o trabalho é conduzido

Cada módulo roda o ciclo **Plan → Audit → Apply → Unify**: o plano declara critérios de aceitação
verificáveis, a auditoria revisa antes de qualquer código, a execução segue o plano aprovado e o
fechamento compara planejado com entregue. Para agilizar o MVP, os planos depois do 02-01 dispensam a
etapa de auditoria.

A **Fase 1 (Fundação)** é a mesma para todos os projetos da turma: scaffold com CI que falha quando
deve, banco com as restrições de dados no schema, e deploy que só publica com o CI verde. A
diferença entre os projetos começa na Fase 2.

### Roteiro (v0.1)

| Fase | Entrega | Situação |
|---|---|---|
| 1. Fundação | 01-01 scaffold + CI · 01-02 schema PostgreSQL com restrições · 01-03 Compose + publicação só com CI verde + proteção da `main` | concluída (PRs #7, #11 e #12) |
| 1.1 Hospedagem | 01.1-02 Render + Neon: deploy do commit aprovado pelo CI e carga diária agendada | pronta; falta criar as contas |
| 2. Ingestão PB | 02-01 ZIP local → lote publicado · 02-02 favorecidos · 02-03 download e carga diária | concluída |
| 3. Núcleo | 03-01 estado de execução · 03-02 tradução versionada com fonte · 03-03 mudanças entre lotes | concluída |
| 4. Consulta | 04-01 API `/api/v1` e OpenAPI · 04-02 telas · 04-03 qualidade (Schemathesis, axe, Locust) | concluída |
| 5. Saída | 05-01 assinatura anônima e avisos com entrega única | concluída |
| 6. Brasil 2025 + desempenho | Recorte nacional e metas de desempenho medidas | fora do MVP |

Os planos das fases 2 (02-02) a 5 foram supridos pelo professor com agente em 20/12/2026. Cada
PLAN e SUMMARY desses planos registra o responsável previsto.
Os contratos entre módulos estão em [`CONTRATOS.md`](CONTRATOS.md).

## Licença

MIT.
