---
description: "rastro-ingestao — current position and accumulated context"
type: ProjectState
about: "rastro-ingestao"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-30)

**Core value:** Todo pagamento de emenda ligada à PB chega ao banco com a entidade certa (por CNPJ) e a linha de origem, e nada é descartado sem motivo.
**Current focus:** Fase 3 — Enriquecedor (parser + agente)

## Current Position

Milestone: v0.1 Trabalho 2
Phase: 3 of 4 (Enriquecedor (parser + agente))
Plan: Not started
Status: Ready to plan
Last activity: 2026-11-30 — Phase 2 complete (02-01-SUMMARY), transitioned to Phase 3

Progress:
- Milestone: [█████░░░░░] 50%
- Phase 3: [░░░░░░░░░░] 0%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ○        ○        ○     [Loop 02-01 fechado — ready for next PLAN]
```

## Accumulated Context

### Decisions
- Nomes do CONTRATOS.md (`RegistroFavorecido`, `codigo_emenda`, `*_centavos`); o resto da spec do T1.
- Plan → Audit → Apply → Unify (enterprise audit ligado).
- 2026-11-27: categorias de natureza `prefeitura`, `autarquia`, `hospital`, `osc`, `consorcio`, `empresa`, `orgao_estadual`, `outro`.
- 2026-11-27: modelo local via Ollama no Windows (WSL tem ~1 GB de RAM e só `qwen2.5:0.5b`).
- 2026-11-27: Phase 1 — campos `cnpj`, `cnpj_raiz`, `razao_social`, `natureza`, `uf`, `municipio_nome`, `registros_favorecido[]`, `quantidade_registros`, `valor_total_centavos`; dinheiro em centavos inteiros.
- 2026-11-27: "mesma entidade" = mesmo ente (prefeitura, Estado, mantenedora) no mesmo município; sorteio do gabarito estratificado com semente fixa. Motivo: no sentido estrito quase não há positivo na PB.
- 2026-11-27: E2 na branch `trabalho2/etapa2-joao-rafael`, pasta `modulos/ingestao/enriquecimento-favorecidos/`.
- 2026-11-27: Enterprise audit em 02-01-PLAN.md. Aplicados 2 must-have (planilha à prova de Excel, sha256 do gabarito no PR), 2 strongly-recommended (planilha vazia commitada antes, sem coluna de similaridade). Adiados 2. Verdict: conditionally acceptable.
- 2026-11-27: Enterprise audit em 01-01-PLAN.md. Aplicados 2 must-have (portão LGPD, regeneração em checkout limpo), 3 strongly-recommended. Adiados 2. Verdict: conditionally acceptable.

- 2026-11-30 (QUALIFY): gabarito pré-rotulado pelo Claude e revisado linha a linha pelo João (desvio do plano 02-01 e do tutorial §5.4, por prazo). Declarado em ROTULAGEM.md, gabarito.meta.json, commit f3bd471 e PR #10. João manteve #13 e #19 como `prefeitura` (secretaria e fundo municipais). Limitação: mede concordância com LLM + revisão, não com rótulo humano puro.
- 2026-11-30: gabarito final sha256 d38f3a5d…60a2 (73d33dc; corrigiu notas com aspas, rótulos iguais); osc 31/40 → métrica precisa de baseline "sempre osc" (77,5%) e resultado por categoria.

### Deferred Issues
- `assert` de um nome por CNPJ some com `python -O` (audit 01-01; rever na ingestão definitiva).
- `municipio_ibge` não produzido (ADR-0010; ingestão definitiva).

### Blockers/Concerns
- Phase 2: gabarito não é rótulo humano puro (desvio declarado); justificar no relatório e no P4.
- Phase 2: corpo do PR #10 cita o sha256 antigo (8eed947f…); atualizar para d38f3a5d….
- `CONTRATOS.md` é rascunho (PR #5): `*_centavos` ainda [decidir]; pedido feito no PR #9.

### Git State
Last commit: `feat(02-gabarito)` (ver `git log` da branch)
Branch: trabalho2/etapa2-joao-rafael (PR #10, draft, base trabalho2/joao-rafael); E1 em trabalho2/joao-rafael (PR #9)
Feature branches merged: none (merge é do grupo)

## Session Continuity

Last session: 2026-11-30
Stopped at: Phase 2 complete, ready to plan Phase 3
Next action: /paul:plan para a Phase 3 (enriquecedor)
Resume file: .paul/ROADMAP.md

---
*STATE.md — Updated after every significant action*
