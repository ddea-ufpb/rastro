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
Phase: 3 of 4 (Enriquecedor (parser + agente)) — Applying
Plan: 03-01 executado (3/3 tasks), aguardando UNIFY
Status: APPLY complete, ready for UNIFY
Last activity: 2026-12-02 — APPLY 03-01: 32 testes OK sem rede; fumaça com qwen3:1.7b, 3/3 resolvidos

Progress:
- Milestone: [█████░░░░░] 50%
- Phase 3: [████████░░] 80%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ✓        ○     [Applied, awaiting UNIFY]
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

- 2026-11-30: Enterprise audit em 03-01-PLAN.md. Aplicados 4 must-have (semântica de buscar_semelhante, passo com várias tool_calls, recusa de sobrescrever, teste de vazamento do gabarito), 5 strongly-recommended (aborto com status, num_ctx, seed, traco.jsonl, sha256 do código). Adiados 4. Verdict: conditionally acceptable.
- 2026-11-30 (QUALIFY): gabarito pré-rotulado pelo Claude e revisado linha a linha pelo João (desvio do plano 02-01 e do tutorial §5.4, por prazo). Declarado em ROTULAGEM.md, gabarito.meta.json, commit f3bd471 e PR #10. João manteve #13 e #19 como `prefeitura` (secretaria e fundo municipais). Limitação: mede concordância com LLM + revisão, não com rótulo humano puro.
- 2026-11-30: gabarito final sha256 d38f3a5d…60a2 (73d33dc; corrigiu notas com aspas, rótulos iguais); osc 31/40 → métrica precisa de baseline "sempre osc" (77,5%) e resultado por categoria.

- 2026-12-02 (APPLY 03-01): fumaça com spec boa resolveu 3/3 no contrato, mas classificou 3 associações como prefeitura/outro (esperado osc). Não é medição; spec boa não ajustada (boundary). Tempo ~90–175 s/item em CPU (sem GPU, 7,8 GB RAM).

### Deferred Issues
- `assert` de um nome por CNPJ some com `python -O` (audit 01-01; rever na ingestão definitiva).
- `municipio_ibge` não produzido (ADR-0010; ingestão definitiva).

### Blockers/Concerns
- Phase 2: gabarito não é rótulo humano puro (desvio declarado); justificar no relatório e no P4.
- `CONTRATOS.md` é rascunho (PR #5): `*_centavos` ainda [decidir]; pedido feito no PR #9.

### Git State
Last commit: `feat(02-gabarito)` (ver `git log` da branch)
Branch: trabalho2/etapa2-joao-rafael (PR #10, draft, base trabalho2/joao-rafael); E1 em trabalho2/joao-rafael (PR #9)
Feature branches merged: none (merge é do grupo)

## Session Continuity

Last session: 2026-12-02
Stopped at: APPLY 03-01 concluído; UNIFY pendente
Next action: /paul:unify .paul/phases/03-enriquecedor/03-01-PLAN.md
Resume file: .paul/phases/03-enriquecedor/03-01-PLAN.md
Resume context:
- Prazo final do T2 era 01/12/2026 (já passou em 02/12)
- Ollama do WSL parado e desabilitado; Ollama do Windows 0.40.18 com qwen3:1.7b em :11434 (subir o app se reiniciar)
- Medição de 40 itens deve levar ~1–2 h por spec em CPU
- Gabarito congelado d38f3a5d…60a2; declaração de pré-rótulo não muda

---
*STATE.md — Updated after every significant action*
