# ESQUEMA · `dados.jsonl` e tabela `CategoriaObjeto` (módulo `consulta`)

Uma linha por **objeto declarado** de uma emenda num município da PB (convênio ou plano de ação de
transferência especial). Os nomes seguem o vocabulário do `CONTRATOS.md` §4 (rascunho do PR #5):
`codigo_emenda`, `*_centavos`, `empenhado` … `rap_pago`, `estado_execucao`. Onde a minha spec do
Trabalho 1 usava outro nome, ele aparece na última coluna.

## Campos de `dados.jsonl`

| Campo | Tipo | Obrigatório | Significado | Nome na spec T1 da Sarah |
| :-- | :-- | :-- | :-- | :-- |
| `id` | texto | sim | `rastro-sarah-` + 12 primeiros hex da `chave` | — |
| `chave` | texto (sha256) | sim | Identidade do objeto: origem, emenda, município, número do convênio ou do plano (REGRAS R10) | — |
| `texto` | texto | sim | Objeto como está na fonte, só com espaços colapsados | `convenio.objeto` |
| `campos.origem_objeto` | `convenio` \| `plano_acao_te` | sim | De qual arquivo veio o objeto | — |
| `campos.codigo_emenda` | texto, 12 dígitos | sim | Código da emenda | `codigo_emenda` |
| `campos.municipio_codigo_ibge` | texto, 7 dígitos | sim | Município de destino, pela lista do IBGE | `municipio_codigo_ibge` |
| `campos.municipio` | texto | sim | Nome oficial do IBGE | — |
| `campos.beneficiario` | texto | sim | Convenente ou beneficiário (ente público ou fundo) | — |
| `campos.numero_convenio` | texto \| null | sim se convênio | Número do convênio | `convenio.numero` |
| `campos.plano_acao` | texto \| null | sim se plano | Código do plano de ação da transferência especial | — |
| `campos.situacao_plano` | texto \| null | não | `CIENTE`, `IMPEDIDO`, `IMPEDIDO_REJEICAO_PLANO_TRABALHO` (só plano) | — |
| `campos.data_publicacao` | data ISO \| null | não | Publicação do convênio (só convênio) | `convenio.data` |
| `campos.valor_objeto_centavos` | inteiro | sim | Valor do convênio ou do plano, em centavos | `convenio.valor` (reais) |
| `campos.ano`, `tipo_emenda`, `autor` | inteiro, texto, texto | sim | Da linha da emenda | `ano`, `tipo_emenda`, `autor.nome` |
| `campos.funcao_oficial`, `subfuncao_oficial`, `acao_orcamentaria` | texto | sim | Classificação orçamentária oficial, copiada da fonte | `funcao`, `subfuncao`, `acao_orcamentaria` |
| `campos.empenhado_centavos` … `rap_pago_centavos` | inteiro | sim | Seis etapas de valor, em centavos | `valor_empenhado` … `rp_pago` (reais) |
| `campos.estado_execucao` | `sem_execucao` \| `empenhada` \| `liquidada` \| `paga_em_parte` \| `paga` | sim | Regra do contrato (REGRAS R11) | `fase_simples` |
| `campos.estado_execucao_escopo` | `municipio` \| `emenda` | sim | `emenda` = os valores são da emenda inteira, não só deste município (REGRAS R12). **A tela tem que dizer isso** | — |
| `fonte` | texto | sim | `cgu-emendas/<arquivo em bruto/>:<linha>` | — |
| `coletado_em` | data ISO | sim | Data do bruto | `versao_carga` |
| **`categoria`** | uma das 10 de `referencia/categorias_boa.json` \| `""` | sim | **Novo, decidido pelo modelo:** para que serve o dinheiro, segundo o texto do objeto. `""` quando não resolvido | — |
| **`confianca`** | `alta` \| `media` \| `baixa` \| `""` | sim | **Novo:** declarada pelo modelo no `registrar` | — |
| **`justificativa`** | texto | sim (pode ser vazio) | **Novo:** frase do modelo | — |
| **`status`** | `resolvido` \| `nao_resolvido` | sim | **Novo:** `nao_resolvido` quando estourou o teto de passos ou o servidor falhou | — |
| **`motivo`** | texto | sim | **Novo:** por que não foi resolvido; vazio se resolvido | — |
| `execucao` | objeto | sim | `modelo`, `spec`, `max_passos`, `pensar`, `passos`, `segundos`, `chamadas` | — |

## Tabela `CategoriaObjeto` (criada por `carregar.py`)

As colunas são as de cima, achatadas (`texto` vira `texto_objeto`), mais **`revisar`**
(booleano): `1` quando `status <> 'resolvido'` ou `confianca <> 'alta'`.

**Regra para quem consome:** filtro e contagem por categoria só usam linhas com `revisar = 0`.
As outras aparecem como "categoria não verificada", com o texto oficial do objeto (ADR-0009).

```bash
python3 carregar.py dados.jsonl --banco rastro.db
sqlite3 rastro.db "SELECT categoria, count(*) FROM CategoriaObjeto WHERE revisar = 0 GROUP BY 1"
```
