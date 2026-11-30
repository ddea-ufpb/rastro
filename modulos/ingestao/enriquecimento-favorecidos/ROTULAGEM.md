# Critérios de rotulagem do gabarito

> **Desvio declarado (2026-11-29).** Os rótulos deste gabarito **não** foram feitos só à mão. Por falta de tempo, João Rafael pediu ao Claude (Opus 5.5, no Claude Code) um pré-rótulo das 40 linhas, com nota por linha, seguindo os critérios abaixo. João revisou linha a linha e mudou ou confirmou as escolhas de julgamento (ex.: #13 e #19). O modelo avaliado na Etapa 2 (`qwen3:1.7b`, local) não foi executado antes deste commit. Consequência: o gabarito mede a concordância do modelo local com um rótulo LLM + revisão humana, não com um rótulo humano puro. O texto do parágrafo seguinte descreve o plano original.

Escrito em 2026-11-27, **antes** de rotular e antes de qualquer execução do modelo. O gabarito é rotulado à mão por João Rafael, sem ver saída de modelo. Nenhum LLM sugere, preenche ou confere rótulo.

## O que está sendo rotulado

São 40 entidades sorteadas entre as 137 cuja natureza jurídica não decide a categoria sozinha (`regras_natureza.py`). As outras 2 216 são decididas pelo parser e não entram no gabarito. O sorteio está descrito em `gabarito.meta.json`.

Para cada linha do `rotular.csv`:

| Coluna | O que pôr |
|---|---|
| `natureza_rastro` | Uma das 8 categorias abaixo, escrita igual |
| `mesma_entidade_que` | O **número** (1 a 5) do candidato que pertence ao mesmo ente, ou vazio se nenhum pertencer |
| `nota` | Opcional: por que, quando a escolha não é óbvia |

Não mexa nas outras colunas. Salve como CSV (`;`).

## Categorias (`natureza_rastro`)

Decida pelo que a entidade **é**, usando o nome, a natureza da fonte e o município. Na dúvida entre duas, use a regra de desempate da linha.

| Categoria | O que é | Desempate |
|---|---|---|
| `prefeitura` | O município ou algo da administração direta dele: secretaria, fundo, órgão municipal | Fundo municipal (de saúde, de assistência social) é `prefeitura`, mesmo que a fonte diga "Fundação Pública" |
| `orgao_estadual` | O Estado ou algo da administração direta dele: secretaria, fundo, órgão estadual | Secretaria de Estado é `orgao_estadual`, não `autarquia` |
| `autarquia` | Entidade pública com personalidade própria: autarquia ou fundação pública de verdade (universidade estadual, fundação de cultura do município) | Se o nome é de fundo ou secretaria, vale a linha de cima, não esta |
| `hospital` | Hospital, maternidade, santa casa ou policlínica, público ou filantrópico, inclusive a associação que existe para manter um hospital | Fornecedor de material hospitalar é `empresa` (o parser já resolve esses) |
| `osc` | Organização da sociedade civil sem fins lucrativos: associação comunitária, de produtores, cultural, esportiva; instituto; fundação privada (inclusive fundação de apoio a universidade); organização religiosa; cooperativa de agricultores | Se mantém um hospital, é `hospital` |
| `consorcio` | Consórcio público entre municípios | — |
| `empresa` | Sociedade com fins lucrativos, empresa pública, economia mista | Cooperativa que vende produto industrial (não de agricultores familiares) é `empresa` |
| `outro` | O que não cabe acima: serviço social autônomo (SESI, SENAI), cartório, organismo internacional | Use só se nenhuma outra servir, e diga por quê em `nota` |

## Mesma entidade (`mesma_entidade_que`)

Marque um candidato só quando os dois CNPJs pertencem ao **mesmo ente** e estão **no mesmo município**. Os candidatos já vêm filtrados: mesmo município e raiz de CNPJ diferente.

**Conta como mesmo ente:**
- uma secretaria, um fundo ou um órgão municipal e o próprio município (ex.: uma secretaria de Campina Grande ↔ `MUNICIPIO DE CAMPINA GRANDE`);
- uma secretaria, um fundo ou um órgão estadual e o Estado, ou dois órgãos do mesmo Estado;
- um hospital e a associação ou fundação que o mantém.

**Não conta:**
- nome igual ou parecido de outra organização (duas associações comunitárias diferentes do mesmo município);
- duas prefeituras, ou dois fundos de municípios diferentes (já não aparecem como candidatos);
- CNPJ de mesma raiz (o parser já trata como a mesma pessoa jurídica).

Se mais de um candidato servir, marque o próprio ente (o município ou o Estado) e cite o outro em `nota`. Se nenhum servir, deixe vazio. Vazio é a resposta comum.

## Depois de rotular

```
python sortear.py --consolidar
```

Esse comando valida a planilha (categoria da lista, número de candidato existente, linha casada pelo `n`) e gera o `gabarito.jsonl`, com o sha256 registrado no `gabarito.meta.json`. Esse arquivo vai para um commit **antes** da primeira execução do enriquecedor.
