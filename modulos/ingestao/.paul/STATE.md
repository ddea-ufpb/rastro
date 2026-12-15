---
description: "rastro-ingestao — current position and accumulated context"
type: ProjectState
about: "rastro-ingestao"
---

# Project State

## Project Reference

See: .paul/PROJECT.md (updated 2026-11-30)

**Core value:** Todo pagamento de emenda ligada à PB chega ao banco com a entidade certa (por CNPJ) e a linha de origem, e nada é descartado sem motivo.
**Current focus:** Fase 4 — Medição e entrega

## Current Position

Milestone: v0.1 Trabalho 2
Phase: 4 of 4 (Medição e entrega) — Planning (04-01 ✓; 04-02 planejado; 04-03 depois)
Plan: 04-02 em APPLY (código pronto em 7e54167; execução das 97 rodando)
04-03 planejado (2026-12-15): RELATORIO.md, CONTRATOS §5/§6 no PR #5, PR #9 pronto — audit dispensado; APPLY do 04-03 pode escrever o relatório antes de a execução fechar
Status: APPLY em andamento — falta fechar a execução, regerar dados.jsonl e commitar
Last activity: 2026-12-15 — montar.py, carregar.py, ESQUEMA.md, C4 no PROJECT.md (59 testes OK)

Progress:
- Milestone: [████████░░] 88%
- Phase 4: [███░░░░░░░] 33%

## Loop Position

Current loop state:
```
PLAN ──▶ APPLY ──▶ UNIFY
  ✓        ◐        ○     [APPLY em andamento]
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

- 2026-12-02: Trabalho 2 numa branch só (pedido do João): `trabalho2/joao-rafael` avançada por fast-forward até `a564452`; PR #9 cobre E1+E2; PR #10 ficou "merged" automaticamente (base absorveu os commits); branch `trabalho2/etapa2-joao-rafael` apagada.
- 2026-12-02: tutorial do T2 lido do docx (OneDrive). Cinco medidas do §5.4 = formato válido, acurácia, tempo total, passos por item, itens não resolvidos. Fase 4 dividida em 04-01 (medição) e 04-02 (entrega + C4).
- 2026-12-02: Enterprise audit em 04-01-PLAN.md. Aplicados 3 must-have (não resolvido conta erro em mesma entidade, sha256 do gabarito conferido no medir, abortada nunca sobrescrita), 6 strongly-recommended (timeout 300, escolha de erros por regra, fumaça repetida, acurácia por confiança, metas comparáveis, pct único). Adiados 4. Verdict: conditionally acceptable.

- 2026-12-09 (UNIFY 04-01): Ollama 0.40.21 nas duas execuções (atualizado antes); RAM mínima 1,5 GB (decisão do João). Confiança `alta` da boa acerta 48,1% → C4 não pode confiar só na confiança do modelo.

- 2026-12-15 (APPLY 04-02): audit dispensado por prazo (pedido do João). Desvio: em vez de rodar as 137, rodar_resto.py roda só as 97 fora do gabarito e reaproveita execucoes/gabarito-boa para as 40 (mesmo código/spec/Ollama 0.40.21); sem evidência de repetição dos 40. ClassificacaoFavorecido sem colunas modelo/spec (estão no dados.meta.json).
- 2026-12-09: Fase 4 dividida em 04-02 (execução nas 137 + dados.jsonl + ESQUEMA + carregar) e 04-03 (relatório + CONTRATOS + PR). C4 escolhida pelo João: "o modelo só sugere" (revisar = true em todo item do modelo; mesma_entidade_que nunca soma). Execução única das 137 com a spec boa.

### Deferred Issues
- Contagens dos traços citadas no MEDICAO.md (vínculo falso, 1º candidato, CNPJ próprio, sem tool call) fora do medir.py e do teste de conferência (04-01; levar ao medir se a 04-02 usar).
- `assert` de um nome por CNPJ some com `python -O` (audit 01-01; rever na ingestão definitiva).
- `municipio_ibge` não produzido (ADR-0010; ingestão definitiva).

### Blockers/Concerns
- APPLY 04-01: RAM insuficiente (0,6 GB livres de 7,8). Docker Desktop religa o WSL após `wsl --shutdown`; fechar Docker Desktop antes de rodar.
- Phase 2: gabarito não é rótulo humano puro (desvio declarado); justificar no relatório e no P4.
- `CONTRATOS.md` é rascunho (PR #5): `*_centavos` ainda [decidir]; pedido feito no PR #9.

### Git State
Last commit: `feat(03-enriquecedor)` (ver `git log` da branch); código em `e2d1ba7`
Branch: trabalho2/joao-rafael (PR #9, E1+E2, base main); PR #10 fechado como merged, branch etapa2 apagada
Feature branches merged: none (merge é do grupo)
2026-12-08: `main` (2462dc7, Fase 1 do produto) mesclada na branch em 8c9318e, sem conflito, para o PR #9 ganhar o check `compose` (pergunta G-05). Etapa 2 intocada; 46 testes OK; ruff check/format OK. Push feito em 2026-12-08 (a564452..8c9318e); checks compose/python/web verdes no PR #9.

## Session Continuity

Last session: 2026-12-15
Stopped at: APPLY 04-02 — execução das 97 (execucoes/ambiguas-resto-boa) rodando numa janela própria desde 14:24 (~62 s/item; fim ~16:05). Log: scratchpad rodar-04-02.log.
Next action: quando terminar — conferir meta.status "concluida" e 97 linhas; commitar a pasta da execução; python montar.py (duas vezes, mesmo sha256); python -m unittest discover -s tests; commitar dados.jsonl + dados.meta.json; /paul:unify 04-02; depois /paul:apply .paul/phases/04-medicao-entrega/04-03-PLAN.md (já planejado).
Resume file: .paul/phases/04-medicao-entrega/04-02-PLAN.md
Resume context:
- Se a execução abortar: renomear para ambiguas-resto-boa-abortada-1 e rodar de novo (nunca --sobrescrever). Fallback: python montar.py --execucao execucoes/gabarito-boa (97 entram como "ausente").
- Sarah e João Vitor responderam o PR #14 (já mergeado); João concorda com tudo — ainda não comentou lá.

---
*STATE.md — Updated after every significant action*
