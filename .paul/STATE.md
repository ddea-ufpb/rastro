---
description: "rastro — current position and accumulated context"
type: ProjectState
about: "rastro"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-24)

**Core value:** Moradores conseguem saber o que foi destinado à cidade deles por emendas parlamentares federais e em que pé está, em linguagem simples e com a fonte de cada dado.
**Current focus:** v0.1 — Phase 2 Ingestão PB

## Current Position

Milestone: v0.1 Initial Release
Phase: 2 of 6 (Ingestão PB) — Not started
Plan: Not started
Status: Ready to plan
Last activity: 2026-12-03 — Phase 1 complete (PRs #7, #11, #12), transitioned to Phase 2

Progress:
- Milestone: [██░░░░░░░░] 17% (1 de 6 fases)
- Phase 2: [░░░░░░░░░░] 0%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ○        ○        ○     [Ready for next PLAN]
```

## Accumulated Context

### Decisions
- PAUL na raiz cobre o sistema; inits por módulo (`modulos/*/.paul/`) depois.
- Stack: PostgreSQL 16 + FastAPI + Next.js/shadcn + Docker Compose.
- Layout: uv workspace (`modulos/<m>/` = `rastro_<m>`, `app/`, `web/`); import-linter impõe independência.
- Recorte: PB todos os anos (fases 2–5), Brasil 2025 na fase 6. Módulo `saida` mantido.
- Enterprise plan audit habilitado.
- 2026-11-24: Banco = um schema PostgreSQL por módulo (cada módulo migra o seu); contrato de leitura por views + papel rastro_leitura. Migrações Alembic (SQL explícito) + testes via testcontainers.
- 2026-12-03: Ruleset main-protegida (PR + checks python/web/compose do GitHub Actions, branch atualizado, sem bypass, sem aprovação humana obrigatória). Deploy = imagens no GHCR até a hospedagem ser definida.
- 2026-12-03: Audit 01-03 — 2 must-have + 7 strongly-recommended aplicados, 2 deferidos (atestação de imagem, backup). Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-03: 01-02 — downgrade preserva papéis e schema (alembic_version); lote nasce em_andamento; triggers deixam status desconhecido p/ o CHECK.
- 2026-12-03: Audit 01-02 — 3 must-have + 6 strongly-recommended aplicados, 2 deferidos. Verdict: conditionally acceptable → pronto p/ APPLY.
- 2026-12-03: PR #7 mesclado (29a94a1). CI restrito a código de produto (app/, src/ e tests/ dos módulos); pastas de trabalhos da disciplina em modulos/<m>/ ficam fora.
- 2026-11-24: Audit 01-01 — 3 must-have + 7 strongly-recommended aplicados, 2 deferidos (proteção da main → 01-03). Verdict: conditionally acceptable → pronto p/ APPLY.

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
- Fase 2 bloqueada pelas respostas do grupo: `.paul/perguntas-para-alunos.md` (prioridade 1: G-01..03, G-06, I-01, I-02, I-07, I-08, I-10..12, I-16).
- `CONTRATOS.md` (FI-02) só como rascunho no PR #5 (draft) — pré-requisito dos inits por módulo.
- Spec João Rafael (mesclada via PR #6) cita `modulos/ingestao/coleta-favorecidos/` inexistente no remoto.
- PRs abertos #3, #4, #5, #9 precisam de rebase na main para ganhar o check `compose` (ruleset).
- PR #9 (T2 João Rafael) aberto: adiciona pastas em modulos/ingestao/; CI já preparado (combinação testada verde).

## Session Continuity

Last session: 2026-12-03
Stopped at: Phase 1 complete, ready to plan Phase 2
Next action: /paul:plan para a Fase 2 (Ingestão PB; pesquisa do arquivo real antes)
Resume file: .paul/ROADMAP.md

---
*STATE.md — Updated after every significant action*
