---
phase: 04-medicao-entrega
plan: 02
subsystem: entrega
tags: [ollama, qwen3, dados.jsonl, sqlite, c4, stdlib, unittest]

requires:
  - phase: 04-medicao-entrega
    provides: execução gabarito-boa (40/40), medir.py, MEDICAO.md
provides:
  - execução ambiguas-resto-boa (97/97, concluida) com rodar_resto.py
  - montar.py → dados.jsonl (2 353 linhas) + dados.meta.json, idempotente
  - carregar.py (SQLite, stdlib) com três tabelas e CHECK da regra C4
  - ESQUEMA.md; C4 no PROJECT.md
affects: [04-03 relatório e PR]

key-files:
  created:
    - enriquecimento-favorecidos/rodar_resto.py
    - enriquecimento-favorecidos/montar.py
    - enriquecimento-favorecidos/carregar.py
    - enriquecimento-favorecidos/ESQUEMA.md
    - enriquecimento-favorecidos/dados.jsonl
    - enriquecimento-favorecidos/dados.meta.json
    - enriquecimento-favorecidos/execucoes/ambiguas-resto-boa/
    - enriquecimento-favorecidos/tests/test_montar.py
    - enriquecimento-favorecidos/tests/test_carregar.py
  modified:
    - .paul/PROJECT.md

key-decisions:
  - "Audit dispensado por prazo (pedido do João)"
  - "Só as 97 ambíguas fora do gabarito rodaram; as 40 vêm de gabarito-boa (mesmo código, spec, modelo, Ollama 0.40.21)"
  - "ClassificacaoFavorecido sem colunas modelo/spec: ficam no dados.meta.json"

duration: execução 1 h 47 min (14:24–16:12, ~66 s/item); código no mesmo dia
started: 2026-12-15T14:20:00-03:00
completed: 2026-12-15T20:00:00-03:00
---

# 04-02 — Entrega: dados.jsonl, carregar.py, C4

## Resultado

| AC | Estado | Prova |
| :-- | :-- | :-- |
| AC-1 execução nas 137 | ✓ com desvio | 40 de `gabarito-boa` + 97 de `ambiguas-resto-boa` (concluida, 97/97, 91 resolvidos). `montar.py` recusa metas não comparáveis |
| AC-2 dados.jsonl completo, C4 | ✓ | 2 353 linhas; parser 2 216, modelo 137; 137 com `revisar = true`; 9 não resolvidos (`teto_de_passos`); sha256 `9969a0ac…` igual em duas gerações |
| AC-3 carregar.py sem duplicar | ✓ | duas cargas: 2 353 favorecidos, 19 647 registros, 726 690 926 228 centavos, 137 revisar |
| AC-4 ESQUEMA.md | ✓ | teste garante que todo campo do `dados.jsonl` está no ESQUEMA e que os SQL de exemplo retornam linhas |
| AC-5 C4 no PROJECT.md | ✓ | requisito, decisão e métrica atualizados |

Testes: 62 OK.

## Desvios

- **Execução partida (40 + 97).** Economizou ~1 h 30. Não há evidência de repetição para os 40 dentro do conjunto das 137; só os 3 itens da fumaça. Declarado no RELATORIO §8.
- **Sem colunas modelo/spec no banco.** Rastreabilidade fica no `dados.meta.json` (sha256 de cada execução).

## Observação para o grupo

O modelo propôs `mesma_entidade_que` em 68 das 137 ambíguas. Na medição (gabarito) a baseline "sempre vazio" acerta 85%, e 15 de 17 vínculos falsos apontaram para o 1º candidato. Por isso nenhum vínculo é somado (C4).

## Commits

`7e54167` código · `873b9cb` execução das 97 · `a0d0340` dados.jsonl + RELATORIO §5
