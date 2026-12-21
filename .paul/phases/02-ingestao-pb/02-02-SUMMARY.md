---
phase: 02-ingestao-pb
plan: 02
completed: 2026-12-20
description: "Pagamentos por favorecido das emendas da PB, sem dado pessoal"
type: Summary
about: "rastro"
---

# Plano 02-02: Summary

> **Suprido.** Feito em 20/12/2026 pelo professor com agente (Claude Code), na decisão "suprir tudo já" para fechar o MVP. O responsável previsto aparece abaixo. Sem AUDIT, como decidido em 15/12.

**Responsável previsto:** João Rafael (ingestao) · **Entregue por:** professor com agente

## Resultado

- 283 testes da ingestão, cobertura 97%
- ZIP real de 18/12/2026: 15 483 pagamentos no recorte, 14 219 gravados, 902 PF, 164 EI, 198 sem identificação (1,3%)
- 67 052 linhas nacionais têm código "Sem informação" e não se ligam a nenhuma emenda: ficam fora (não dá para saber a UF de destino)

## Decisões

- Ligação por código oficial da emenda; sem código não há como ligar
- Categoria derivada da natureza jurídica; Caixa, BB e BNB são intermediários (REQ-60)
- Comentário de I-04 em importacao.py corrigido
