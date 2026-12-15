# Relatório · Trabalho 2 · João Rafael · módulo `ingestao`

**Recorte.** São os pagamentos de emendas parlamentares ligadas à Paraíba feitos a pessoas jurídicas, agrupados por CNPJ: 2 353 entidades e 19 647 pagamentos, do arquivo da CGU baixado em 2026-11-22.

**O que o modelo faz.** O modelo local sugere a natureza do favorecido (prefeitura, hospital, OSC…) e se ele é o mesmo ente que outro CNPJ. Faz isso só nas 137 entidades em que a regra não decide.

**Onde estão as provas.** Tudo o que este relatório afirma está nesta pasta, em `../coleta-favorecidos/` e no histórico da branch `trabalho2/joao-rafael` (PR #9). Os números de onde saem:

| Números | Arquivo de origem |
| :-- | :-- |
| Medição | `MEDICAO.md`, que sai do `medir.py` e dos `execucoes/gabarito-*/medidas.json` |
| Entrega | `dados.meta.json`, que sai do `montar.py`, e a saída do `carregar.py` |

O `tests/test_relatorio.py` falha se um número das seções 4 ou 5 deixar de bater com esses arquivos.

## 0. Ambiente

| Item | Valor |
| :-- | :-- |
| Máquina | Notebook Intel i5 (Intel64 Family 6 Model 140), 7,8 GB de RAM, **sem GPU**, Windows 11 |
| Servidor | Ollama 0.40.21 (Windows) |
| Modelo | `qwen3:1.7b`, digest `8f68893c685c`, `think` desligado |
| Opções | `temperature` 0, `seed` 42, `num_ctx` 8192 |
| Laço | `max_passos` 6, `timeout` 300 s por chamada |
| Condição | RAM livre ≥ 1,5 GB antes de começar, Docker Desktop fechado, suspensão bloqueada |

Os valores vêm do `meta.json` de cada execução. O mesmo `meta.json` guarda os sha256 do código, da spec, da referência e do corpus.

## 1. Onde o modelo entra e onde não entra (B1)

A natureza jurídica publicada pela CGU decide quase tudo por regra. O `PARSER` de `regras_natureza.py` faz o mapeamento, por exemplo:
- `Município` → `prefeitura`;
- `Sociedade Empresária Limitada` → `empresa`;
- `Estado ou Distrito Federal` → `orgao_estadual`.

Essa regra acerta sempre, então fica como regra: **2 216 entidades** recebem a natureza sem modelo.

Sobram **137 entidades ambíguas**, aquelas cuja natureza jurídica não diz o tipo. São associações e fundações privadas e naturezas raras ou vazias. O que decide a categoria delas está no nome:
- "ASSOCIACAO DOS PISCICULTORES…" é `osc`;
- "HOSPITAL…" registrado como associação é `hospital`;
- uma fundação de apoio é `osc`.

Só essas 137 vão ao modelo.

A segunda decisão também é do modelo: "este CNPJ é o mesmo ente que outro?". O ente pode ser a prefeitura, o Estado ou uma mantenedora, sempre no mesmo município. Nenhuma regra resolve isso, porque raízes de CNPJ diferentes podem ser o mesmo ente e nomes parecidos podem ser entes diferentes.

O que **não** passa pelo modelo:
- o filtro do recorte;
- o descarte de pessoa física e de empresário individual (`../coleta-favorecidos/REGRAS.md`);
- valores, datas e CNPJs;
- a natureza das 2 216.

## 2. Contrato de ferramentas (B2)

Três ferramentas, com o mesmo schema nas duas specs (`ferramentas.py`). Entre as specs mudam só as descrições, o prompt de sistema e o arquivo de referência.

| Ferramenta | Argumentos | Devolve |
| :-- | :-- | :-- |
| `consultar_naturezas` | nenhum | o texto da referência: as categorias com regra de desempate, a regra de mesmo ente e o que cada confiança significa |
| `buscar_semelhante` | `cnpj` (14 dígitos) | até 5 favorecidos do **mesmo município**, com raiz de CNPJ diferente, ordenados por similaridade de nome (Jaccard de palavras, sem stopwords) |
| `registrar` | `natureza_rastro` (enum das 8 categorias), `confianca` (`alta`/`media`/`baixa`), `mesma_entidade_que` (opcional), `justificativa` | grava a decisão e encerra o item |

São duas ferramentas de domínio mais o `registrar`.

**Descrições.** Na spec boa, cada description diz **quando** usar a ferramenta, por exemplo "Use antes de decidir a categoria" e "Use uma vez, no fim, depois de consultar_naturezas e buscar_semelhante". Na spec pobre, as descriptions só dizem o que a ferramenta faz. Essa é a diferença medida na seção 4.

**Parâmetros.** São tipados no schema JSON, com `required`: `cnpj` em `buscar_semelhante`; `natureza_rastro` e `confianca` em `registrar`. Os enums são as listas fechadas de `CATEGORIAS` e `CONFIANCAS`.

Garantias do contrato:
- **Lista branca.** Só os três nomes executam alguma coisa. Nome fora da lista volta como erro ao modelo e nada do argumento é executado.
- **Normalização antes da validação.** Os argumentos chegam como JSON ou objeto. Enums passam para minúsculas sem acento, CNPJ fica só com dígitos e `"null"`, `"nenhum"` e afins viram nulo.
- **O `registrar` recusa o que está fora do contrato e explica o motivo.** Vale para categoria fora do enum, confiança fora do enum e `mesma_entidade_que` que não esteja entre os candidatos daquele item. O erro volta ao modelo, que pode tentar de novo.

  Por isso as duas execuções ficaram com **formato válido em 40/40** (`MEDICAO.md` §2): uma chamada errada custa passos, mas nunca vira linha inválida na saída.

## 3. Laço, parada e robustez (B3)

O laço está escrito à mão em `enriquecer.py`, sem framework de agentes. A cada passo:
- o modelo recebe o histórico e as ferramentas;
- cada chamada de ferramenta do passo é executada em ordem;
- o item termina quando um `registrar` é aceito.

Regras de parada e de proteção:
- **Teto de 6 passos por item.** Passou disso, o item sai como não resolvido com `motivo = "teto_de_passos"`. Ele nunca some.
- **Timeout de 300 s por chamada ao Ollama.** Timeout ou erro HTTP vira `motivo = "erro_modelo…"` no item.
- **3 erros seguidos do modelo abortam a execução.** O código de saída é 3 e o `meta.json` fica com `status: "abortada"`. A pasta é renomeada para `-abortada-N` e preservada.
- **Nada é sobrescrito.** O enriquecedor recusa uma pasta de saída que já existe (código 2), e `--sobrescrever` nunca foi usado.
- **Rastro completo.** O `saida.jsonl` e o `traco.jsonl` são gravados e descarregados item a item, então uma queda perde no máximo o item em curso. O `traco.jsonl` guarda cada chamada e cada resultado. O `meta.json` guarda versão do Ollama, opções, máquina, horários e sha256 de código, spec, referência e corpus.
- **Pré-condição.** Antes de começar, o enriquecedor confere o Ollama e o modelo. Se faltar algo, sai com código 2 e não grava nada.

## 4. Gabarito e medição (B4)

### Gabarito
- **Sorteio.** 40 itens tirados das 137 ambíguas por `sortear.py`, estratificado (itens com e sem candidato de mesma entidade), com semente fixa `20261127` e população em ordem de chave.
- **Data.** O gabarito entrou no commit `f3bd471` (2026-11-30), antes de qualquer execução do enriquecedor. O `73d33dc` corrigiu só as notas. O código do enriquecedor é de `e2d1ba7` (2026-12-02).
- **Integridade.** O sha256 do gabarito está congelado (`d38f3a5d…60a2`), e o `medir.py` se recusa a medir se ele mudar.
- **Desvio declarado.** Os rótulos são **pré-rótulo do Claude revisado linha a linha por mim**, não rótulo humano puro, por falta de tempo (`ROTULAGEM.md`). A medição mede concordância com esse gabarito.

### Duas execuções nos 40

Spec pobre: referência sem regras e descrições que só dizem o que a ferramenta faz. Spec boa: regras de desempate e descrições que dizem quando usar cada ferramenta.

| Medida | Pobre | Boa | Baseline |
| :-- | :-- | :-- | :-- |
| Formato válido | 40/40 | 40/40 | — |
| Acurácia de natureza | 7/40 = 17,5% | 16/40 = 40,0% | sempre `osc`: 31/40 = 77,5% |
| Acurácia de mesma entidade | 5/40 = 12,5% | 19/40 = 47,5% | sempre vazio: 34/40 = 85,0% |
| Tempo total | 2660 s | 2204 s | — |
| Passos por item (média) | 5,725 | 3,375 | — |
| Itens não resolvidos | 30/40 | 3/40 | — |

Em todas as acurácias, item não resolvido conta como erro. O `MEDICAO.md` traz o resto:
- resultado por categoria (§3);
- mesma entidade em detalhe (§4);
- as duas matrizes de confusão (§5);
- acurácia por confiança (§10).

### Três erros comentados e um persistente (`MEDICAO.md` §6 e §7)

A escolha segue uma regra fixada antes de ver a lista, implementada em `escolher_erros()`:
1. **Categoria errada.** Uma associação de piscicultores virou `outro`. O modelo usou a busca de semelhantes vazia, que trata de mesma entidade, como motivo para a natureza.
2. **Vínculo falso.** Um bloco cultural foi ligado ao primeiro candidato da lista, um clube esportivo com similaridade 0,125. Esse é o padrão de **15 dos 17** vínculos falsos.
3. **Não resolvido.** O modelo repetiu quatro vezes o mesmo `registrar` sem `natureza_rastro`, mesmo recebendo a mensagem de erro que dizia o que faltava.
4. **Erro persistente nas duas specs.** "CENTRO VIDA NORDESTE": o nome não traz sinal do tipo. A pobre não resolveu, e a boa caiu em `outro`.

### O que os números dizem
- **A spec boa melhora o protocolo:** cai de 30 para 3 não resolvidos e de 5,7 para 3,4 passos.
- **A qualidade da decisão não melhora o bastante:** as duas specs ficam abaixo dos baselines triviais.
- **A spec boa usa `prefeitura` e `outro` como saída padrão:** das 31 OSCs do gabarito, acerta só 8 e manda 20 para essas duas categorias (`MEDICAO.md` §3).
- **A confiança não serve de filtro:** a confiança `alta` acerta 13/27 = 48,1%.
- **Pelo §7 do tutorial, acurácia baixa é resultado legítimo:** o que ela muda é o uso do dado (seção 6, C4).

## 5. Entrega ao projeto (B5)

Arquivos nesta pasta:
- **`dados.jsonl`.** O corpus inteiro (uma linha por CNPJ, campos da coleta sem alteração) mais 8 campos novos: `natureza_rastro`, `origem_natureza`, `confianca`, `mesma_entidade_que`, `justificativa`, `resolvido`, `motivo` e `revisar`. É gerado por `python montar.py`, que é idempotente: duas execuções dão o mesmo sha256.
- **`dados.meta.json`.** Contagens, sha256 do corpus, das execuções e do próprio `dados.jsonl`, e a regra C4.
- **`ESQUEMA.md`.** Cada campo com tipo, obrigatoriedade, significado, de onde vem o valor e de onde vem o nome, além da carga e de uma consulta de exemplo.
- **`carregar.py`.** Grava em SQLite as tabelas `Favorecido`, `RegistroFavorecido` e `ClassificacaoFavorecido`. Valida tudo antes de gravar: uma linha inválida aborta a carga inteira com o número da linha. Grava numa transação só, e rodar de novo não duplica nada (`tests/test_carregar.py`).

Contagens do `dados.meta.json`:

| Contagem | Valor |
| :-- | --: |
| Linhas no `dados.jsonl` | 2 353 |
| Natureza pelo parser | 2 216 |
| Natureza pelo modelo | 137 |
| Resolvidos | 2 253 |
| Com `revisar = true` | 137 |
| Não resolvidos: `ausente` | 97 |
| Não resolvidos: `teto_de_passos` | 3 |

Carga (`python carregar.py dados.jsonl --banco rastro.db`, duas vezes, mesmas contagens):

| Tabela | Linhas |
| :-- | --: |
| `Favorecido` | 2 353 |
| `RegistroFavorecido` | 19 647 |
| Soma de `valor_centavos` | 726 690 926 228 (R$ 7 266 909 262,28) |

As sugestões do modelo para as 137 vêm de duas execuções com o mesmo código, spec, modelo e Ollama:
- 40 de `execucoes/gabarito-boa`, a medição;
- 97 de `execucoes/ambiguas-resto-boa`, rodada com `rodar_resto.py`, que só escolhe os itens e não muda o `enriquecer.py`.

O `montar.py` recusa juntar execuções que difiram em qualquer desses pontos.

**Regra de uso (C4):** item com `revisar = true` não vai para a tela sem revisão humana.

**Falta:** a confirmação por escrito de um colega do grupo de que o `carregar.py` funcionou (checklist do tutorial). O pedido está no PR #9.

## 6. Aderência ao módulo (C)

**C1. Recorte do módulo.** O recorte é o que o módulo `ingestao` produz no Trabalho 1: `Favorecido` e `RegistroFavorecido`, com proveniência por registro (`fonte` = arquivo:linha). Ele não se sobrepõe ao da Sarah (objetos das emendas e categoria do morador, módulo `consulta`) nem ao do João Vitor (mudanças entre lotes, módulo `nucleo`).

**C2. Nomes.** Os nomes vêm do `CONTRATOS.md` §4 (`Favorecido`, `RegistroFavorecido`, `codigo_emenda`, `*_centavos`) e do `modelo-de-dados.md` do T1 (`cnpj`, `cnpj_raiz`, `razao_social`, `natureza`, `uf`, `ano_mes`, `valor_centavos`). O `ESQUEMA.md` marca o que é novo:
- os 8 campos da classificação;
- `municipio_nome`, porque o `municipio_ibge` do T1 depende do ADR-0010, ainda não feito;
- a tabela `ClassificacaoFavorecido`.

**C4. A decisão que muda.**

No `PROJECT.md` do módulo, a linha "Decidir com modelo local se dois nomes de CNPJs diferentes são a mesma entidade e classificar a natureza" virou:

> O modelo local **sugere** a natureza e se dois CNPJs são a mesma entidade. Tudo o que ele decide leva `revisar = true` e passa por revisão humana, e `mesma_entidade_que` nunca soma.

O que sustenta a mudança, tudo do `MEDICAO.md`:
- **A natureza erra mais que o chute trivial.** Acerta 40,0% contra 77,5% de responder sempre `osc`. Como sugestão automática, pioraria o dado.
- **A mesma entidade também.** Acerta 47,5% contra 85,0% de deixar sempre vazio. Dos 17 vínculos falsos, 15 são o primeiro candidato da busca. Somar valores por esse campo juntaria entes diferentes.
- **A confiança não salva o resultado.** A `alta` acerta 48,1%, então barrar só a `baixa`, como sugere o §5.2, deixaria passar 14 erros em 27.

O grupo chegou ao mesmo lugar por outro caminho. Na resposta G-06 do PR #14, o T2 entra só como referência e o modelo local fica fora da v0.1.

**Linhas propostas para o `CONTRATOS.md`** (rascunho no PR #5):

§5, linha do João Rafael:

| Integrante | Recorte | Arquivo | Campos novos | Carga |
| :-- | :-- | :-- | :-- | :-- |
| João Rafael | Pagamentos a favorecidos PJ da PB (2 353 CNPJs, 19 647 pagamentos; coleta de 22/11/2026) | `modulos/ingestao/enriquecimento-favorecidos/dados.jsonl` (+ `dados.meta.json`, `ESQUEMA.md`) | `natureza_rastro`, `origem_natureza`, `confianca`, `mesma_entidade_que`, `justificativa`, `resolvido`, `motivo`, `revisar` | `python carregar.py dados.jsonl --banco <arquivo>.db` → `Favorecido`, `RegistroFavorecido`, `ClassificacaoFavorecido` (SQLite) |

§6, mudança proposta pelo que medi:
- **Nova tabela.** Acrescentar ao contrato C1 (lote publicado) a tabela **`ClassificacaoFavorecido`**: `cnpj`, `natureza_rastro`, `origem_natureza`, `confianca`, `justificativa`, `resolvido`, `motivo`, `revisar`, `modelo` e `spec`.
- **Regra de agregação.** Nenhuma agregação por natureza usa linha com `revisar = 1`. É a mesma regra do `ResumoMudanca` do João Vitor: saída de modelo não chega à tela sem conferência.
- **Mesma entidade.** A sugestão de `mesma_entidade_que` vira linha de `SugestaoMesmaEntidade` do T1 (`origem = modelo_local`, `status = pendente`), e nenhuma view soma por ela (REQ-37).
- **Na v0.1, com o modelo fora (G-06),** a tabela entra só com `origem_natureza = parser`, que cobre 2 216 dos 2 353 favorecidos. As 137 ambíguas aparecem como "natureza não classificada".

## 7. Como reproduzir

```
cd modulos/ingestao/coleta-favorecidos
python coletor.py                       # corpus.jsonl a partir do bruto versionado (sem rede)

cd ../enriquecimento-favorecidos
python -m unittest discover -s tests    # sem rede e sem modelo
python sortear.py                       # refaz o sorteio (o gabarito.jsonl versionado não muda)

# com o Ollama aberto e o qwen3:1.7b baixado
python enriquecer.py --spec pobre --itens gabarito --saida execucoes/gabarito-pobre --timeout 300
python enriquecer.py --spec boa --itens gabarito --saida execucoes/gabarito-boa --timeout 300
python rodar_resto.py                   # as 97 ambíguas fora do gabarito, spec boa
python medir.py execucoes/gabarito-pobre
python medir.py execucoes/gabarito-boa

python montar.py                        # dados.jsonl + dados.meta.json
python carregar.py dados.jsonl --banco rastro.db
```

O enriquecedor recusa pasta de saída que já existe. Para repetir uma execução, use outra `--saida`. No `rodar_resto.py`, mude o nome da pasta `execucoes/ambiguas-resto-boa`.

## 8. Limites

- **Gabarito.** É pré-rótulo do Claude revisado por mim, não rótulo humano puro (seção 4).
- **Amostra pequena.** n = 40, então um item vale 2,5 pontos percentuais. São 31 OSCs em 40. `autarquia`, `consorcio` e `empresa` não têm item no gabarito, e a medição não diz nada sobre elas.
- **As 137 em duas partes.** As sugestões das 137 vêm de duas execuções (40 + 97), com mesmo código, spec, modelo e Ollama, mas em dias diferentes. Não houve uma segunda execução dos 40 para medir a repetição dentro das 137. A única evidência de repetição são os 3 itens da fumaça (`MEDICAO.md` §9), que repetiram todas as decisões.
- **As 97 não têm medida de acurácia.** Elas não estão no gabarito. Só se sabe delas o que a medição dos 40 indica, e é por isso que todas levam `revisar = true`.
- **Só CPU.** Os tempos valem para esta máquina, com a RAM livre registrada. `temperature` 0 e `seed` fixa reduzem a variação, mas não garantem o mesmo resultado em outra máquina ou versão do Ollama.
- **Sem segundo modelo e sem vídeo.** O segundo modelo (§5.4) e o vídeo (item D) eram opcionais e não foram feitos.
