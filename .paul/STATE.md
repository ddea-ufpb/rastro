---
description: "rastro — current position and accumulated context"
type: ProjectState
about: "rastro"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-24)

**Core value:** Moradores conseguem saber o que foi destinado à cidade deles por emendas parlamentares federais e em que pé está, em linguagem simples e com a fonte de cada dado.
**Current focus:** v0.1 — Phase 1 Fundação

## Current Position

Milestone: v0.1 Initial Release
Phase: 1 of 6 (Fundação) — Planning
Plan: 01-03 created + audited, awaiting approval
Status: PLAN created, ready for APPLY
Last activity: 2026-12-03 — Created .paul/phases/01-fundacao/01-03-PLAN.md

Progress:
- Milestone: [░░░░░░░░░░] 0%
- Phase 1: [██████░░░░] 67%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ○        ○     [Plan created, awaiting approval]
```

## Accumulated Context

### Decisions
- PAUL na raiz cobre o sistema; inits por módulo (`modulos/*/.paul/`) depois.
- Stack: PostgreSQL 16 + FastAPI + Next.js/shadcn + Docker Compose.
- Layout: uv workspace (`modulos/<m>/` = `rastro_<m>`, `app/`, `web/`); import-linter impõe independência.
- Recorte: PB todos os anos (fases 2–5), Brasil 2025 na fase 6. Módulo `saida` mantido.
- Enterprise plan audit habilitado.
- 2026-11-24: Banco = um schema PostgreSQL por módulo (cada módulo migra o seu); contrato de leitura por views + papel rastro_leitura. Migrações Alembic (SQL explícito) + testes via testcontainers.
- 2026-12-03: Audit 01-03 — 2 must-have + 7 strongly-recommended aplicados, 2 deferidos (atestação de imagem, backup). Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-03: 01-02 — downgrade preserva papéis e schema (alembic_version); lote nasce em_andamento; triggers deixam status desconhecido p/ o CHECK.
- 2026-12-03: Audit 01-02 — 3 must-have + 6 strongly-recommended aplicados, 2 deferidos. Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-03: PR #7 mesclado (29a94a1). CI restrito a código de produto (app/, src/ e tests/ dos módulos); pastas de trabalhos da disciplina em modulos/<m>/ ficam fora.
- 2026-11-24: Audit 01-01 — 3 must-have + 7 strongly-recommended aplicados, 2 deferidos (proteção da main → 01-03). Verdict: conditionally acceptable → pronto p/ APPLY.

### Deferred Issues
| Issue | Origin | Effort | Revisit |
|-------|--------|--------|---------|
| StarletteDeprecationWarning (httpx no TestClient) | 01-01 | S | Quando FastAPI trocar o cliente |
| Dependabot/Renovate para actions por SHA | 01-01 audit | S | 01-03 |
| Ryuk (testcontainers) sem digest | 01-02 audit | S | 01-03 |
| lock_timeout/statement_timeout nas migrações | 01-02 audit | S | 01-03 |
| Quem migra em produção (CREATEROLE, dono ≠ superusuário) | 01-02 | S | 01-03 |

### Blockers/Concerns
- `CONTRATOS.md` (FI-02) só como rascunho no PR #5 (draft) — pré-requisito dos inits por módulo.
- Spec João Rafael (mesclada via PR #6) cita `modulos/ingestao/coleta-favorecidos/` inexistente no remoto.
- Proteção da `main` ausente até 01-03: CI falha mas não bloqueia merge.
- PR #9 (T2 João Rafael) aberto: adiciona pastas em modulos/ingestao/; CI já preparado (combinação testada verde).

## Session Continuity

Last session: 2026-12-03
Stopped at: Plan 01-03 created
Next action: aprovar 01-03, depois /paul:apply .paul/phases/01-fundacao/01-03-PLAN.md
Resume file: .paul/phases/01-fundacao/01-03-PLAN.md

---
*STATE.md — Updated after every significant action*
