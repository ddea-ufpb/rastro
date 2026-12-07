# Relatório · Trabalho 2 · Sarah · módulo `consulta`

## 1. Recorte e fonte

Emendas federais destinadas a municípios da PB, uma linha por **objeto declarado** (convênio ou
plano de ação de transferência especial), com valor e estado de execução. Fonte, licença e
contagens: `../coleta-emendas/FONTE.md`; regras: `../coleta-emendas/REGRAS.md`.
3 090 itens no corpus, 1 308 descartes com motivo.

## 2. Onde o modelo entra e onde não entra (B1)

O tutorial pedia que o modelo "traduzisse a fase" e "classificasse a função". Nenhuma das duas
passa no teste do §5.1 ("se existe uma regra que acerta 100%, escreva a regra"):

| Tarefa | Quem faz | Por quê |
| :-- | :-- | :-- |
| Estado de execução (`estado_execucao`) | Parser (R11) | É uma conta sobre seis valores; a regra está no contrato do grupo e na ADR-0003 |
| Tradução do estado para o morador | Tabela (`TabelaTraducao`, contrato C4) | São 5 estados fixos; o README do Rastro exige tabela versionada e auditável, nunca texto gerado |
| Função oficial | Parser (cópia da coluna `Nome Função`) | Já vem na fonte |
| Município, valores, datas, deduplicação | Parser (R05–R10) | Formato fixo |
| **Para que serve o dinheiro, pelo texto do objeto** | **Modelo** | Texto livre, sem regra que acerte sempre. Nos planos de transferência especial (61% do corpus) a função oficial é "Encargos especiais" e não diz nada; o objeto mistura áreas ("Contrapartida Maquinário Agrícola e Creche"), traz códigos de despesa ("4490.51 OBRAS E INSTALAÇÕES") ou só justificativa |

O modelo recebe só `id`, `codigo_emenda`, `origem_objeto` e o texto do objeto.

## 3. Contrato de ferramentas (B2)

Arquivo: `agente.py`, função `contrato`. Três de domínio + `registrar`:

| Ferramenta | Lê de | Quando usar (descrição da spec boa) |
| :-- | :-- | :-- |
| `consultar_categorias` | `referencia/categorias_<spec>.json` | Primeiro, antes de decidir |
| `consultar_funcao_oficial(codigo_emenda)` | `corpus.jsonl` | Só com texto curto ou genérico; ignorar "Encargos especiais" |
| `buscar_semelhante(texto)` | Itens já registrados nesta execução (nunca o gabarito) | Entre duas categorias, para manter coerência |
| `registrar(categoria, confianca, justificativa)` | — | Uma vez, no fim; encerra o item. `categoria` e `confianca` são enum e `required` |

Spec pobre: referência só com o nome das categorias, sem regras de desempate, e descrições que
dizem só o que a ferramenta faz. Spec boa: descrição de cada categoria, regras R1–R9 e descrições
com QUANDO usar.

## 4. Laço, parada e robustez (B3)

`agente.py`, função `processar_item`, escrita à mão:

- teto configurável (`--max-passos`, padrão 6); estourou → linha gravada com `status =
  nao_resolvido`, `categoria = ""` e o motivo. Erro do servidor também vira linha não resolvida;
- resposta sem chamada de ferramenta → aviso ("veio vazia" ou "texto não vale") e mais um passo;
- lista branca de quatro nomes; nome fora dela volta como erro para o modelo, nada é executado;
- argumentos normalizados (`normalizar_args`): JSON em texto, acento, caixa, espaço; categoria
  fora do enum volta como erro; código da emenda reduzido a dígitos. Nenhum argumento vira
  comando, `eval` ou caminho de arquivo;
- `temperature: 0`, `seed: 42`, modelo com tag fixa (`qwen3:1.7b`; `:latest` é recusado).
  Mesmo assim o resultado pode variar entre rodadas.

Testes do laço com modelo falso: `test_agente.py`.

## 5. Gabarito (B4)

40 itens sorteados do corpus (semente 20261201; 20 convênios e 20 planos), rotulados à mão pela
Sarah seguindo `ROTULAGEM.md`, em commit anterior à primeira execução. O `agente.py` se recusa a
rodar se `gabarito.jsonl` não estiver commitado e igual ao HEAD.

Commit do gabarito: `4b61894` (06/12/2026). As execuções começaram depois dele.

Distribuição dos rótulos: infraestrutura 17, esporte_cultura_lazer 8, saude 6, gestao_e_custeio 3,
agua_e_saneamento 2, e 1 cada de assistencia_social, outra, educacao e agricultura.

## 6. Medições

`python3 medir.py execucoes/exec1-pobre.jsonl execucoes/exec2-boa.jsonl --saida execucoes/medidas`
(matriz de confusão, confiança × acerto e lista de erros em `execucoes/medidas.md`).

| Medida | Execução 1 (pobre) | Execução 2 (boa) |
| :-- | --: | --: |
| Formato válido | 40/40 | 40/40 |
| Acurácia | 15/40 = 37,5% | 26/40 = 65,0% |
| Tempo total (CPU) | 660 s | 1 678 s |
| Passos por item | 3,0 (máx. 3) | 4,08 (máx. 5) |
| Não resolvidos | 0 | 0 |

**O que a especificação mudou no comportamento** (coluna `chamadas` das saídas):

- Pobre: nos 40 itens o modelo fez `consultar_funcao_oficial` → texto → `registrar`. **Nunca
  consultou as categorias.** A justificativa copia a função oficial ("pertence à categoria
  Agricultura… ação FOMENTO AO SETOR AGROPECUÁRIO"), e quando ela é "Encargos especiais" o modelo
  responde `outra` — é daí que vêm os acertos baixos nos planos de transferência especial.
- Boa: em 37 dos 40 itens a sequência foi exatamente `consultar_categorias` →
  `consultar_funcao_oficial` → `buscar_semelhante` → `registrar`. A descrição "PRIMEIRO" de
  `consultar_categorias` funcionou; as descrições "use SÓ quando…" das outras duas **não**: o modelo
  chama todas as ferramentas em todo item, como ritual. O ganho de 37,5% para 65% vem de ler a
  lista de categorias, não de usar as ferramentas na hora certa.

**Confiança declarada** (execução 2): o modelo nunca usou `baixa`. Com `alta`: 5 itens, 5 acertos.
Com `media`: 35 itens, 21 acertos e 14 erros.

**Reprodutibilidade.** Repeti a execução 2 na GPU (`execucoes/gpu/`): mesma acurácia (65,0%),
4,03 passos por item, 100,7 s no total, e **1 dos 40 itens com categoria diferente** da execução na
CPU, mesmo com `temperature: 0` e `seed: 42`.

**Corpus inteiro** (`dados.jsonl`, spec boa, GPU, log em `execucoes/gpu/dados-corpus.log`): 3 090
linhas, todas `resolvido`, 7 188 s (≈ 2 h, 2,3 s por item), 4,0 passos por item. Confiança: `alta`
592, `media` 2 496, `baixa` 2. Categorias: infraestrutura 2 113 (68%), saude 324, gestao_e_custeio
174, esporte_cultura_lazer 157, agricultura 133, agua_e_saneamento 70, assistencia_social 67,
educacao 34, outra 18. O peso de `infraestrutura` repete o erro sistemático da seção 7.
`carregar.py` gravou as 3 090 linhas; 592 com `revisar = 0`.

**Segundo modelo (opcional do §5.4).** Repeti a execução 2 com `qwen3:4b-instruct-2507-q4_K_M`
(ID `0edcdef34593`, 2,5 GB, sem raciocínio, como o 1.7b) e, para separar os dois ganhos, também a
execução 1. Tudo na GPU, em `execucoes/modelo2/`.

| Acurácia no gabarito oficial | `qwen3:1.7b` | `qwen3:4b-instruct-2507` |
| :-- | --: | --: |
| Spec pobre | 15/40 = 37,5% | 34/40 = 85,0% |
| Spec boa | 26/40 = 65,0% | 35/40 = 87,5% |

| Medida (spec boa) | `qwen3:1.7b` (GPU) | `qwen3:4b-instruct-2507` | `qwen3:4b` (thinking) |
| :-- | --: | --: | --: |
| Formato válido | 40/40 | 40/40 | 40/40 |
| Acurácia | 65,0% | 87,5% | 77,5% |
| Tempo total | 100,7 s | 168 s | 2 411 s |
| Passos por item | 4,03 | 3,0 | 2,5 |
| Não resolvidos | 0 | 0 | 2 |

- **A especificação vale muito para o modelo pequeno e pouco para o maior.** No 1.7b a spec boa
  soma 27,5 pontos; no 4b, 2,5. Trocar o modelo soma 47,5 pontos com a spec pobre e 22,5 com a
  boa. As regras de desempate compensam parte do que falta ao modelo pequeno, mas não tudo.
- **O 4b lê a referência mesmo na spec pobre:** chamou `consultar_categorias` primeiro nos 40 itens
  das duas specs, sem que a descrição pobre mandasse. O 1.7b, na pobre, nunca chamou.
- **O erro sistemático do 1.7b some no 4b:** esporte, cultura e lazer passa de 0/8 para 7/8. Dos 5
  erros do 4b na spec boa, 3 são rótulos que a Sarah reviu na seção 7 (patrulha, equipamento,
  ar-condicionado do SUAS), e neles o 4b deu a resposta revista. Com o gabarito revisto: 37/40
  (92,5%), contra 29/40 do 1.7b.
- **A confiança muda de sentido com o modelo.** O 4b declara `alta` em 37 dos 40 itens e erra 4
  deles (89% de acerto); o 1.7b declarou `alta` em 5 e acertou os 5. A regra `revisar = 0` da seção
  8 continua valendo, mas o quanto ela filtra depende do modelo e precisa ser medido de novo a cada
  troca.
- **Raciocinar piorou.** A tag `qwen3:4b` do Ollama hoje é a variante *Thinking-2507*: ignora
  `think: false` e escreve o raciocínio no texto da resposta (855 tokens para uma frase, contra 50
  da instruct). Ficou 14 vezes mais lenta que a instruct, gastou passos em texto e estourou o teto
  em 2 itens (ginásio e campo de futebol, `nao_resolvido` com motivo, preservados na saída). Lição
  de reprodutibilidade: a tag curta `qwen3:4b` muda de modelo com o tempo; a tag completa não.

O `dados.jsonl` entregue continua sendo o do 1.7b. Refazer com o 4b instruct levaria cerca de
3 090 × 4,2 s ≈ 3,6 h na GPU.

## 7. Erros comentados

Os 14 erros da execução 2 **também estão errados na execução 1**: a especificação boa só
consertou itens que a pobre errava, não criou erros novos. Três deles são erro do gabarito, não do
modelo (ver abaixo); os 11 restantes são do modelo.

1. **"Reforma de Ginásio Poliesportivo"** — gabarito `esporte_cultura_lazer`, modelo
   `infraestrutura`. Justificativa do modelo: "obra física de uso geral, como uma quadra ou
   ginásio, que é classificada como infraestrutura". É o contrário da regra R2, que ele tinha
   acabado de ler. O verbo da obra ("reforma", "construção") pesa mais que o equipamento: 7 dos 8
   itens de esporte, cultura e lazer do gabarito (campo, estádio, ginásio, teatro, praça de
   eventos, portal turístico, palacete) viraram `infraestrutura`. É o erro sistemático do modelo e
   **persistiu nas duas execuções** (na pobre, como `outra`).
2. **"Organização e realização do Festival da Lagosta 2025, no município de Pitimbu…"** —
   gabarito `esporte_cultura_lazer`, modelo `saude`. A justificativa fala em "atrações culturais e
   equipamentos para o evento" e conclui `saude`: o texto do raciocínio e a categoria escolhida não
   batem. Na pobre, `outra`. Um modelo de 1,7 B não sustenta a coerência entre o que escreve e o que
   registra.
3. **"Contrapartida Maquinário Agrícola e Creche"** — gabarito `agricultura`, modelo `outra`, com
   confiança `media`. Justificativa: "Texto não diz para que é o dinheiro". O texto diz, e cita duas
   áreas; a R6 manda ficar com a primeira (`agricultura`). Se o modelo achava que não dava para
   decidir, a R9 pedia confiança `baixa`, e ele não a usou em nenhum dos 40 itens. Neste item também
   respondeu uma vez em texto em vez de chamar `registrar`, e o laço precisou de um passo a mais.
   Na pobre, `outra` também.

**Rótulos do gabarito revistos pela Sarah depois de medir.** O `gabarito.jsonl` **não foi
alterado**: mudar rótulo depois de ver a resposta do modelo invalidaria a medição.

| Item | Gabarito | Rótulo revisto | Execução 1 | Execução 2 |
| :-- | :-- | :-- | :-- | :-- |
| "Aquisicao de Patrulha Mecanizada" | `outra` | `agricultura` (R5) | `agricultura` | `agricultura` |
| "AQUISICAO DE EQUIPAMENTO E MATERIAL PERMANENTE" (função oficial Saúde) | `gestao_e_custeio` | `saude` (R8) | `saude` | `saude` |
| "Construção da Secretaria Municipal de Educação" | `educacao` | `infraestrutura` (prédio da prefeitura) | `outra` | `infraestrutura` |
| Ar-condicionado "para as unidades socioassistenciais do SUAS" | `gestao_e_custeio` | `assistencia_social` (R2) | `outra` | `saude` |

Com os rótulos revistos, a execução 1 iria a 17/40 (42,5%) e a execução 2 a 29/40 (72,5%). Os
números oficiais continuam 37,5% e 65%. A diferença mostra que rotular 40 itens à mão também erra, e
que a coluna `nota` do gabarito (ficou vazia) teria ajudado a pegar isso antes.

O caso da Secretaria de Educação também expõe uma ambiguidade da referência: a R2 manda classificar
pelo equipamento, e a descrição de `infraestrutura` cita "prédio da prefeitura". A Sarah decidiu que
prédio administrativo é `infraestrutura`, mesmo sendo de uma secretaria de educação ou saúde. A
próxima versão de `categorias_boa.json` precisa dizer isso na R2; a versão medida (`boa-1`) não foi
mexida.

## 8. Uma decisão que muda (C4)

**Linha que eu mudaria:** `.paul/PROJECT.md`, seção *Core Features*, item do módulo `consulta`
(linha 42 no `main` de 07/12/2026).

Hoje:

> - **Consulta por município** (`consulta`): API versionada e telas de busca por município,
>   parlamentar e função; detalhe da emenda; agregações; previsto e recebido mostrados separados,
>   sem somar.

Passaria a:

> - **Consulta por município** (`consulta`): API versionada e telas de busca por município,
>   parlamentar e função oficial; **filtro adicional pela categoria do morador
>   (`CategoriaObjeto`), que só filtra e conta linhas com `revisar = 0` (`status = resolvido` e
>   `confianca = alta`); nas outras a tela mostra "categoria não verificada" e o texto oficial do
>   objeto**; detalhe da emenda; agregações; previsto e recebido mostrados separados, sem somar.

**Por que, pelo que medi:**

- Com confiança `alta` o modelo acertou 5 de 5; com `media`, errou 14 de 35 (40%; 11 de 35 com os
  rótulos revistos da seção 7). A confiança declarada separa bem o que pode ir para a tela.
- Sem a regra, o filtro "esporte, cultura e lazer" esconderia quase todos os ginásios, campos e
  teatros, porque o modelo os põe em `infraestrutura` (7 de 8 no gabarito; 68% do corpus caiu em
  `infraestrutura`).
- A busca continua pela função oficial, que vem da fonte e não erra; a categoria do morador é filtro
  adicional, nunca a única forma de achar uma emenda.

**O preço, também medido:** só 5 de 40 itens do gabarito (12,5%) e 592 de 3 090 do corpus (19%)
passam no filtro. Na maioria das emendas a tela mostra o texto oficial do objeto, que é o que a minha
ADR-0009 do Trabalho 1 já previa
(`especificacoes/sarah-araujo/arquitetura/adr/0009-mostrar-a-finalidade-pelo-objeto-do-convenio.md`).

A mesma regra vale para a linha da Sarah no `CONTRATOS.md` §5, quando o rascunho do PR #5 for
mesclado; a tabela e a coluna `revisar` já estão no `ESQUEMA.md` e no `carregar.py`.

## 9. Máquina e modelo

| Item | Valor |
| :-- | :-- |
| Processador | Intel Core i5-12450H (12ª geração), 12 threads |
| RAM | 15 GiB |
| GPU | Intel UHD (integrada) e NVIDIA RTX 4050 Laptop (6 GB). **Execuções 1 e 2: só CPU** (Docker sem runtime NVIDIA). Repetição da execução 2 e `dados.jsonl`: GPU, depois de instalar o NVIDIA Container Toolkit 1.20.2 (`--gpus all`); na CPU, os 3 090 itens levariam cerca de 36 h |
| Ollama | 0.12.6 (imagem `ollama/ollama:0.12.6`) |
| Modelo | `qwen3:1.7b` (Q4_K_M, 1,4 GB), raciocínio desligado (`think: false`) |
| Segundo modelo | `qwen3:4b-instruct-2507-q4_K_M` (2,5 GB); também `qwen3:4b` (variante thinking, ID `359d7dd4bcda`), só para comparação |

## 10. Como rodar

```bash
cd modulos/consulta/coleta-emendas && python3 coletor.py          # Etapa 1, a partir do bruto
cd ../enriquecimento-categoria
docker start ollama                                               # ou: docker run -d --name ollama --restart unless-stopped [--gpus all] -p 127.0.0.1:11434:11434 ollama/ollama:0.12.6
docker exec ollama ollama pull qwen3:1.7b
python3 agente.py --spec pobre --itens gabarito --saida execucoes/exec1-pobre.jsonl
python3 agente.py --spec boa --itens gabarito --saida execucoes/exec2-boa.jsonl
python3 medir.py execucoes/exec1-pobre.jsonl execucoes/exec2-boa.jsonl --saida execucoes/medidas
M=qwen3:4b-instruct-2507-q4_K_M                                    # segundo modelo (opcional)
python3 agente.py --spec pobre --itens gabarito --modelo $M --saida execucoes/modelo2/exec1-pobre-qwen3-4b-instruct.jsonl
python3 agente.py --spec boa --itens gabarito --modelo $M --saida execucoes/modelo2/exec2-boa-qwen3-4b-instruct.jsonl
python3 agente.py --spec boa --itens corpus --saida dados.jsonl
python3 carregar.py dados.jsonl --banco rastro.db
```

O laço foi escrito do zero em Python, sem partir do `agente.sh` da aula.
