# CONTRATOS · Rastro v0.1 (FI-02)

> **Autoria.** A base é o rascunho de João Vitor (PR #5, 24/11/2026). O prazo de
> aprovação pelo grupo era 11/12/2026 e não houve revisão. O professor, com agente, fechou
> o texto em 20/12/2026 a partir das respostas do grupo (PRs #14 e #22) e do código que
> está no ar. Este arquivo descreve o que **existe**. Mudar um contrato quebra o duplo do
> consumidor de propósito, e a mudança entra por PR com este arquivo junto.

## 1. Regra central

O contrato entre módulos é **SQL somente leitura**: views e funções com schema próprio.
Nenhum módulo importa código de outro. O `import-linter` verifica isso no CI, e cada
módulo roda os próprios testes sozinho (`uv run --exact --package rastro-<m>`).

- Cada schema tem um único dono, o único que escreve nele. O migrador (`rastro_migrador`)
  cria os objetos. A carga (`rastro_carga_app`) só escreve em `ingestao`. A API
  (`rastro_api`) lê os contratos e só escreve em `saida`.
- Dado de fonte nunca é atualizado no lugar: cada lote grava as próprias linhas. "Vigente"
  é o último lote publicado.
- O lote é publicado de forma atômica. Quem lê vê o lote anterior inteiro ou o novo
  inteiro, nunca metade.

## 2. Módulos

| Módulo | Responsável (G-01) | O que faz | Schema |
| :-- | :-- | :-- | :-- |
| `ingestao` | João Rafael | Baixa o ZIP da CGU, valida, recorta a PB, guarda a proveniência por linha e publica o lote | `ingestao` |
| `nucleo` | João Vitor | Estado de execução (N-02), tabela de tradução com fonte (N-03, N-04) e mudanças entre lotes (N-05) | `nucleo` |
| `consulta` | Sarah | API pública de leitura e OpenAPI v0.1 | sem tabelas próprias |
| `saida` | compartilhado | Assinatura anônima por município e avisos com entrega única (S-01, S-03, S-04) | `saida` |
| `app` | comum | Compõe as rotas num FastAPI e aplica as migrações na ordem | — |

## 3. Contratos e duplos

O duplo é a versão mínima do contrato que o consumidor cria nos próprios testes: tabelas
simples com as mesmas colunas, atrás de views com o mesmo nome. Os duplos ficam no
`tests/conftest.py` do consumidor.

| # | Produtor → consumidor | Contrato (colunas na migração do produtor) | Duplo |
| :-- | :-- | :-- | :-- |
| C1 | `ingestao` → `nucleo` | `ingestao.emenda_por_lote` (todas as emendas de todos os lotes publicados, com `lote_id`, `data_referencia`, `publicado_em`, proveniência `arquivo`/`linha`/`extraido_em` e os seis valores em centavos) e `ingestao.emenda_vigente` (o mesmo, só do lote vigente). Migração `ingestao/0002` | `modulos/nucleo/tests/conftest.py` |
| C2 | `ingestao` → `consulta`, `saida` | `ingestao.municipio` (223 municípios da PB, IBGE; `ingestao/0004`) e `ingestao.verificacao` (cada verificação da fonte: `iniciada_em`, `resultado`, `motivo`, `lote_id`; `ingestao/0003`); para a `consulta`, também `ingestao.favorecido_por_lote` (pagamento a CNPJ ou unidade gestora, com `categoria`) e `ingestao.favorecido_nao_identificado_por_lote` (contagem e valor de pessoa física e empresário individual por emenda, sem nome; `ingestao/0005`) | `consulta` e `saida`, `tests/conftest.py` |
| C3 | `nucleo` → `consulta` | `nucleo.emenda_por_lote` e `nucleo.emenda_vigente` (C1 + `estado`), `nucleo.lote_publicado` (`lote_id`, `data_referencia`, `publicado_em`, `lote_anterior_id`, `emendas`) e `nucleo.termo_vigente` (tabela de tradução vigente). Migração `nucleo/0001` | `modulos/consulta/tests/conftest.py` |
| C4 | `nucleo` → `saida`, `consulta` | Função `nucleo.mudancas_do_lote(lote_id)`, que devolve `lote_id`, `lote_anterior_id`, `codigo`, `ano`, `municipio_antes`, `municipio_depois`, `tipo`, `campo`, `antes`, `depois` | `modulos/saida/tests/conftest.py` |
| C5 | `consulta`, `nucleo`, `saida` → web e jornalistas | HTTP `/api/v1`, descrito em `contratos/openapi.json`. O teste `app/tests/test_contrato.py` falha se o arquivo divergir do app, e o Schemathesis confere cada resposta contra ele (QA-02) | Web: `web/src/lib/api.ts` |

O contrato C3 é o caminho único para o estado: a `consulta` nunca recalcula N-02. O `app`
testa a cadeia inteira sem duplos (`app/tests/`), com o banco migrado e dois lotes
importados de verdade.

## 4. Vocabulário (decisões fechadas)

| Conceito | Nome | Decisão |
| :-- | :-- | :-- |
| Lote | `ingestao.lote` (`id`, `status`, `sha256`, `data_referencia`, `publicado_em`); vigente em `ingestao.lote_vigente` | Adotado o "lote" do rascunho. `versao` na API é o `lote_id` |
| Identificador da emenda | `codigo` no banco, `id_emenda` na API: 12 dígitos da fonte, ou `SI-AAAA-<hash8>` para linha sem código (com `codigo_oficial = false`) | Resolve a decisão 5 do rascunho a favor do `id_emenda` da Sarah |
| Valores | `*_centavos` (`bigint`) entre módulos; na API, texto decimal em reais (`"1500.00"`) | Centavos na fronteira SQL, sem float em lugar nenhum. Resolve a decisão 3 |
| Etapas | `empenhado`, `liquidado`, `pago`, `rap_inscrito`, `rap_cancelado`, `rap_pago` | Como no rascunho |
| Estado | `paga`, `paga_em_parte`, `cancelada`, `liquidada`, `empenhada`, `sem_execucao`, pela função `nucleo.estado_execucao` (regra N-02 em `.paul/`) | `cancelada` entra (decisão 4) |
| Tradução | `nucleo.traducao` (versão, `responsavel`, `aprovada_por` ≠ `responsavel`) e `nucleo.termo` (`traducao`, `explicacao`, `fonte_titulo`, `fonte_url` obrigatórios) | Fonte obrigatória da Sarah; versão publicada não muda; expressões proibidas barradas por CHECK |
| Mudança | `tipo` em `nova`, `removida`, `estado`, `local`, `valor`; uma linha por campo alterado | N-05 |
| Abrangência | `municipal`, `estadual`, `multiplo` | Emenda sem município único não entra no total da cidade |

## 5. Dados do Trabalho 2

Os recortes do T2 (PRs #3, #4, #9 e #18) são referência e **não entram no produto v0.1**.
O merge da `main` nesses PRs (G-05) não foi feito. A proposta da seção 6 do rascunho
(`ResumoMudanca` gerado por modelo de linguagem) fica fora da v0.1, porque o próprio
relatório de João Vitor mediu 20% de acerto. O aviso ao assinante usa só dados da fonte e
a tabela de tradução.

## 6. Fora da v0.1

- Bloco "recebido de outras emendas" (C-03: só "destinadas").
- Perfil do autor, convênios e Fase 6 (Brasil e desempenho).
- Evento `lote.publicado` e porta `calcular_mudancas` (C2 e C3 do rascunho). As mudanças
  são calculadas na leitura por `nucleo.mudancas_do_lote`, sem fila nem chamada entre
  módulos.
