---
phase: 02-ingestao-pb
plan: 03
subsystem: ingestao
tags: [http, etag, scheduler, compose, sigkill]

requires:
  - phase: 02-ingestao-pb/02-01
    provides: importar(), lote publicado, recusa de arquivo ruim
provides:
  - comandos `atualizar` (uma vez) e `agendar` (diário às 04:00 de Recife)
  - tabela verificacao_fonte e view ingestao.verificacao
  - serviço `carga` no Compose
affects: [01.1 hospedagem, 02-02 favorecidos, fase 4 consulta]

key-files:
  created:
    - modulos/ingestao/src/rastro_ingestao/{download,atualizacao}.py
    - modulos/ingestao/src/rastro_ingestao/bd/migracoes/versions/0003_verificacao_fonte.py
    - modulos/ingestao/tests/{test_download,test_atualizacao,test_falhas_injetadas}.py
  modified:
    - modulos/ingestao/src/rastro_ingestao/{importacao,__main__}.py
    - modulos/ingestao/tests/{conftest,test_migracoes,test_restricoes}.py
    - compose.yaml
    - .env.example
    - implantacao/{smoke.sh,README.md}
    - README.md

key-decisions:
  - "ETag só vale se for do lote vigente: arquivo recusado é avaliado de novo no dia seguinte"
  - "RASTRO_CARGA_AO_SUBIR é `nao` por padrão; produção precisa definir `sim`"

completed: 2026-12-15
description: "Os dados da CGU se atualizam sozinhos todo dia, e cada verificação fica registrada"
type: Summary
about: "rastro"
---

# Phase 2 Plan 03: Atualização diária — Summary

**Com o Compose no ar, o Rastro verifica a CGU todo dia às 04:00, baixa só se o arquivo mudou e registra o resultado.**

## Acceptance Criteria Results

| Criterion | Status | Evidência |
|-----------|--------|-----------|
| AC-1: atualiza quando muda | Pass | CGU real: `nova_versao`, 2 795 emendas, 3,4 s do início ao fim |
| AC-2: não baixa sem necessidade | Pass | CGU real: segunda execução `sem_mudanca` em 0,2 s; ETag novo com mesmo conteúdo testado |
| AC-3: falha de rede não estraga | Pass | Servidor local com cada falha; nenhum arquivo temporário sobra |
| AC-4: agenda confiável | Pass, com padrão alterado | Relógio simulado; SIGTERM encerra em 0,3 s no contêiner. Ver desvio 1 |
| AC-5: lote interrompido não vaza | Pass | 20 de 20 SIGKILL: leitor só viu lotes publicados, e a execução seguinte publicou |
| AC-6: privilégio mínimo | Pass | `smoke.sh` item 8, sem acesso à CGU |

## Verification Results

- 258 testes com o ZIP real, cobertura 97% (branch). Ruff e import-linter limpos.
- RAM em repouso dos quatro serviços: ~135 MB. Banco com um lote: 9 MB.

| Quebra deliberada | Teste que pegou |
|-------------------|-----------------|
| Ignorar `Content-Length` | `test_corpo_incompleto` |
| Aceitar qualquer host | `test_redirecionamento_para_outra_origem` |
| Publicar fora da transação | `test_vinte_falhas_sem_vazamento` |
| Usar ETag de lote que não é o vigente | `test_lote_recusado_e_avaliado_de_novo` |

## Deviations from Plan

1. **Recuperação ao subir desligada por padrão.** O AC-4 pedia que rodasse sempre, mas o CI sobe o Compose e não deve acessar a CGU, e `.github/` estava fora do escopo. **O deploy (01.1-01) precisa definir `RASTRO_CARGA_AO_SUBIR=sim`.**
2. **Quebra "publicar antes do COPY"** foi feita tirando a transação da publicação, que testa o mesmo risco.
3. **Filtro redundante removido** da busca do ETag: uma quebra extra mostrou que o `JOIN` com o vigente já bastava.
4. **`.env.example`** também mudou, para documentar a variável nova.

## Pendente

- CI remoto e revisão: dependem do PR, ainda não aberto.
- Se alguém voltar o vigente à mão, o arquivo atual é baixado todo dia até a fonte mudar, sem ser republicado.

## Next Phase Readiness

**Pronto:** base para os favorecidos e serviço para a hospedagem.

**Bloqueado:** 02-02 espera C-03 e I-04; 01.1-01 espera H-01, H-02 e H-05.

---
*Phase: 02-ingestao-pb, Plan: 03 · Completed: 2026-12-15*
