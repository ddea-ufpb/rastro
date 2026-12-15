---
phase: 04-medicao-entrega
plan: 01
subsystem: medicao
tags: [ollama, qwen3, medicao, gabarito, stdlib, unittest]

requires:
  - phase: 03-enriquecedor
    provides: enriquecer.py e ferramentas.py congelados em e2d1ba7, specs e referências pobre/boa, fumaça
  - phase: 02-gabarito
    provides: gabarito.jsonl de 40 itens (sha256 d38f3a5d…60a2), ROTULAGEM.md
provides:
  - medir.py com as cinco medidas do §5.4, baselines, resultado por categoria e por confiança, matriz e escolher_erros()
  - execuções gabarito-pobre e gabarito-boa (40/40, concluida) e fumaca-repeticao (3/3), versionadas
  - MEDICAO.md com 11 seções, conferido contra os medidas.json por teste
affects: [04-02 entrega e C4]

tech-stack:
  added: []
  patterns: ["número do texto conferido por teste contra o arquivo de medida", "escolha de erros por regra em código", "execução longa em janela própria, fora do Claude Code"]

key-files:
  created:
    - enriquecimento-favorecidos/medir.py
    - enriquecimento-favorecidos/tests/test_medir.py
    - enriquecimento-favorecidos/MEDICAO.md
    - enriquecimento-favorecidos/execucoes/gabarito-pobre/
    - enriquecimento-favorecidos/execucoes/gabarito-boa/
    - enriquecimento-favorecidos/execucoes/fumaca-repeticao/
    - enriquecimento-favorecidos/execucoes/gabarito-pobre-abortada-1/
  modified: []

key-decisions:
  - "Ollama atualizado de 0.40.18 para 0.40.21 antes das duas execuções; pobre e boa na mesma versão"
  - "Mínimo de RAM livre baixado de 3 para 1,5 GB por decisão do João; rodou com ~1,7 GB, sem aborto"
  - "medidas.json da fumaca-repeticao descartado: os itens não são do gabarito e as medidas saíam zeradas"

duration: ~6 dias corridos (2026-12-02 a 2026-12-09); execuções 1 h 24 min
started: 2026-12-02T11:05:00-03:00
completed: 2026-12-09T00:05:00-03:00
description: "Spec boa > pobre em todas as medidas, ambas abaixo dos baselines (natureza 40,0% × 77,5%; mesma entidade 47,5% × 85,0%), medido em 40 itens e conferido por teste"
type: Summary
about: "rastro-ingestao"
---

# Phase 4 Plan 01: Medição pobre × boa Summary

**A spec boa ganha da pobre em todas as medidas, e as duas ficam abaixo dos baselines triviais.** Natureza: 40,0% contra 17,5% (sempre `osc`: 77,5%). Mesma entidade: 47,5% contra 12,5% (sempre vazio: 85,0%). Não resolvidos: 3 contra 30 de 40. Todo número está em `medidas.json` versionado e é conferido no MEDICAO.md por teste.

## Performance

| Metric | Value |
|--------|-------|
| Duration | 2026-12-02 a 2026-12-09. As execuções levaram 44 min (pobre), 37 min (boa) e 3 min (fumaça) |
| Started | 2026-12-02T11:05-03:00 (plano) |
| Completed | 2026-12-09T00:05-03:00 |
| Tasks | 3 completed |
| Files modified | 24 no `88a1111` e 3 no `5e59f95` |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: as cinco medidas, definidas e calculadas por arquivo | Pass | `medir.py` faz a junção pela chave; ausente e não resolvido contam como erro nas duas acurácias; sha256 do gabarito conferido (código 2 se divergir); acurácia por confiança incluída |
| AC-2: baseline e resultado por categoria | Pass | Baselines calculados do gabarito: 31/40 e 34/40. Precisão e revocação por categoria. Matriz com coluna `nao_resolvido` |
| AC-3: duas execuções versionadas e reproduzíveis | Pass | 40/40 linhas em `saida` e `traco` nas duas, status `concluida`. Ollama 0.40.21, `max_passos` 6 e `timeout` 300 nas duas. sha256 de código, spec e referência iguais aos arquivos de `e2d1ba7`. A abortada-1 foi preservada, commitada e citada. A fumaça repetida foi comparada |
| AC-4: análise escrita sustentada pelos arquivos | Pass | MEDICAO.md com 11 seções. `TestMedicaoConfere` confere acurácias, não resolvidos, formato, tempo, baselines e as chaves de `escolher_erros()`. Declaração do gabarito e dados do meta presentes |
| AC-5: medição não contamina o enriquecedor | Pass | `TestIsolamento`: `enriquecer.py` e `ferramentas.py` não citam `gabarito.jsonl` nem `rotular.csv`, e `medir.py` não importa o enriquecedor |

## Verification Results

```
python -m unittest discover -s tests   → Ran 47 tests ... OK
python medir.py execucoes/gabarito-pobre → formato 40/40; natureza 7/40 = 17,5%; mesma 5/40 = 12,5%; 2660 s; nr 30
python medir.py execucoes/gabarito-boa   → formato 40/40; natureza 16/40 = 40,0%; mesma 19/40 = 47,5%; 2204 s; nr 3
git diff e2d1ba7 -- enriquecer.py ferramentas.py specs referencias → vazio
varredura de CPF (MEDICAO.md e diff) → só CNPJs de 14 dígitos de PJ; ":latest" → nenhum
```

## Accomplishments

- Duas medições completas e reproduzíveis com dois comandos. O dado bruto (`88a1111`) foi commitado antes do texto (`5e59f95`).
- Diagnóstico dos erros a partir dos traços:
  - Spec boa: 17 vínculos falsos de mesma entidade, 15 deles no primeiro candidato do `buscar_semelhante`. Das 31 OSCs, 20 foram para `prefeitura` ou `outro`.
  - Spec pobre: o modelo pôs o próprio CNPJ em `mesma_entidade_que` 70 vezes e deu 103 respostas sem chamar ferramenta.
- Insumo para a C4: com a spec boa, a confiança `alta` acerta a natureza 13/27 = 48,1%. A confiança do modelo não basta como filtro.
- Repetição: a fumaça repetiu as 3 decisões, mesmo com versão do Ollama e código diferentes.

## Task Commits

| Task | Commit | Type | Description |
|------|--------|------|-------------|
| Task 1: medir.py e testes | `88a1111` | feat | Entrou junto com as execuções; não teve commit próprio |
| Task 2: as duas execuções | `88a1111` | feat | pobre, boa, fumaca-repeticao e abortada-1, com medidas.json |
| Task 3: MEDICAO.md e commit | `5e59f95` | docs | MEDICAO.md, TestMedicaoConfere e STATE |

Push: `8c9318e..5e59f95` na `trabalho2/joao-rafael` (PR #9), feito pelo João.

## Files Created/Modified

| File | Change | Purpose |
|------|--------|---------|
| `enriquecimento-favorecidos/medir.py` | Created (219 linhas) | Medidas do §5.4, baselines, matriz, `escolher_erros()` |
| `enriquecimento-favorecidos/tests/test_medir.py` | Created (180 linhas) | 15 testes sem rede, inclusive a conferência do MEDICAO.md |
| `enriquecimento-favorecidos/MEDICAO.md` | Created (192 linhas) | Análise pobre × boa |
| `enriquecimento-favorecidos/execucoes/gabarito-{pobre,boa}/` | Created | `saida`, `traco`, `meta`, `medidas` |
| `enriquecimento-favorecidos/execucoes/fumaca-repeticao/` | Created | Repetição da fumaça (sem `medidas.json`) |
| `enriquecimento-favorecidos/execucoes/gabarito-pobre-abortada-1/` | Created | Tentativa de 02/12 interrompida por falta de RAM, 8 itens |

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| Seguir com o Ollama 0.40.21 depois da atualização | O AC-3 exige a mesma versão entre pobre e boa, e as duas rodaram na 0.40.21 | A comparação com a fumaça e com a abortada atravessa versões; isso está declarado no MEDICAO.md §8 e §9 |
| Mínimo de RAM em 1,5 GB, não 3 GB | O João não tinha como liberar mais (o Antigravity hospeda o Claude Code) | Rodou sem aborto. Os tempos valem só para estas condições (§8) |
| Execuções num script em janela própria do PowerShell, que espera a RAM, bloqueia a suspensão e para na primeira falha | Evita o reap de shell em segundo plano do Claude Code; recomendação do handoff | O script ficou no scratchpad e não foi versionado. Os comandos estão no MEDICAO.md §1 |

## Deviations from Plan

### Summary

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 1 | `medidas.json` da fumaca-repeticao removido |
| Scope additions | 1 | Contagens extras dos traços no MEDICAO.md |
| Deferred | 1 | Contagens dos traços fora do `medir.py` |

**Total impact:** nenhum AC afetado. A comparabilidade com a fumaça está declarada.

### Auto-fixed Issues

**1. Medida sem sentido na fumaça repetida**
- **Found during:** Task 2
- **Issue:** o `medir.py` mede contra o gabarito, e os 3 itens da fumaça não estão nele. O `medidas.json` saía com 0/40 e 40 ausentes.
- **Fix:** apaguei o arquivo antes do commit. A comparação da fumaça foi feita linha a linha com `fumaca/saida.jsonl` (MEDICAO.md §9).
- **Verification:** `execucoes/fumaca-repeticao/` no `88a1111` tem só `meta`, `saida` e `traco`.

### Scope additions

- **MEDICAO.md §4, §6 e §7:** vínculo falso, positivo perdido, primeiro candidato (15/17), CNPJ próprio (70 e 7) e passos sem chamada de ferramenta (103 e 4). Foram contados dos `itens` e dos `traco.jsonl` por script avulso, para explicar os erros. Não estão no `medidas.json` nem no teste de conferência.

### Deferred Items

- Levar essas contagens dos traços para o `medir.py` e para o `TestMedicaoConfere`, se a 04-02 usar esses números no relatório.

## Issues Encountered

| Issue | Resolution |
|-------|------------|
| 02/12: RAM esgotada no item 8 da pobre (Docker Desktop + WSL) | Pasta renomeada para `-abortada-1`, preservada e commitada |
| 08/12: Docker Desktop travado em "stopping" | O João derrubou o Docker (`wsl --terminate` + `Stop-Process`) |
| Instalador do Ollama atualizou para 0.40.21 ao abrir | Aceito; pobre e boa na mesma versão (ver Decisions) |
| Push bloqueado pelo auto mode | O João fez o push à mão |
| `ruff` aponta E501/E741 no `medir.py` | Não corrigido: o CI não verifica a pasta da disciplina, e o código congelado tem os mesmos avisos |

## Next Phase Readiness

**Ready:**
- Números da medição para o relatório e para a C4 (MEDICAO.md §2, §3, §4 e §10).
- `medir.py` reutilizável se a 04-02 rodar mais alguma execução (por exemplo, segundo modelo).

**Concerns:**
- O modelo fica abaixo dos baselines. Pelo §7 do tutorial isso é resultado legítimo, mas a C4 tem de tratar: com essa acurácia, o item enriquecido não entra no módulo sem revisão.
- O gabarito é pré-rótulo de LLM revisado (limitação já declarada).

**Blockers:**
- None. A 04-02 (entrega: `dados.jsonl`, `ESQUEMA.md`, `carregar.py`, relatório, seção 5 do `CONTRATOS.md` e C4) ainda precisa de plano.

---
*Phase: 04-medicao-entrega, Plan: 01*
*Completed: 2026-12-09*
