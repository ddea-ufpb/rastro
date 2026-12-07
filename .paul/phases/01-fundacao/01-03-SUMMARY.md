---
phase: 01-fundacao
plan: 03
subsystem: infra
tags: [docker, compose, postgres-roles, github-actions, ghcr, rulesets, dependabot]

requires:
  - phase: 01-fundacao/01-01
    provides: CI (python, web), actions por SHA
  - phase: 01-fundacao/01-02
    provides: schema ingestao, papéis rastro_carga/rastro_leitura, CLI de migração
provides:
  - compose.yaml (db, migrar, api, web) com logins sem superusuário
  - implantacao/ (papéis, segredos, smoke, README de operação)
  - job `compose` no CI; publicar.yml (GHCR só com CI verde na main)
  - ruleset main-protegida (id 28687717)
affects: [fase 2 (serviço carga, rastro_carga_app), fase 4 (rastro_api), hospedagem]

tech-stack:
  added: [docker compose v5, ghcr, docker/build-push-action v7.4.0, docker/login-action v4.8.0, docker/setup-buildx-action v4.4.1, dependabot]
  patterns:
    - "Um papel de login por serviço, herdando só o grupo do contrato (leitura/carga)"
    - "Segredo lido do arquivo no comando do serviço; nunca em env/YAML"
    - "Smoke test único para CI e local, com prova por SQLSTATE e dono dos objetos"

key-files:
  created: [compose.yaml, app/Dockerfile, web/Dockerfile, implantacao/postgres/01-papeis.sh, implantacao/smoke.sh, implantacao/gerar-segredos.sh, implantacao/README.md, .github/workflows/publicar.yml, .github/dependabot.yml, .dockerignore, web/.dockerignore, .env.example]
  modified: [.github/workflows/ci.yml, web/next.config.ts, modulos/ingestao/src/rastro_ingestao/bd/migracoes/env.py, .gitignore]

key-decisions:
  - "Deploy = imagens no GHCR pelo SHA testado, até a hospedagem ser definida"
  - "Ruleset sem bypass e sem aprovação humana obrigatória; gate = CI"
  - "Portas do host configuráveis (RASTRO_PORTA_API/WEB), sempre 127.0.0.1"

duration: ~70min
started: 2026-12-03T16:05:00-03:00
completed: 2026-12-03T16:30:00-03:00
description: "Compose sem superusuário + smoke no CI, imagens no GHCR só com CI verde na main, e main protegida por ruleset"
type: Summary
about: "rastro"
---

# Phase 1 Plan 03: Compose, publicação gated e main protegida — Summary

**`docker compose up` sobe banco, migração, API e web sem nenhum login superusuário; o CI prova isso a cada PR; imagens só saem com CI verde na main; e a main não aceita mais merge sem os 3 checks.**

## Performance

| Metric | Value |
|--------|-------|
| Tasks | 3 de 3 (2 auto + 1 checkpoint) |
| Commits | `35ae9f0`, `1c5babc` (chmod), `61cba71` → merge `7e00e95` (PR #12) |
| CI do PR | run 47184142059: python 41 s, web 27 s, compose 60 s |
| CI da main | run 47185110538 success |
| Publicar | run 47185322862 (`workflow_run`), job imagens 68 s, success |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Compose sobe do zero | Pass | `up -d --wait --build` exit 0 (local e CI); smoke ok; 2º `up` reexecuta `migrar` (exit 0, nada aplicado) e smoke ok; db sem porta; api/web só em 127.0.0.1 |
| AC-2: Ninguém é superusuário | Pass | migrador/api/carga_app: `rolsuper`, `rolcreaterole`, `rolbypassrls` = false; tabelas pertencem a `rastro_migrador`; `rastro_api` → 42501 em `emenda`, ok na view; api/web com uid ≠ 0; read-only + cap_drop ALL + no-new-privileges |
| AC-3: Publicação só com CI verde | Pass | Após merge: `publicar` disparado por `workflow_run` do CI verde da main; `rastro-api` e `rastro-web` com tags `sha-7e00e95…` e `main` (digests `bec6ec83…`, `fc9cce37…`); `if` com conclusion/event/branch/repositório; permissões `{}` no topo e `packages: write` só no job |
| AC-4: CI prova o Compose | Pass | Job `compose` verde (smoke 2×); quebras locais pegas (abaixo) |
| AC-5: main protegida | Pass | Ruleset ativo: deletion, non_fast_forward, pull_request, status checks `python`/`web`/`compose` com `integration_id` 15368 e strict; `bypass_actors` = 0, `current_user_can_bypass=never`; `gh pr merge` com check pendente → "base branch policy prohibits the merge" (BLOCKED); após verde → CLEAN e merge |
| AC-6: Deferidos resolvidos | Pass | dependabot (actions, docker, uv, npm; semanal, agrupado, limite 5); `lock_timeout 10s`/`statement_timeout 5min` após o lock consultivo (79 testes verdes); Ryuk `testcontainers/ryuk:0.8.1` por digest no job python |

## Verification Results — quebras deliberadas

| # | Quebra | Resultado do smoke |
|---|--------|--------------------|
| 1 | `GRANT SELECT ON ingestao.emenda TO rastro_leitura` (à mão) | exit 1 — `rastro_api leu ingestao.emenda`; revertido com REVOKE, smoke ok |
| 2 | `migrar` com URL do superusuário `postgres` (override temporário, volume novo) | exit 1 — `ingestao.lote pertence a 'postgres'`; override removido, `down -v` |
| — | actionlint 1.7.12 em `ci.yml` e `publicar.yml` | exit 0 |

## Deviations from Plan

| # | Type | Deviation | Impact |
|---|------|-----------|--------|
| 1 | Auto-fix | Portas do host configuráveis (`RASTRO_PORTA_API`/`WEB`): 3000/55432 ocupadas por outros projetos no host local | Padrão continua 8000/3000; smoke lê as mesmas variáveis |
| 2 | Melhoria | Segredos por `implantacao/gerar-segredos.sh` (não só instrução no README); `openssl rand -hex 32` | Mesmo comando no CI e local; não sobrescreve |
| 3 | Auto-fix | Bit de execução não entrou no 1º commit (`core.fileMode=false` no NTFS/WSL) → `git update-index --chmod=+x` | Commit separado |
| 4 | Ajuste de prova | Quebra 2 aplicada ao `migrar` (não à API): a API ainda não conecta no banco, então o sinal confiável é o dono das tabelas | Mesmo objetivo (superusuário detectado) |
| 5 | Processo | 1ª tentativa de criar o ruleset bloqueada pelo classificador de permissões (vinha junto com `gh pr merge`); refeita após autorização explícita do usuário | Prova do merge recusado feita num commit novo no PR |
| 6 | Escopo | `web/.dockerignore` criado (contexto do build do web é `web/`) | — |

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| Token local do `gh` sem `read:packages` | Publicação conferida pelo log do job (manifests e digests) |
| Pacotes GHCR privados (pull anônimo 401) | Padrão do GHCR para pacote novo de org. Decidir visibilidade quando houver host |
| Alembic não loga nada na CLI (sem config de logging) | Inofensivo; registrar para a Fase 2 (`logging.basicConfig` no `__main__`) |

## Deferred

- Atestação de proveniência (SLSA) das imagens — junto com o passo de host
- Backup do volume do banco — com a primeira carga real (Fase 2)
- Visibilidade dos pacotes GHCR — com a hospedagem
- Logging da CLI de migração — Fase 2

## Next Phase Readiness

**Ready:** Fase 2 tem `rastro_carga_app`, CLI de migração no contêiner e o padrão de serviço one-shot para a carga.

**Concerns:** PRs abertos (#3, #4, #5, #9) precisam de rebase na main para ganhar o check `compose`.

**Blockers:** None.

---
*Phase: 01-fundacao, Plan: 03 · Completed: 2026-12-03*
