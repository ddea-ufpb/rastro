# Medição: spec pobre × spec boa nos 40 itens do gabarito

Trabalho 2, Etapa 2 (plano 04-01). Todo número deste arquivo sai de `execucoes/gabarito-pobre/medidas.json` e de `execucoes/gabarito-boa/medidas.json`, gerados pelo `medir.py`. O teste `TestMedicaoConfere` em `tests/test_medir.py` confere as acurácias, os não resolvidos e os erros escolhidos contra esses arquivos.

**Resultado em uma frase:** a spec boa ganha da pobre em todas as medidas, mas nenhuma das duas chega aos baselines triviais. Responder sempre `osc` acerta mais natureza (77,5%) do que o modelo com a spec boa (40,0%). Deixar `mesma_entidade_que` sempre vazio acerta mais (85,0%) do que o modelo (47,5%).

## 1. Como reproduzir

Desta pasta, com o Ollama do Windows aberto e o `qwen3:1.7b` baixado:

```
python enriquecer.py --spec pobre --itens gabarito --saida execucoes/gabarito-pobre --timeout 300
python enriquecer.py --spec boa --itens gabarito --saida execucoes/gabarito-boa --timeout 300
python medir.py execucoes/gabarito-pobre
python medir.py execucoes/gabarito-boa
```

O `--itens gabarito` refaz o sorteio do gabarito sem ler os rótulos. O `medir.py` confere o sha256 do `gabarito.jsonl` (`d38f3a5d…60a2`) antes de medir e sai com código 2 se ele mudou.

Condições das duas execuções, tiradas do `meta.json` (iguais nas duas):

| Item | Valor |
|---|---|
| Modelo | `qwen3:1.7b` (digest `8f68893c…`), `think` desligado |
| Ollama | 0.40.21 (Windows) |
| `temperature` / `seed` / `num_ctx` | 0 / 42 / 8192 |
| `max_passos` / `timeout` por chamada | 6 / 300 s |
| Código | `enriquecer.py` `de2969d0…`, `ferramentas.py` `1cc9de3f…`, iguais aos do commit `e2d1ba7` |
| Máquina | Intel64 Family 6 Model 140, Windows 11, 7,8 GB de RAM, sem GPU |
| Data | 2026-12-08: pobre das 21:42 às 22:26; boa das 22:26 às 23:03 |

`temperature` 0 e `seed` fixa reduzem a variação, mas não garantem o mesmo resultado em outra máquina ou em outra versão do Ollama. A seção 9 traz a evidência de repetição que temos.

## 2. As cinco medidas, pobre × boa

| Medida | Pobre | Boa | Baseline |
|---|---|---|---|
| Formato válido | 40/40 | 40/40 | — |
| Acurácia de natureza (não resolvido conta como erro) | 7/40 = 17,5% | 16/40 = 40,0% | sempre `osc`: 31/40 = 77,5% |
| Acurácia de natureza só nos resolvidos | 7/10 = 70,0% | 16/37 = 43,2% | — |
| Acurácia de mesma entidade (não resolvido conta como erro) | 5/40 = 12,5% | 19/40 = 47,5% | sempre vazio: 34/40 = 85,0% |
| Tempo total | 2660 s (44 min 20 s) | 2204 s (36 min 44 s) | — |
| Passos por item: média / mediana / máximo | 5,725 / 6 / 6 | 3,375 / 3 / 6 | — |
| Itens não resolvidos | 30/40, todos por `teto_de_passos` | 3/40, todos por `teto_de_passos` | — |

As duas specs ficam abaixo dos dois baselines, e com folga. A spec boa melhora principalmente o protocolo: cai de 30 para 3 não resolvidos e de 5,7 para 3,4 passos por item. Quando a spec pobre resolve um item, ela acerta mais a natureza (70,0% contra 43,2%), mas resolve só 10 dos 40. Esses 10 são os itens fáceis, então a comparação "só nos resolvidos" não é justa com a boa.

Nas duas execuções, toda linha da saída tem formato válido. O motivo é o `registrar`: ele recusa argumento fora do contrato e devolve o erro ao modelo, então só uma chamada válida chega ao `saida.jsonl`. O custo de uma chamada errada aparece em passos e em não resolvidos, não em formato.

## 3. Por categoria

Suporte é a quantidade de itens com aquele rótulo no gabarito. "Prev." é quantas vezes o modelo usou a categoria. Precisão e revocação ficam vazias (—) quando o denominador é zero.

| Categoria | Suporte | Pobre: acertos | Pobre: precisão | Pobre: revocação | Boa: acertos | Boa: precisão | Boa: revocação |
|---|---:|---:|---:|---:|---:|---:|---:|
| `prefeitura` | 2 | 1 | 1,00 (1 prev.) | 0,50 | 2 | 0,17 (12 prev.) | 1,00 |
| `autarquia` | 0 | 0 | — (0 prev.) | — | 0 | — (0 prev.) | — |
| `hospital` | 2 | 0 | — (0 prev.) | 0,00 | 1 | 1,00 (1 prev.) | 0,50 |
| `osc` | 31 | 5 | 0,83 (6 prev.) | 0,16 | 8 | 1,00 (8 prev.) | 0,26 |
| `consorcio` | 0 | 0 | — (0 prev.) | — | 0 | — (0 prev.) | — |
| `empresa` | 0 | 0 | — (0 prev.) | — | 0 | — (0 prev.) | — |
| `orgao_estadual` | 4 | 1 | 0,50 (2 prev.) | 0,25 | 4 | 1,00 (4 prev.) | 1,00 |
| `outro` | 1 | 0 | 0,00 (1 prev.) | 0,00 | 1 | 0,08 (12 prev.) | 1,00 |

O erro da spec boa está quase todo em `osc`, que é 31 dos 40 itens. Das 31 OSCs, ela acerta 8, manda 9 para `prefeitura` e 11 para `outro`, e deixa 3 sem resolver. As 9 que viram `prefeitura` são associações comunitárias com o nome do município e fundações privadas de apoio (FIOTEC, Fundação Pedro Américo e outras). As 11 que viram `outro` são associações culturais, coletivos e centros cujo nome não diz o tipo. `prefeitura` e `outro` ficam com revocação 1,00 e precisão baixa (0,17 e 0,08): o modelo usa essas duas categorias como saída padrão.

`autarquia`, `consorcio` e `empresa` não têm item no gabarito, então a medição não diz nada sobre elas.

## 4. Mesma entidade

| | Pobre | Boa |
|---|---|---|
| Acerto geral | 5/40 = 12,5% | 19/40 = 47,5% |
| Acerto nos 6 positivos do gabarito | 2/6 = 33,3% | 5/6 = 83,3% |
| Vínculo falso (gabarito vazio, modelo preencheu), entre os resolvidos | 4 de 10 | 17 de 37 |
| Positivo perdido (gabarito preenchido, modelo deixou vazio) | 0 | 1 |
| CNPJ errado num positivo | 1 | 0 |

A spec boa acha 5 dos 6 vínculos verdadeiros, mas cria 17 vínculos falsos. Em 15 desses 17, o vínculo é o primeiro candidato que o `buscar_semelhante` devolveu, mesmo com similaridade baixa (exemplo na seção 6, erro 2). Essa contagem vem do `traco.jsonl`. Com 34 dos 40 itens sem vínculo no gabarito, esse viés derruba a acurácia geral para baixo do baseline vazio.

As três últimas linhas da tabela foram contadas a partir de `itens` no `medidas.json`; não são campos próprios dele.

## 5. Matrizes de confusão

Linhas: rótulo do gabarito. Colunas: saída do modelo. As linhas de `autarquia`, `consorcio` e `empresa` estão zeradas (sem suporte) e foram omitidas. "·" significa zero.

**Spec pobre**

| gabarito ↓ / saída → | prefeitura | autarquia | hospital | osc | consorcio | empresa | orgao_est. | outro | não resolvido |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `prefeitura` | 1 | · | · | · | · | · | 1 | · | · |
| `hospital` | · | · | · | 1 | · | · | · | · | 1 |
| `osc` | · | · | · | 5 | · | · | · | 1 | 25 |
| `orgao_estadual` | · | · | · | · | · | · | 1 | · | 3 |
| `outro` | · | · | · | · | · | · | · | · | 1 |

**Spec boa**

| gabarito ↓ / saída → | prefeitura | autarquia | hospital | osc | consorcio | empresa | orgao_est. | outro | não resolvido |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `prefeitura` | 2 | · | · | · | · | · | · | · | · |
| `hospital` | 1 | · | 1 | · | · | · | · | · | · |
| `osc` | 9 | · | · | 8 | · | · | · | 11 | 3 |
| `orgao_estadual` | · | · | · | · | · | · | 4 | · | · |
| `outro` | · | · | · | · | · | · | · | 1 | · |

## 6. Três erros comentados

A escolha segue a regra fixada no audit, antes de ver a lista: `escolher_erros()` no `medir.py`, que pega da execução boa, em ordem de chave, um erro de cada tipo. Os trechos vêm de `execucoes/gabarito-boa/traco.jsonl`.

### Erro 1: categoria errada (`0c0c63946dccbcce`)

- **Item:** ASSOCIACAO DOS PISCICULTORES E AQUICULTORES DO MUN DE ARACAGI. Natureza da fonte: Associação Privada. Município: BOQUEIRÃO.
- **Gabarito:** `osc`, sem vínculo.
- **Saída:** `outro`, confiança `baixa`, sem vínculo. Resolvido em 4 passos.
- **Traço:**
  1. `consultar_naturezas`, que devolve a referência boa.
  2. `buscar_semelhante(municipio="BOQUEIRÃO")` → `[]`.
  3. `registrar` sem `confianca` → erro `confianca "None" não é uma de: alta, media, baixa`.
  4. `registrar(natureza_rastro="outro", confianca="baixa")`. Justificativa: *"não foi possível classificar a entidade com certeza, pois não há candidatos com o mesmo ente que possam ser considerados. Portanto, a classificação foi feita como 'outro'"*.
- **Leitura:** o modelo misturou as duas decisões. A busca de semelhantes vazia é sobre mesma entidade, mas ele a usou como motivo para a natureza. O nome tem "associação" e "piscicultores", e a referência boa diz que associação de produtores é `osc`. A spec pobre errou o mesmo item do mesmo jeito: `outro`, confiança `baixa`.

### Erro 2: vínculo de mesma entidade falso (`0b7beb0f5ba44de3`)

- **Item:** ASSOCIACAO CULTURAL BLOCO JACARE DO ACUDE VELHO. Natureza da fonte: Associação Privada. Município: CAMPINA GRANDE.
- **Gabarito:** `osc`, sem vínculo.
- **Saída:** `osc` (certo), confiança `alta`, `mesma_entidade_que` = `29501770000108` (errado). Resolvido em 3 passos.
- **Traço:**
  1. `consultar_naturezas`.
  2. `buscar_semelhante(municipio="CAMPINA GRANDE")` → o primeiro candidato é ASSOCIACAO ATLETICO UNIFACISA, com similaridade 0,125.
  3. `registrar(natureza_rastro="osc", confianca="alta", mesma_entidade_que="29501770000108")`. Justificativa: *"associação cultural com fins não lucrativos [...] pertencente ao município de CAMPINA GRANDE"*.
- **Leitura:** a justificativa não fala do vínculo. O modelo copiou o primeiro candidato da lista, um clube esportivo com nome sem nada em comum. É o padrão dos 17 vínculos falsos da seção 4. A natureza saiu certa, então o item conta como acerto em natureza e erro em mesma entidade.

### Erro 3: não resolvido (`0491bbd69f3769e3`)

- **Item:** ASFAM - ASSOCIACAO DOS FILHOS E AMIGOS DE MARI. Natureza da fonte: Associação Privada. Município: MARI.
- **Gabarito:** `osc`, sem vínculo.
- **Saída:** nenhuma; parou em `teto_de_passos` após 6 passos.
- **Traço:**
  - Passo 1: três chamadas de uma vez: `consultar_naturezas`, `buscar_semelhante` sem argumentos (que devolve MUNICIPIO DE MARI e AUTO POSTO MARI LTDA) e `registrar` com `mesma_entidade_que` igual ao CNPJ da própria entidade. Volta o erro `não é candidato desta entidade; válidos: 08917106000166, 11622590000100`.
  - Passos 2, 3, 4 e 6: `registrar` só com `confianca` e `justificativa`, sem `natureza_rastro`. Cada um volta `natureza_rastro "None" não é uma de: ...`.
  - Passo 5: resposta em texto: *"A classificação da entidade é `outro` [...]"*.
- **Leitura:** o modelo recebeu a mesma mensagem de erro quatro vezes e repetiu a mesma chamada incompleta. A mensagem diz o que falta, mas um modelo de 1,7B não a usou para corrigir a chamada. A spec pobre também não resolveu este item.

## 7. Erro persistente (`0cd58e6944b1fe21`)

É o primeiro item, em ordem de chave, errado nas duas specs e diferente dos três acima.

- **Item:** CENTRO VIDA NORDESTE. Natureza da fonte: Associação Privada. Município: PRATA.
- **Gabarito:** `osc`, sem vínculo.
- **Spec pobre:** não resolvido (`teto_de_passos`). No texto, o modelo diz que é `osc` duas vezes. Nas chamadas, manda `registrar` sem `natureza_rastro` e com `mesma_entidade_que` igual ao próprio CNPJ, e recebe erro nas duas.
- **Spec boa:** `outro`, confiança `alta`. Justificativa: *"A entidade parece ser um serviço social autônomo, como o SESI ou SENAI"*.

**Hipótese:** o nome não carrega sinal do tipo; não tem "associação", "instituto" nem "fundação". Sobra a natureza da fonte, Associação Privada. A referência boa diz que "a natureza da fonte sozinha não basta" e usa SESI e SENAI como exemplos de `outro`. Sem sinal no nome, o modelo procura a categoria cuja descrição tem algo parecido e cai em `outro`. As outras 10 OSCs que viraram `outro` na spec boa (seção 3) seguem o mesmo caminho. Na spec pobre o modelo chegava à resposta certa, mas a perdia no protocolo: a referência pobre não diz o que pôr em `mesma_entidade_que`, e o modelo repetia o próprio CNPJ, o que aconteceu 70 vezes em `registrar` nos 40 itens da pobre e 7 vezes na boa.

## 8. Limites

- **Gabarito.** É pré-rótulo do Claude revisado linha a linha pelo João, não rótulo humano puro; ver [`ROTULAGEM.md`](ROTULAGEM.md). Esta medição mede concordância com esse gabarito.
- **Tamanho da amostra.** n = 40, então um item vale 2,5 pontos percentuais. Com 31 dos 40 itens em `osc`, a acurácia geral mede principalmente o acerto em `osc`. `autarquia`, `consorcio` e `empresa` não têm item.
- **Repetição.** `temperature` 0 não garante repetição; ver a seção 9.
- **Ollama atualizado durante a medição.** Ele foi de 0.40.18 para 0.40.21 em 2026-12-08, antes destas duas execuções. Pobre e boa rodaram na mesma versão, mas a fumaça original e a tentativa abortada rodaram na anterior.
- **Tempo.** Depende da RAM livre e de outros programas abertos. Nas duas execuções havia cerca de 1,7 GB livres, com o Docker Desktop fechado. Não compare com tempos de outros dias.

## 9. Repetição da fumaça

A `execucoes/fumaca-repeticao/` rodou de novo os 3 itens da fumaça, que ficam fora do gabarito, com a spec boa. A comparação é com `execucoes/fumaca/`, de 2026-12-02.

| Chave | `natureza_rastro` | `confianca` | `mesma_entidade_que` | Passos | Segundos (original → repetição) |
|---|---|---|---|---|---|
| `020c3d7f75d1a0a8` | `prefeitura` = `prefeitura` | `alta` = `alta` | igual | 3 = 3 | 98,1 → 41,7 |
| `035c76b5458dfc8d` | `outro` = `outro` | `baixa` = `baixa` | vazio = vazio | 3 = 3 | 90,8 → 48,9 |
| `03aea349fd019d2d` | `outro` = `outro` | `alta` = `alta` | vazio = vazio | 4 = 4 | 174,5 → 60,4 |

As 3 linhas repetiram `natureza_rastro`, `mesma_entidade_que` e passos; a confiança também. Só o tempo mudou.

A comparação não é de condições idênticas. A fumaça original rodou com Ollama 0.40.18, `timeout` 120 e uma versão anterior do código e da referência boa. Os sha256 de `enriquecer.py`, `ferramentas.py` e `naturezas_boa.md` diferem dos de `e2d1ba7`, e o Docker Desktop estava aberto. Mesmo assim as decisões se repetiram. É evidência pequena (3 itens), mas a favor da reprodutibilidade.

## 10. Acurácia de natureza por confiança

Só itens resolvidos; o não resolvido não tem confiança.

| Confiança | Pobre: acertos / suporte | Boa: acertos / suporte |
|---|---|---|
| `alta` | 3/5 = 60,0% | 13/27 = 48,1% |
| `media` | 2/2 = 100,0% | 1/2 = 50,0% |
| `baixa` | 2/3 = 66,7% | 2/8 = 25,0% |

Na spec boa, a confiança `alta` acerta menos da metade. A `baixa` acerta menos ainda, então há algum sinal, mas fraco. Insumo para a C4 da 04-02: barrar só os itens de confiança `baixa`, como o §5.2 sugere, deixaria passar 14 erros de 27 itens marcados como `alta`.

## 11. Tentativa abortada

`execucoes/gabarito-pobre-abortada-1/` é a primeira tentativa da spec pobre, de 2026-12-02 às 11:12, com Ollama 0.40.18. Ela gravou 8 itens no `saida.jsonl` e parou por falta de RAM, com o Docker Desktop e o WSL abertos e cerca de 0,6 GB livres. O `meta.json` dela ficou com status `em_andamento`, porque o processo terminou antes de gravar o fim. A pasta foi preservada como estava, sem `--sobrescrever`, e não entra em nenhuma medida deste arquivo.
