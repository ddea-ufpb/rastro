# Milestones

Completed milestone log for this project.

| Milestone | Completed | Duration | Stats |
|-----------|-----------|----------|-------|
| v0.1 Trabalho 2 | 2026-12-15 | 18 dias | 4 phases, 6 plans |

---

## ✅ v0.1 Trabalho 2

**Completed:** 2026-12-15
**Duration:** 18 dias (2026-11-27 a 2026-12-15)

### Stats

| Metric | Value |
|--------|-------|
| Phases | 4 |
| Plans | 6 |
| Files changed | 38 |

### Key Accomplishments

- Corpus da Etapa 1 (2 353 CNPJs, 19 647 pagamentos PJ) no vocabulário do `CONTRATOS.md`, em centavos, reprodutível por sha256 (PR #9).
- Gabarito de 40 itens datado antes de qualquer execução do modelo (sha256 `d38f3a5d…60a2`).
- Enriquecedor com laço escrito à mão: teto de 6 passos, lista branca de 3 ferramentas, aborto com status, specs pobre e boa em arquivo.
- Medição pobre × boa com as cinco medidas do §5.4 e baselines: a boa ganha da pobre, mas perde para "sempre osc" (40,0% × 77,5%) e "sempre vazio" (47,5% × 85,0%).
- C4 "o modelo só sugere": as 137 sugestões do modelo levam `revisar = true`, e `mesma_entidade_que` nunca soma.
- `dados.jsonl` (2 353 linhas, idempotente), `ESQUEMA.md` e `carregar.py` em SQLite com CHECK da C4.
- `RELATORIO.md` com números conferidos por teste (62 testes OK); §5/§6 do `CONTRATOS.md` propostas no PR #5.

### Key Decisions

- Nomes do `CONTRATOS.md`; dinheiro em centavos inteiros (pedido ao grupo no PR #5).
- QUALIFY: gabarito pré-rotulado pelo Claude e revisado linha a linha pelo João, com desvio declarado.
- Spec boa congelada depois da fumaça; `id` da saída = CNPJ.
- C4 decidida pela medição: confiança `alta` acerta só 48,1%, então ela não serve de filtro.
- As 137 ambíguas em duas execuções (40 do gabarito + 97 restantes), com o mesmo código, spec, modelo e Ollama 0.40.21.
- Audit dispensado em 04-02 e 04-03 por prazo.

### Pendente (do grupo)

- Confirmação escrita de um colega de que o `carregar.py` funcionou (checklist §10).
- Merge do PR #9 e decisão do §5/§6 do `CONTRATOS.md` (PR #5).

---
