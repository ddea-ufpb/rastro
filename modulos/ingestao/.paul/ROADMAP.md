---
description: "rastro-ingestao — milestone and phase structure"
type: Roadmap
about: "rastro-ingestao"
---

# Roadmap: rastro-ingestao

## Overview

Módulo `ingestao` do Rastro, começando pelo Trabalho 2 do João Rafael: corpus de favorecidos PJ alinhado ao contrato do grupo, depois enriquecimento com modelo local e entrega consumível.

## Current Milestone
**v0.1 Trabalho 2** (v0.1.0)
Status: ✅ Complete
Completed: 2026-12-15

## Next Milestone
Run /paul:discuss-milestone or /paul:milestone to define. Candidata: ingestão definitiva no PostgreSQL (Fase 2 do produto, `.paul/` da raiz).

## Completed Milestones

<details>
<summary>v0.1 Trabalho 2 - 2026-12-15 (4 phases)</summary>

| Phase | Name | Plans | Completed |
|-------|------|-------|-----------|
| 1 | Etapa 1 no contrato e enviada | 1/1 | 2026-11-27 |
| 2 | Gabarito de 40 itens | 1/1 | 2026-11-30 |
| 3 | Enriquecedor (parser + agente) | 1/1 | 2026-12-02 |
| 4 | Medição e entrega | 3/3 | 2026-12-15 |

Arquivo: `milestones/v0.1.0-ROADMAP.md`

</details>

## Phases

| Phase | Name | Plans | Status | Completed |
|-------|------|-------|--------|-----------|
| 1 | Etapa 1 no contrato e enviada | 1/1 | ✅ Complete (PR #9) | 2026-11-27 |
| 2 | Gabarito de 40 itens | 1/1 | ✅ Complete (PR #10, draft) | 2026-11-30 |
| 3 | Enriquecedor (parser + agente) | 1/1 | ✅ Complete (`e2d1ba7`) | 2026-12-02 |
| 4 | Medição e entrega | 3/3 | ✅ Complete | 2026-12-15 |

## Phase Details

### Phase 1: Etapa 1 no contrato e enviada
Renomear os campos do `corpus.jsonl` para o vocabulário do `CONTRATOS.md` (`Favorecido`, `RegistroFavorecido`, `codigo_emenda`, `*_centavos`) e, onde ele não fixa nome, para o `modelo-de-dados.md` do T1. Valor vira centavos inteiros (REQ-24 do T1). Depois, rebase sobre `origin/main`, push e PR. Prazo da E1 (24/11) já passou.

### Phase 2: Gabarito de 40 itens
Sorteio reprodutível (semente fixa) de 40 entidades entre as ambíguas, planilha para rotular, rótulos **feitos à mão pelo João** (feito: pré-rótulo do Claude revisado pelo João, desvio declarado), commit datado **antes** de qualquer execução do modelo. Categorias: `prefeitura`, `autarquia`, `hospital`, `osc`, `consorcio`, `empresa`, `orgao_estadual`, `outro` (decisão de 2026-11-27).

### Phase 3: Enriquecedor (parser + agente)
Parser decide a natureza quando a `natureza` da fonte é inequívoca (~2 200 entidades). O modelo local (`qwen3:1.7b`, Ollama no Windows) decide só as ~137 ambíguas: categoria e se é a mesma entidade que outra de CNPJ diferente. Laço escrito à mão, teto configurável, lista branca, ferramentas `consultar_naturezas`, `buscar_semelhante`, `registrar`. Referência pobre e boa em arquivo.

### Phase 4: Medição e entrega
Duas execuções (spec pobre e boa) com as cinco medidas, matriz de confusão, três erros comentados e um que persistiu. `dados.jsonl`, `ESQUEMA.md`, `carregar.py`, relatório, linha da seção 5 do `CONTRATOS.md` e a decisão C4.
- 04-01: medição (✓ 2026-12-09).
- 04-02: execução nas 137 ambíguas, `dados.jsonl`, `ESQUEMA.md` e `carregar.py`, sob a C4 "o modelo só sugere" (decidida em 2026-12-09). ✓ 2026-12-15
- 04-03: `RELATORIO.md`, seções 5 e 6 do `CONTRATOS.md` (PR #5) e fechamento do PR #9. ✓ 2026-12-15

---
*Roadmap created: 2026-11-24 · phases defined: 2026-11-27 · last updated: 2026-12-15 (milestone v0.1 complete)*
