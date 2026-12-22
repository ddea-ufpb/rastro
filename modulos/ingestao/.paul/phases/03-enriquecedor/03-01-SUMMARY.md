---
phase: 03-enriquecedor
plan: 01
subsystem: enriquecimento
tags: [ollama, qwen3, tool-calling, stdlib, unittest]

requires:
  - phase: 02-gabarito
    provides: regras_natureza.py (ambiguas), candidatos.py (buscar_semelhante), sortear.py (sortear), gabarito d38f3a5d…60a2
provides:
  - enriquecer.py com laço escrito à mão, saida.jsonl + traco.jsonl + meta.json por execução
  - ferramentas.py com contrato de 3 ferramentas, normalização e lista branca
  - specs pobre e boa + referências em arquivo, prontas para as duas medições
  - fumaça com qwen3:1.7b em 3 itens fora do gabarito
affects: [04-medicao-entrega]

tech-stack:
  added: []
  patterns: ["chamar injetável (modelo falso nos testes)", "lista branca por dict", "flush item a item"]

key-files:
  created:
    - enriquecimento-favorecidos/enriquecer.py
    - enriquecimento-favorecidos/ferramentas.py
    - enriquecimento-favorecidos/tests/test_enriquecer.py
    - enriquecimento-favorecidos/specs/{pobre,boa}.json
    - enriquecimento-favorecidos/referencias/naturezas_{pobre,boa}.md
    - enriquecimento-favorecidos/execucoes/fumaca/{saida,traco}.jsonl, meta.json
  modified: []

key-decisions:
  - "id da saída = CNPJ (AC-5); junção com o gabarito pela chave"
  - "Spec boa não ajustada depois da fumaça (boundary)"

duration: ~25min
started: 2026-12-02T10:05:00-03:00
completed: 2026-12-02T10:35:00-03:00
description: "Enriquecedor stdlib com laço próprio (teto, lista branca, aborto), 3 ferramentas, specs pobre/boa e fumaça real 3/3 no contrato"
type: Summary
about: "rastro-ingestao"
---

# Phase 3 Plan 01: Enriquecedor Summary

**O `enriquecer.py` roda o `qwen3:1.7b` com um laço escrito à mão, só com stdlib.**
- Tem teto de passos, lista branca e aborto após 3 erros seguidos.
- Usa 3 ferramentas e specs pobre/boa em arquivo.
- Os 32 testes passam sem rede.
- A fumaça real resolveu os 3 itens dentro do contrato, mas errou a categoria.

## Performance

| Metric | Value |
|--------|-------|
| Duration | ~25 min de código + ~6 min de fumaça |
| Tasks | 3 de 3 concluídas |
| Files created | 10 (7 de código e spec, 3 da fumaça) |
| Commit | `e2d1ba7` (enviado para `trabalho2/etapa2-joao-rafael`) |

## Acceptance Criteria Results

| Criterion | Status | Notes |
|-----------|--------|-------|
| AC-1: Contrato de ferramentas | Pass | `TestContrato`: 3 ferramentas tipadas, o mesmo schema nas duas specs, e a description da boa diz "use/quando/antes" |
| AC-2: Referência por arquivo e ferramenta | Pass | `consultar_naturezas` devolve o arquivo da spec. O prompt não lista as categorias |
| AC-3: Laço para, preserva, lista branca | Pass | Testes de teto, ferramenta desconhecida (nenhuma função chamada), resposta sem tool_call e erro HTTP/timeout. O grep não acha `eval`/`exec`/`subprocess`/`os.system` |
| AC-4: Normalização e validação | Pass | String JSON, maiúsculas, espaços, CNPJ com pontuação, nulos, enum inválido e candidato fora da lista |
| AC-5: Saída e meta | Pass | Uma linha por item com 10 campos; meta com modelo, versão, options, sha256 ×5 e máquina; seleções `ambiguas` (137), `gabarito` (40) e `fumaca` (3); `id` com 14 dígitos |
| AC-6: Modelo real fora do gabarito | Pass | `execucoes/fumaca`: 3 linhas, `qwen3:1.7b`, temperature 0, status `concluida`, nenhuma chave do gabarito |
| AC-7: Sem destruir evidência, sem silêncio | Pass | Código 2 sem `--sobrescrever` (o arquivo antigo fica intacto), código 3 com status `abortada` após 3 erros, `traco.jsonl` com uma linha por item |
| AC-8: Sem vazamento do gabarito | Pass | As 40 razões sociais (sem acento, em maiúsculas) não aparecem nos 4 arquivos de `referencias/` e `specs/` |

## Verification Results

```
python -m unittest discover -s tests   → Ran 32 tests ... OK  (10 antigos + 22 novos, sem Ollama)
grep eval|exec|subprocess|os.system    → nada
grep gabarito.jsonl|rotular.csv em enriquecer.py/ferramentas.py → nada
grep :latest / CPF no diff             → nada
sha256 gabarito.jsonl                  → d38f3a5d…60a2 (inalterado)
enriquecer.py --spec boa --itens fumaca → exit 0; 3/3 resolvidos
```

## Fumaça (não é medição)

| chave | razão social (resumo) | saída do modelo | passos | s |
|-------|-----------------------|-----------------|--------|---|
| 020c3d7f… | associação de produtores agroecológicos de Monteiro | `prefeitura`, alta, mesmo ente = município | 3 | 98 |
| 035c76b5… | associação sociocultural de bairro de João Pessoa | `outro`, baixa | 3 | 91 |
| 03aea349… | associação de produtores rurais de Nazarezinho | `outro`, alta (o primeiro registrar voltou com erro: faltava `confianca`) | 4 | 174 |

- **O contrato funcionou.** O modelo seguiu consultar, buscar e registrar e se corrigiu depois do erro de validação.
- **A categoria saiu errada nos 3 itens.** O esperado pela referência é `osc`.
- **O `prompt_eval_count` ficou abaixo de 2,2 mil.** O `num_ctx` de 8192 sobra.

## Deviations from Plan

| Type | Count | Impact |
|------|-------|--------|
| Auto-fixed | 1 | Nenhum |
| Pequenas extensões | 2 | Mais tolerância a argumentos, sem mudar o contrato |
| Deferred | 0 | — |

1. **Auto-fix:** o comentário `# ... nunca :latest` em `enriquecer.py` faria o portão "nenhum `:latest`" disparar. O texto foi reescrito.
2. **Normalização um pouco mais larga que o AC-4.** Nos enums, os espaços internos viram `_` (`"orgao estadual"` → `orgao_estadual`) e os acentos saem (`"média"` → `media`). Um CNPJ que chega como inteiro recebe `zfill(14)`.
3. **Seção "Confiança" na referência boa.** Define o que é alta, média e baixa. É genérica e não vem do gabarito.
4. **Argumentos extras são ignorados.** Na fumaça, o modelo mandou `municipio` em `buscar_semelhante`, e o argumento não teve efeito.
5. **Commit:** o classificador do Claude Code bloqueou o primeiro `git commit`/`push`. Ele foi feito depois da confirmação do João.

## Decisions Made

| Decision | Rationale | Impact |
|----------|-----------|--------|
| `id` da saída é o CNPJ puro, enquanto o `id` do gabarito é `rastro-fav-…` | AC-5 (audit) | A Fase 4 junta saída e gabarito pela `chave` |
| A spec boa não foi mexida depois da fumaça | Boundary: só se ajusta sem olhar o gabarito, e a fumaça não é medição | A medição da Fase 4 parte desta versão (sha256 no meta) |

## Next Phase Readiness

**Pronto:**
- Cada medição roda com um comando: `python enriquecer.py --spec {pobre|boa} --itens gabarito --saida execucoes/gabarito-{pobre|boa}`.
- O `traco.jsonl` tem o necessário para comentar os 3 erros e o erro que persiste.

**Preocupações:**
- **Qualidade baixa.** A fumaça indica que o 1.7b tende a `outro`/`prefeitura` para associações. O baseline "sempre osc" (77,5%) pode vencer o modelo, e o relatório e a decisão C4 têm de dizer isso.
- **Tempo.** Cada item leva de 90 a 175 s em CPU, então 40 itens levam de 1 a 2 h por spec. Rodar em segundo plano.
- **Ollama.** O do Windows foi aberto à mão. Se o PC reiniciar, é preciso abrir de novo (senão o código de saída é 2).

**Bloqueios:** nenhum.

---
*Phase: 03-enriquecedor, Plan: 01*
*Completed: 2026-12-02*
