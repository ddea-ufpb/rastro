# ESQUEMA do `dados.jsonl`

Corpus enriquecido dos favorecidos pessoa jurídica que receberam pagamento de emenda parlamentar ligada à PB.
Trabalho 2 do João Rafael (módulo `ingestao`).

- **Uma linha por CNPJ.** São 2 353 linhas, em ordem de `chave`, em JSON UTF-8.
- **Origem.** O arquivo oficial da CGU (Portal da Transparência, `EmendasParlamentares_PorFavorecido.csv`), baixado em 2026-11-22 pelo `../coleta-favorecidos/coletor.py`.
- **O que muda em relação ao corpus.** O `dados.jsonl` é o `corpus.jsonl` inteiro, sem nenhuma alteração, mais os 8 campos novos da seção "Campos novos".
- **Como gerar.** `python montar.py`. As contagens e os sha256 ficam no `dados.meta.json`.

Origem do nome, na última coluna das tabelas:
- **C§4**: vocabulário do `CONTRATOS.md` §4 (PR #5).
- **T1**: `especificacoes/joao-rafael/arquitetura/contratos/modelo-de-dados.md`.
- **novo**: criado neste trabalho.

## Regra C4: o modelo só sugere

> **Item com `revisar = true` não vai para a tela sem revisão humana.**

- A confiança do modelo não serve de filtro: na medição, a confiança `alta` acertou só 48,1% (`MEDICAO.md`).
- `mesma_entidade_que` é só sugestão. Ela nunca soma nem remove CNPJ. Para somar valores, use sempre o `cnpj`.
- Todo item cuja natureza veio do modelo (`origem_natureza = "modelo"`) tem `revisar = true`, com ou sem resposta do modelo.

## Linha do `dados.jsonl`

| Campo | Tipo | Obrigatório | Significado | Valor vem de | Nome |
| :-- | :-- | :-- | :-- | :-- | :-- |
| `id` | texto | sim | `rastro-fav-<cnpj>` | corpus | novo |
| `chave` | texto (16 hex) | sim | primeiros 16 caracteres do sha256 do CNPJ; chave estável de junção | corpus | novo |
| `texto` | texto | sim | razão social, usada como texto do item | corpus | novo |
| `fonte` | texto | sim | `arquivo:linha` do CSV bruto onde o CNPJ apareceu pela primeira vez | corpus | T1 (proveniência) |
| `coletado_em` | data `AAAA-MM-DD` | sim | dia do download do arquivo da CGU | corpus | novo |
| `campos` | objeto | sim | dados do favorecido (tabela abaixo) | corpus | — |
| `natureza_rastro` | texto ou null | não | categoria do favorecido: `prefeitura`, `autarquia`, `hospital`, `osc`, `consorcio`, `empresa`, `orgao_estadual` ou `outro`; null se não resolvido | parser ou modelo | novo |
| `origem_natureza` | `"parser"` ou `"modelo"` | sim | quem decidiu a `natureza_rastro` | montar.py | novo |
| `confianca` | `"alta"`, `"media"`, `"baixa"` ou null | não | confiança declarada pelo modelo; null no parser. **Não é filtro** (C4) | modelo | novo |
| `mesma_entidade_que` | texto (14 dígitos) ou null | não | CNPJ de outro favorecido que o modelo **sugere** ser o mesmo ente (prefeitura, Estado, mantenedora) no mesmo município; nunca soma | modelo | novo (no T1: `SugestaoMesmaEntidade`) |
| `justificativa` | texto ou null | não | frase do modelo explicando a decisão | modelo | novo |
| `resolvido` | booleano | sim | `true` se há `natureza_rastro` | parser ou modelo | novo |
| `motivo` | texto ou null | só se `resolvido = false` | por que não resolveu (ver abaixo) | modelo ou montar.py | novo |
| `revisar` | booleano | sim | `true` em todo item do modelo (C4); `false` no parser | montar.py | novo |

Valores de `motivo`:
- `teto_de_passos`: o modelo não chegou a uma resposta em 6 passos.
- `erro_modelo...`: o Ollama falhou ou estourou o tempo.
- `ausente`: o item ambíguo não está em nenhuma execução.
- `formato_invalido`: a linha da execução não passou na validação do `medir.py`.

## `campos`

| Campo | Tipo | Obrigatório | Significado | Nome |
| :-- | :-- | :-- | :-- | :-- |
| `cnpj` | texto (14 dígitos) | sim | CNPJ do favorecido, com DV válido | C§4, T1 |
| `cnpj_raiz` | texto (8 dígitos) | sim | primeiros 8 dígitos (mesma empresa, filiais diferentes) | T1 |
| `razao_social` | texto | sim | nome como publicado pela CGU | T1 |
| `natureza` | texto ou null | não | natureza jurídica como publicada; null se `Sem informação` | T1 |
| `uf` | texto (2 letras) ou null | não | UF do favorecido | T1 |
| `municipio_nome` | texto ou null | não | município do favorecido, como publicado | novo (o T1 prevê `municipio_ibge`, ADR-0010, ainda não produzido) |
| `registros_favorecido` | lista | sim | um item por pagamento (tabela abaixo) | C§4 (`RegistroFavorecido`) |
| `quantidade_registros` | inteiro | sim | tamanho de `registros_favorecido` | novo |
| `valor_total_centavos` | inteiro | sim | soma de `valor_centavos` dos registros | C§4 (`*_centavos`) |

## Item de `registros_favorecido[]`

| Campo | Tipo | Obrigatório | Significado | Nome |
| :-- | :-- | :-- | :-- | :-- |
| `codigo_emenda` | texto ou null | não | código da emenda; null se `Sem informação` | C§4 |
| `ano_mes` | texto `AAAAMM` | sim | mês do pagamento | T1 |
| `valor_centavos` | inteiro | sim | valor recebido em centavos. Pode ser negativo (estorno). Nunca float | C§4, T1 |
| `fonte` | texto | sim | `arquivo:linha` do CSV bruto; única por registro | T1 (proveniência) |

## Carga

```
python carregar.py dados.jsonl --banco rastro.db
```

O `carregar.py` usa só a stdlib e grava num SQLite. Ele faz duas coisas antes e durante a gravação:
- **Valida tudo antes de gravar.** Uma linha inválida aborta a carga inteira (código 2, banco intocado), com o número da linha e o motivo.
- **Grava numa transação só.** Rodar de novo não duplica nada.

Tabelas criadas:

| Tabela | Linhas | Colunas | Nome |
| :-- | :-- | :-- | :-- |
| `Favorecido` | 1 por CNPJ | `cnpj` (PK), `cnpj_raiz`, `razao_social`, `natureza`, `uf`, `municipio_nome`, `fonte`, `coletado_em` | C§4, T1 |
| `RegistroFavorecido` | 1 por pagamento | `fonte` (PK), `cnpj` (FK), `codigo_emenda`, `ano_mes`, `valor_centavos` | C§4 (no T1: `Pagamento`) |
| `ClassificacaoFavorecido` | 1 por CNPJ | `cnpj` (PK, FK) e os 8 campos novos; `resolvido` e `revisar` como 0/1 | novo |

O modelo usado (`qwen3:1.7b`, Ollama, spec `boa`) e os sha256 do código estão no `dados.meta.json`.

Consulta de exemplo: valor por natureza, só do que não precisa de revisão, e quanto fica para revisar.

```sql
SELECT c.natureza_rastro, count(DISTINCT f.cnpj) AS favorecidos, sum(r.valor_centavos) / 100.0 AS valor_reais
FROM ClassificacaoFavorecido c
JOIN Favorecido f USING (cnpj)
JOIN RegistroFavorecido r USING (cnpj)
WHERE c.revisar = 0
GROUP BY c.natureza_rastro
ORDER BY valor_reais DESC;

SELECT count(*) AS a_revisar FROM ClassificacaoFavorecido WHERE revisar = 1;
```
