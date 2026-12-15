---
phase: 02-ingestao-pb
plan: 01
subsystem: ingestao
tags: [csv, cp1252, postgresql, copy, advisory-lock, cli]

requires:
  - phase: 01-fundacao/01-02
    provides: schema ingestao, ciclo do lote, papéis rastro_carga/rastro_leitura
provides:
  - CLI `python -m rastro_ingestao importar` (ZIP local → lote publicado e vigente)
  - emenda com 6 valores em centavos, autor, função, ação e abrangência
  - views emenda_por_lote, emenda_descartada_por_lote, descarte_por_lote
  - chave estável `SI-<ano>-<8 hex>` para emenda sem código
affects: [02-02 favorecidos, 02-03 download e carga diária, fase 3 núcleo, fase 4 consulta]

key-files:
  created:
    - modulos/ingestao/src/rastro_ingestao/{fonte_cgu,importacao,__main__}.py
    - modulos/ingestao/src/rastro_ingestao/bd/migracoes/versions/0002_emenda_pb.py
    - modulos/ingestao/tests/{test_fonte_cgu,test_importacao}.py
  modified:
    - modulos/ingestao/tests/{conftest,test_migracoes,test_restricoes,test_publicacao_concorrente}.py
    - implantacao/smoke.sh

key-decisions:
  - "Colunas da CGU lidas pelo nome, nunca pela posição"
  - "Linha descartada fica gravada com a chave da emenda"
  - "Depois de erro, quem diz se o lote foi publicado é o banco"

completed: 2026-12-15
description: "ZIP real da CGU vira lote publicado com 2 795 emendas da PB, ou é recusado sem mexer no vigente"
type: Summary
about: "rastro"
---

# Phase 2 Plan 01: ZIP local → lote publicado — Summary

**O ZIP real da CGU (14/12/2026) vira um lote publicado com 2 795 emendas da PB. Um arquivo ruim é recusado com motivo e o lote vigente não muda.**

## Acceptance Criteria Results

| Criterion | Status | Evidência |
|-----------|--------|-----------|
| AC-1: publica o lote | Pass | Testes com `SET ROLE rastro_carga`; import na imagem Docker como `rastro_carga_app` |
| AC-2: normalização fiel | Pass | Somas dos 6 valores no banco iguais às recalculadas do CSV sem usar o leitor |
| AC-3: descarte contado | Pass | Linha, motivo e chave em `emenda_descartada`; recorte = emendas + descartadas |
| AC-4: lote ruim recusado | Pass | Cada motivo, e falha injetada em 3 pontos antes do commit; vigente intacto em todos |
| AC-5: idempotência e recuperação | Pass | Segundo import do ZIP real: `sem_mudanca`; lock, órfãos e datas testados |
| AC-6: regras no banco | Pass | Violações conferidas pelo nome da constraint; 0002 → 0001 devolve o catálogo idêntico |

## Verification Results

- 205 testes em 67 s, cobertura 99% (branch). Ruff e import-linter limpos.
- `docker compose up` e `smoke.sh` num projeto isolado: ok.
- Arquivo real: 95 157 linhas lidas; 2 795 no recorte (1 415 municipal, 456 estadual, 924 múltiplo); 660 sem código; 0 descartes.
- Banco, API e web em repouso depois do import: ~120 MB de RAM.

| Quebra deliberada | Teste que pegou |
|-------------------|-----------------|
| Ler colunas pela posição | `test_coluna_nova_ou_fora_de_ordem_nao_muda_nada` |
| Sem checagem de queda | `test_queda_de_volume` |
| Trocar o vigente fora da transação | `test_falha_antes_do_commit[_tornar_vigente]`; `test_tempo_esgotado` fica preso nesta quebra e foi excluído dela |
| Sem CHECK de valor negativo | `test_nenhum_valor_negativo[pago]` |

## Deviations from Plan

1. **`connect_timeout` de 10 s (adição).** Sem ele, um banco inacessível prendia o importador por mais de 2 minutos. Apareceu em dois testes lentos.
2. **SQL para voltar o vigente** é a constante `SQL_VOLTAR_VIGENTE`, citada na docstring, para o teste executar o mesmo texto.
3. **Testes da Fase 1 ficaram mais estritos:** conferem também qual constraint recusou. Com as colunas novas, vários passariam pelo motivo errado.
4. **README.md** atualizado a pedido do usuário, fora do escopo do plano.

## Pendente

- CI remoto e revisão do João Rafael: dependem do PR, ainda não aberto.

## Next Phase Readiness

**Pronto:** `emenda_por_lote` para o núcleo; `importar()` para o download do 02-03.

**Ordem:** 02-03 antes do 02-02, que espera o grupo decidir C-03 e o alcance do limite de descartes (I-04).

---
*Phase: 02-ingestao-pb, Plan: 01 · Completed: 2026-12-15*
