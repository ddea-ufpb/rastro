---
phase: 04-medicao-entrega
plan: 03
subsystem: entrega
tags: [relatorio, contratos, pr]

requires:
  - phase: 04-medicao-entrega
    provides: MEDICAO.md, dados.jsonl, carregar.py, ESQUEMA.md
provides:
  - RELATORIO.md do T2 (B1–B5, C1/C2/C4, reprodução, limites)
  - test_relatorio.py conferindo os números contra dados.meta.json, dados.jsonl e medidas.json
  - proposta das linhas §5/§6 do CONTRATOS.md no PR #5
  - PR #9 com descrição final e pedido de confirmação do carregar.py
affects: [entrega do T2, Fase 2 do produto]

key-files:
  created:
    - enriquecimento-favorecidos/RELATORIO.md
    - enriquecimento-favorecidos/tests/test_relatorio.py
  modified: []

key-decisions:
  - "Audit dispensado por prazo (pedido do João)"
  - "Relatório escrito antes de a execução fechar; tabela da §5 atualizada depois, protegida por teste"

duration: mesmo dia
started: 2026-12-15T15:00:00-03:00
completed: 2026-12-15T20:00:00-03:00
---

# 04-03 — Relatório e PR

## Resultado

| AC | Estado | Prova |
| :-- | :-- | :-- |
| AC-1 rubrica coberta, com fonte | ✓ | RELATORIO §0–§8 |
| AC-2 números conferidos por teste | ✓ | `test_relatorio.py`; 62 testes OK depois de regerar os dados |
| AC-3 §5/§6 propostas | ✓ | comentário no PR #5 (#issuecomment-7752583570) |
| AC-4 PR #9 pronto | ✓ | descrição trocada; pedido de confirmação (#issuecomment-7752584841); push `a0d0340` |

## Pendente (fora do nosso controle)

- Confirmação escrita de um colega de que o `carregar.py` funcionou (checklist §10 do tutorial). Quando vier, citar no RELATORIO §5.
- Merge do PR #9 e decisão do §5/§6 do CONTRATOS são do grupo.
- Vídeo (se exigido) não está neste plano.
