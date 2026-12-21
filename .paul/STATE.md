---
description: "rastro — current position and accumulated context"
type: ProjectState
about: "rastro"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-24)

**Core value:** Moradores conseguem saber o que foi destinado à cidade deles por emendas parlamentares federais e em que pé está, em linguagem simples e com a fonte de cada dado.
**Current focus:** v0.1 — MVP completo no branch; falta PR, merge e criar as contas do Render e do Neon

## Current Position

Milestone: v0.1 Initial Release
Phase: 1.1 a 5 completas; fase 6 fora do MVP
Plan: todos os planos da v0.1 aplicados (02-02, 03-01..03, 04-01..03, 05-01 e 01.1-02 supridos em 2026-12-20)
Status: Loop closed; falta o checkpoint humano do 01.1-02 (contas Neon/Render e segredos)
Last activity: 2026-12-20 — lacunas supridas

Progress:
- Milestone: [█████████░] 5 de 5 fases do MVP (fase 6 fora)

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ✓        ✓     [Loop complete - ready for next PLAN]
```

## Accumulated Context

### Decisions
- PAUL na raiz cobre o sistema; inits por módulo (`modulos/*/.paul/`) depois.
- Stack: PostgreSQL 16 + FastAPI + Next.js/shadcn + Docker Compose.
- Layout: uv workspace (`modulos/<m>/` = `rastro_<m>`, `app/`, `web/`); import-linter impõe independência.
- Recorte: PB todos os anos (fases 2–5), Brasil 2025 na fase 6. Módulo `saida` mantido.
- 2026-11-24: Banco = um schema PostgreSQL por módulo (cada módulo migra o seu); contrato de leitura por views + papel rastro_leitura. Migrações Alembic (SQL explícito) + testes via testcontainers.
- 2026-12-03: Ruleset main-protegida (PR + checks python/web/compose do GitHub Actions, branch atualizado, sem bypass, sem aprovação humana obrigatória). Deploy = imagens no GHCR até a hospedagem ser definida.
- 2026-12-03: Audit 01-03 — 2 must-have + 7 strongly-recommended aplicados, 2 deferidos (atestação de imagem, backup). Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-03: 01-02 — downgrade preserva papéis e schema (alembic_version); lote nasce em_andamento; triggers deixam status desconhecido p/ o CHECK.
- 2026-12-03: Audit 01-02 — 3 must-have + 6 strongly-recommended aplicados, 2 deferidos. Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-03: PR #7 mesclado (29a94a1). CI restrito a código de produto (app/, src/ e tests/ dos módulos); pastas de trabalhos da disciplina em modulos/<m>/ ficam fora.
- 2026-11-24: Audit 01-01 — 3 must-have + 7 strongly-recommended aplicados, 2 deferidos (proteção da main → 01-03). Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-15: Grupo respondeu às perguntas nos comentários do PR #14. Responsáveis: João Rafael `ingestao`, João Vitor `nucleo`, Sarah `consulta`, `saida` compartilhado. T2 e modelo local fora do produto na v0.1.
- 2026-12-15: I-04 = queda > 1% do recorte recusa o lote; I-16 = valor negativo descarta a linha (votos do João Vitor, escolhidos pelo usuário).
- 2026-12-15: Fase 2 em 3 planos: 02-01 ZIP local → lote publicado; 02-02 favorecidos; 02-03 download, agendamento e serviço `carga`.
- 2026-12-15: CSV da CGU passou de 28 para 29 colunas entre 26/10 e 19/11: ler por nome. Chave `SI-` (REQ-57) estável em 3 arquivos reais da PB.
- 2026-12-15: Audit 02-01 — 3 must-have + 9 strongly-recommended aplicados, 3 deferidos. Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-15: Audit dispensado nos planos seguintes até o lançamento do MVP (v0.1), por decisão do usuário, para agilizar. O README (linha 158) ainda descreve o ciclo com Audit.
- 2026-12-15: Hospedagem é prioridade: fase 1.1, logo após o UNIFY do 02-01. Deploy automático por SSH após CI verde na main; host gratuito agora, possível LAViD depois; domínio como variável. Os alunos escolhem o host em `.paul/hospedagem-para-alunos.md` (H-01 a H-07); o 01.1-01 espera a resposta.
- 2026-12-15: 02-03 vem antes do 02-02, que depende de C-03 e I-04.
- 2026-12-20: Professor decidiu "suprir tudo já": tudo que faltava conta como não entregue pelos alunos. C-03 = só "destinadas". Fase 6 fora do MVP. Hospedagem = Render + Neon gratuitos (01.1-02), sem VM.
- 2026-12-20: Contrato entre módulos só por SQL (views e funções); estado e mudanças calculados na leitura. CONTRATOS.md e REQUISITOS.md supridos.
- 2026-12-20: Favorecidos: só CNPJ e unidade gestora; PF e EI sem nome, só contagem; SI- repetida descarta as linhas em vez de recusar o lote.

### Deferred Issues
| Issue | Origin | Effort | Revisit |
|-------|--------|--------|---------|
| StarletteDeprecationWarning (httpx no TestClient) | 01-01 | S | Quando FastAPI trocar o cliente |
| Atestação de proveniência (SLSA) das imagens | 01-03 audit | S | Com o host |
| Backup do volume do banco | 01-03 audit | M | Fase 2 (1ª carga real) |
| Visibilidade dos pacotes GHCR (hoje privados) | 01-03 | S | Com o host |
| Logging da CLI de migração (Alembic silencioso) | 01-03 | S | Fase 2 |

### Git State
Last merge: 7e00e95 (PR #12) na main; fechamento em branch fase1/fechamento (PR, ruleset ativo)

### Blockers/Concerns
- G-07 (datas de entrega) sem resposta. G-04: grupo a favor de 1 aprovação obrigatória; ruleset ainda não mudou.
- Checkpoint humano do 01.1-02 delegado ao grupo em 2026-12-20: T1 Neon (João Rafael), T2 Render (Sarah), T3 environment e ligar o deploy (João Vitor). Ver .paul/tarefas-implantacao.md.
- PRs #3, #4 e #5 precisam receber a main (merge, não rebase, no #3 e #4: o relatório cita hashes). #9 e #18 estão com CI verde.
- Dependabot: #15 falha em `compose`, #21 falha em `web`.

## Session Continuity

Last session: 2026-12-15
Stopped at: 02-01 e 02-03 fechados, nada commitado (branch fase2/02-01-importacao)
Next action: commit, push e PR da branch, para o CI rodar e o grupo responder às perguntas de hospedagem
Resume file: .paul/phases/02-ingestao-pb/02-03-SUMMARY.md

---
*STATE.md — Updated after every significant action*
