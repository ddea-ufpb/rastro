---
description: "rastro-ingestao — current position and accumulated context"
type: ProjectState
about: "rastro-ingestao"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-27)

**Core value:** Todo pagamento de emenda ligada à PB chega ao banco com a entidade certa (por CNPJ) e a linha de origem, e nada é descartado sem motivo.
**Current focus:** Fase 2 — Gabarito de 40 itens

## Current Position

Milestone: v0.1 Trabalho 2
Phase: 2 of 4 (Gabarito de 40 itens)
Plan: 02-01 applied — Tasks 1–4 done
Status: APPLY complete, ready for UNIFY
Last activity: 2026-11-30 — gabarito commitado (f3bd471) e PR rascunho #10

Progress:
- Milestone: [██░░░░░░░░] 25%
- Phase 2: [░░░░░░░░░░] 0%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ✓        ○     [Ready for UNIFY]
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

- 2026-11-30 (QUALIFY): gabarito pré-rotulado pelo Claude e revisado linha a linha pelo João (desvio do plano 02-01 e do tutorial §5.4, por prazo). Declarado em ROTULAGEM.md, gabarito.meta.json e no commit f3bd471. João manteve #13 e #19 como `prefeitura` (secretaria e fundo municipais). Limitação: mede concordância com LLM + revisão, não com rótulo humano puro.
- 2026-11-30: gabarito sha256 8eed947f…5e81; osc 31/40 → métrica precisa de baseline "sempre osc" (77,5%) e resultado por categoria.

### Deferred Issues
- `assert` de um nome por CNPJ some com `python -O` (audit 01-01; rever na ingestão definitiva).
- `municipio_ibge` não produzido (ADR-0010; ingestão definitiva).

### Blockers/Concerns
- Phase 2: gabarito venceu em 26/11; rotulagem é humana (João) e precisa de commit antes da 1ª execução do modelo.
- `CONTRATOS.md` é rascunho (PR #5): `*_centavos` ainda [decidir]; pedido feito no PR #9.

### Git State
Last commit: ver `git log` da branch (commit da fase 1)
Branch: trabalho2/etapa2-joao-rafael (PR #10, draft, base trabalho2/joao-rafael); E1 em trabalho2/joao-rafael (PR #9)
Feature branches merged: none (merge é do grupo)

## Session Continuity

Last session: 2026-11-30
Stopped at: 02-01 APPLY concluído — gabarito f3bd471, PR #10
Next action: /paul:unify .paul/phases/02-gabarito/02-01-PLAN.md
Resume file: .paul/phases/02-gabarito/02-01-PLAN.md

---
*STATE.md — Updated after every significant action*
