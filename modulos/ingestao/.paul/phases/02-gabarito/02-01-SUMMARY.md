---
phase: 02-gabarito
plan: 01
subsystem: ingestao
tags: [python, csv, gabarito, sorteio, lgpd]

requires:
  - phase: 01-etapa1-contrato
    provides: corpus.jsonl com os nomes do CONTRATOS.md (2 353 entidades)
provides:
  - gabarito.jsonl com 40 entidades ambíguas (sha256 d38f3a5d…60a2), commitado antes de qualquer execução do modelo
  - regras_natureza.py (parser inequívoco × ambíguo) e candidatos.py (buscar_semelhante determinístico), reaproveitáveis na Fase 3
  - PR rascunho #10 (base trabalho2/joao-rafael)
affects: [03-enriquecedor, 04-medicao-entrega]

tech-stack:
  added: []
  patterns:
    - "Gabarito datado: planilha vazia num commit, rótulos no seguinte, sha256 no meta, no commit e no PR"
    - "Planilha casada por n + razao_social, candidato por número: sobrevive ao Excel"

key-files:
  created:
    - modulos/ingestao/enriquecimento-favorecidos/regras_natureza.py
    - modulos/ingestao/enriquecimento-favorecidos/candidatos.py
    - modulos/ingestao/enriquecimento-favorecidos/sortear.py
    - modulos/ingestao/enriquecimento-favorecidos/tests/test_gabarito.py
    - modulos/ingestao/enriquecimento-favorecidos/ROTULAGEM.md
    - modulos/ingestao/enriquecimento-favorecidos/rotular.csv
    - modulos/ingestao/enriquecimento-favorecidos/gabarito.jsonl
    - modulos/ingestao/enriquecimento-favorecidos/gabarito.meta.json
  modified: []

key-decisions:
  - "QUALIFY: rótulos pré-preenchidos pelo Claude e revisados linha a linha pelo João, com desvio declarado"
  - "#13 e #19 ficam prefeitura (secretaria e fundo municipais); sem categoria orgao_municipal"
  - "Sniffer só escolhe o separador; aspas seguem o padrão do Excel (\"\")"

duration: ~3 dias corridos (27/11–30/11), com espera no checkpoint
started: 2026-11-27T13:45:00-03:00
completed: 2026-11-30T11:40:00-03:00
description: "Gabarito de 40 entidades ambíguas sorteado com semente fixa, pré-rotulado pelo Claude e revisado pelo João, commitado antes do modelo (PR #10)"
type: Summary
about: "rastro-ingestao"
---

# Phase 2 Plan 01: Gabarito de 40 itens Summary

**O `gabarito.jsonl` tem 40 entidades ambíguas, sorteadas de forma estratificada com a semente 20261127. Está commitado e enviado antes de qualquer execução do `qwen3:1.7b`. Os rótulos foram pré-preenchidos pelo Claude e revisados linha a linha pelo João. Esse desvio está declarado.**

## Performance

| Metric | Value |
|--------|-------|
| Duration | 27/11 a 30/11. Quase todo o tempo foi de espera no checkpoint de rotulagem. |
| Started | 2026-11-27 |
| Completed | 2026-11-30 |
| Tasks | 4 de 4 concluídas. Houve desvio na Task 3 (rotulagem). |
| Files | 8 criados no APPLY. No UNIFY, `sortear.py` e o teste foram alterados. |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: o parser decide o inequívoco | Pass | `test_corpus_real`: 137 ambíguas, e toda natureza é resolvida |
| AC-2: candidatos determinísticos | Pass | `TestCandidatos`: mesmo município, raiz diferente, município nulo devolve [] |
| AC-3: sorteio reprodutível | Pass (no APPLY) | A idempotência foi verificada em 27/11, no commit `b1f5162`. Não é mais re-executável, porque `gerar()` recusa sobrescrever a planilha rotulada, como projetado. |
| AC-4: rotulado por humano e validado | **Pass com desvio** | Validação OK: 40 itens, 8 categorias, candidato válido, e erro aponta a linha (`test_erros_com_linha`). Os rótulos são um pré-rótulo do Claude revisado pelo João, não rotulagem só à mão. |
| AC-5: gabarito datado antes do modelo | Pass | Commits `f3bd471` e `73d33dc` enviados. `git grep ollama\|11434` não encontra nada. PR rascunho #10. |
| AC-6: a planilha sobrevive ao Excel | Pass | O teste foi acrescentado no UNIFY (`test_salva_pelo_excel`), porque faltava. Ele cobre cp1252, vírgula, maiúscula com espaços e CNPJ/chave em notação científica. |
| AC-7: prova de ordem | Pass | Planilha vazia em `b1f5162` e preenchida em `f3bd471`. O sha256 está no meta, nos commits e no PR. |

## Verification Results

```
python -m unittest discover -s tests            → Ran 8 tests, OK
python sortear.py --consolidar                  → 40 itens; sha256 d38f3a5d…60a2
  por_categoria: osc 31, orgao_estadual 4, prefeitura 2, hospital 2, outro 1, autarquia/consorcio/empresa 0
  mesma_entidade_positivos: 6
git grep -n -i "ollama\|11434"                  → nada
varredura de CPF no diff                        → nada
rótulos de 73d33dc == rótulos de f3bd471        → True (só nota mudou: itens 6, 19, 25, 39)
```

## Task Commits

| Task | Commit | Description |
|------|--------|-------------|
| 1 e 2: parser, candidatos, sorteio, critérios e planilha vazia | `b1f5162`, `b14a5bc` | Sorteio, `ROTULAGEM.md`, `rotular.csv` vazia, LF fixo no gabarito e no meta |
| 3: rotulagem (checkpoint) | `f3bd471` | Pré-rótulo do Claude, revisão do João e desvio declarado |
| 4: consolidar, push e PR | `f3bd471`, `9ed95f6` | Gabarito, push e PR #10 rascunho |
| UNIFY: correção | `73d33dc` | Leitura de aspas, gabarito regerado (só notas) e testes AC-4/AC-6 |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Desvio de processo | 1 | O gabarito não é rótulo humano puro. Está declarado e enfraquece a validade da medição. |
| Auto-fixed | 1 | Notas truncadas no gabarito. Corrigido sem mudar nenhum rótulo. |
| Lacuna de teste | 1 | O teste AC-6 faltava e foi acrescentado no UNIFY. |

### 1. Rotulagem pré-preenchida pelo Claude (Task 3)
- **Plano:** o João rotula à mão, e nenhum LLM sugere rótulo. É o que exige o tutorial do T2, §5.4.
- **Real:** por falta de tempo, o João pediu um pré-rótulo ao Claude. Ele revisou as 40 linhas e decidiu as de julgamento: manteve #13 e #19 como `prefeitura` e aceitou o palpite #26 = `hospital`.
- **Onde está declarado:** `ROTULAGEM.md`, `gabarito.meta.json` (`rotulado_por`), mensagem de `f3bd471` e corpo do PR #10.
- **Impacto:** a Fase 4 mede a concordância do `qwen3:1.7b` com um rótulo LLM revisado por humano, não com um rótulo humano puro. O professor pode descontar no B4. Precisa estar justificado no relatório e na arguição.

### 2. Notas com aspas truncadas (auto-fix no UNIFY)
- **Achado:** na verificação do AC-4/AC-6 do UNIFY.
- **Problema:** `csv.Sniffer` devolvia `doublequote=False`. Com isso, nota com `""` (o padrão do próprio Excel) era cortada. A #19 perdeu metade do texto.
- **Correção:** o Sniffer passa a escolher só o separador.
- **Verificação:** `test_nota_com_aspas` falha sem a correção e passa com ela. Os rótulos são idênticos aos de antes.
- **Commit:** `73d33dc`. O sha256 do gabarito passou de `8eed947f…` para `d38f3a5d…`, e o modelo ainda não tinha rodado.

## Next Phase Readiness

**Ready:**
- `candidatos.buscar_semelhante` e `regras_natureza` estão prontos para virar ferramentas do agente.
- O gabarito está congelado: `d38f3a5d…60a2`.

**Concerns:**
- O gabarito é desbalanceado: 31 de 40 são `osc`. Responder sempre `osc` já dá 77,5%. A Fase 4 precisa comparar com esse baseline e reportar por categoria. `autarquia`, `consorcio` e `empresa` não têm nenhum item.
- A mesma entidade tem só 6 positivos, todos de secretaria ou fundo com o ente. Não há nenhum caso de hospital com mantenedora.
- A #26 (APMI São Mamede = `hospital`) não foi verificada fora da planilha.
- O PR #10 aponta o sha256 antigo no corpo. Precisa ser atualizado para `d38f3a5d…`.

**Blockers:**
- Nenhum. A entrega final é em 01/12.

---
*Phase: 02-gabarito, Plan: 01*
*Completed: 2026-11-30*
