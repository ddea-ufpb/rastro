---
phase: 01-fundacao
plan: 02
subsystem: database
tags: [postgresql, alembic, psycopg, testcontainers, triggers, check-constraints, roles]

requires:
  - phase: 01-fundacao/01-01
    provides: workspace uv, isolamento --exact, cobertura 80%, CI
provides:
  - schema `ingestao` com contrato do lote publicado (fonte, lote, lote_vigente, emenda)
  - view `ingestao.emenda_vigente` + papel `rastro_leitura` (contrato de leitura)
  - papel `rastro_carga` (só DML)
  - `rastro_ingestao.bd`: migrar/rebaixar + CLI com lock consultivo
  - fixtures de banco de teste (testcontainers ou RASTRO_TEST_DATABASE_URL)
affects: [01-03 compose/deploy, fase 2 ingestão, fase 3 núcleo, fase 4 consulta]

tech-stack:
  added: [alembic 1.20.1, sqlalchemy 2.1.9, psycopg 3.3.9, testcontainers 4.15.0]
  patterns:
    - "Regras de dado no PostgreSQL (CHECK nomeado, índice parcial, triggers), testadas por SQLSTATE"
    - "Migrações dentro do pacote, config Alembic em código, version table no schema do módulo"
    - "Funções de trigger com search_path fixo, sem SECURITY DEFINER"

key-files:
  created:
    - modulos/ingestao/src/rastro_ingestao/bd/__init__.py
    - modulos/ingestao/src/rastro_ingestao/bd/__main__.py
    - modulos/ingestao/src/rastro_ingestao/bd/migracoes/env.py
    - modulos/ingestao/src/rastro_ingestao/bd/migracoes/versions/0001_lote_publicado.py
    - modulos/ingestao/tests/{conftest,test_migracoes,test_restricoes,test_publicacao_concorrente}.py
  modified: [modulos/ingestao/pyproject.toml, uv.lock]

key-decisions:
  - "Downgrade preserva papéis (cluster) e o schema (guarda alembic_version)"
  - "Lote nasce em_andamento (trigger BEFORE INSERT)"
  - "Status fora do domínio fica para o CHECK (23514); triggers só julgam transições entre status válidos"

patterns-established:
  - "Helpers de teste só via fixtures (conftest não é importável em --import-mode=importlib)"
  - "Concorrência de migração testada com processos, não threads (contexto Alembic é global)"

duration: ~75min
started: 2026-12-03T15:20:00-03:00
completed: 2026-12-03T15:45:00-03:00
description: "Schema ingestao com o contrato do lote publicado imposto pelo PostgreSQL, 79 testes com PG 16 real e CI verde (PR #11)"
type: Summary
about: "rastro"
---

# Phase 1 Plan 02: Schema `ingestao` com contrato do lote publicado — Summary

**Lote publicado imutável, um único vigente, proveniência obrigatória e leitura só pela view — tudo imposto pelo PostgreSQL, com 79 testes que violam cada regra e CI verde no PR #11.**

## Performance

| Metric | Value |
|--------|-------|
| Tasks | 4 de 4 (3 auto + 1 checkpoint) |
| Testes | 79 (ingestao), cobertura 96,3% branch |
| Commit | `30b87e0` (branch `fase1/01-02-schema`, PR #11) |
| CI remoto | run 47174847255: python 40 s (79 testes em 16 s), web 27 s, success |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Migração reversível e isolada | Pass | head→base→head; `ingestao.alembic_version`, nada em `public`; papéis sobrevivem; CLI `downgrade` sem flag → 2; 2 processos migrando juntos → ambos 0, uma versão |
| AC-2: Ciclo de vida do lote | Pass | 23 casos (23514/23505/23503/P0001); 2 `falhou` com mesmo sha + retentativa aceitos; DELETE de publicado e TRUNCATE (inclusive CASCADE, como superusuário) → P0001 |
| AC-3: Um vigente, publicado | Pass | id=2 → 23514; segunda linha id=1 → 23505; alvo validado/em_andamento → P0001; inexistente → 23503; DELETE → P0001; troca em transação ok |
| AC-4: Proveniência + imutabilidade | Pass | NULLs → 23502; vazios/faixas → 23514; INSERT/UPDATE/DELETE/mover em lote não `em_andamento` → P0001 |
| AC-4b: Sem emenda em lote sendo fechado | Pass (adaptado) | Ver desvio 3. INSERT bloqueia atrás da validação e falha com P0001; validação com `lock_timeout` falha (55P03) enquanto há INSERT em curso |
| AC-5: Contrato de leitura | Pass | `rastro_leitura` vê só o vigente pela view; SELECT/DML/CREATE nas tabelas → 42501. `rastro_carga`: INSERT ok; TRUNCATE, DISABLE TRIGGER, DROP TABLE/TRIGGER, CREATE, `session_replication_role` → 42501 |
| AC-6: Troca atômica sob leitura | Pass | 8 leitoras × 50 trocas, 0 misturas, 0 erros; leitora REPEATABLE READ com 2 consultas sempre no mesmo lote |
| AC-7: Testes no CI | Pass | testcontainers no ubuntu-latest sem tocar `ci.yml`; imagem por digest; `RASTRO_TEST_DATABASE_URL` suportada |

## Verification Results — quebras deliberadas

Revert por backup + `cmp` após cada uma; baseline da réplica do job python: exit 0.

| # | Quebra | Teste que pegou | Exit | Erro |
|---|--------|-----------------|------|------|
| a | sem CHECK `lote_publicado_tem_data` | `publicado sem publicado_em`, `publicado_em com outro status` | 1 | DID NOT RAISE |
| b | índice único não parcial | `test_dois_lotes_falhos_com_mesmo_sha256` | 1 | UniqueViolation `lote_fonte_sha256_unico` |
| c | `GRANT SELECT ON emenda TO rastro_leitura` | `SELECT * FROM ingestao.emenda` | 1 | DID NOT RAISE |
| d | sem `FOR SHARE` no trigger de emenda | os 2 testes de corrida | 1 | INSERT não esperou; emenda entrou no lote validado |
| e | sem `pg_advisory_xact_lock` (extra) | `test_migracoes_concorrentes` | 1 | 2º processo falha (`CREATE SCHEMA IF NOT EXISTS` / duplicata) |

## Accomplishments

- Promessa central de atribuição ("o que foi exibido em qualquer data é reconstruível") passa a ser estrutural: lote publicado não muda nem some.
- Contrato de leitura pronto para núcleo/consulta: view + papel, imposto por privilégio.
- Corrida real (READ COMMITTED + FK só com KEY SHARE) identificada na auditoria, provada e fechada.

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Spec corrigida na execução | 3 | Nenhum ganho perdido; AC mais estritos |
| Auto-fixed | 3 | Técnicos |
| Scope additions | 1 | Trigger de nascimento do lote |

1. **Texto da Task 1 vs AC-1 (pós-audit):** Task 1 pedia `pg_roles` sem os papéis depois do base; o AC-1 auditado manda preservar. Seguido o AC.
2. **Schema fica no downgrade:** `ingestao.alembic_version` mora nele; apagar o schema quebraria o próprio Alembic. "Nenhum objeto" = só a tabela de versão (vazia) sobra.
3. **AC-4b adaptado:** lote `validado` já recusa emenda, então a janela perigosa é `em_andamento → validado` (não `validado → publicado`). Testadas as duas ordens.
4. **Adição: `lote_nasce_em_andamento`** — INSERT direto como `publicado` pulava o ciclo (lote publicado vazio podia virar vigente).
5. **Triggers deixam status desconhecido para o CHECK** — senão o CHECK `lote_status_valido` era inalcançável (P0001 no lugar de 23514).
6. **Concorrência de migração por processos** — `alembic.context` é global; threads davam `KeyError('config')`. Processos = cenário real (2 contêineres).
7. **`testcontainers.community.postgres`** — import antigo deprecado.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| `from conftest import` falha com `--import-mode=importlib` | Helpers via fixtures; tipos só sob `TYPE_CHECKING` |
| `DELETE FROM emenda_vigente` dá 55000 (view não atualizável) antes do 42501 | Caso removido; os 42501 das tabelas cobrem a regra |
| Porta 55432 ocupada por outro projeto local | Contêiner de inspeção em 55499; testes usam porta aleatória |

## Deferred (da auditoria, mantidos)

- Ryuk sem digest (revisar com Dependabot, 01-03)
- `lock_timeout`/`statement_timeout` nas migrações (01-03, quando houver leitores)
- Migração precisa de CREATEROLE para criar papéis: definir no 01-03 quem migra em produção (papel dono ≠ superusuário)

## Next Phase Readiness

**Ready:** schema e papéis para o Compose do 01-03 (papéis com LOGIN herdando `rastro_carga`/`rastro_leitura`); CLI de migração para rodar na subida do contêiner.

**Concerns:** superusuário ainda contorna tudo; o 01-03 precisa garantir que nenhum processo da aplicação use superusuário.

**Blockers:** None.

---
*Phase: 01-fundacao, Plan: 02 · Completed: 2026-12-03*
