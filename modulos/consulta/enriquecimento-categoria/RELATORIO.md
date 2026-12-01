# Relatório · Trabalho 2 · Sarah · módulo `consulta`

> **Rascunho.** As seções 6 a 8 só podem ser escritas depois da rotulagem do gabarito (commit
> próprio) e das duas execuções.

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

Commit do gabarito: **[preencher com o hash]**.

## 6. Medições

**[preencher depois das execuções]** `python3 medir.py execucoes/exec1-pobre.jsonl execucoes/exec2-boa.jsonl --saida execucoes/medidas`

| Medida | Execução 1 (pobre) | Execução 2 (boa) |
| :-- | --: | --: |
| Formato válido | | |
| Acurácia | | |
| Tempo total | | |
| Passos por item | | |
| Não resolvidos | | |

Matriz de confusão: `execucoes/medidas.md`.

## 7. Erros comentados

**[preencher]** Três erros com o texto do item e por que o modelo errou; um erro que persistiu
nas duas execuções.

## 8. Uma decisão que muda (C4)

**[preencher com o que a medição mostrar]** Candidata: no `CONTRATOS.md` §5, a linha da Sarah, e
a regra de exibição "a tela só filtra por categoria com `revisar = 0`" — a depender de a confiança
declarada separar acerto de erro (tabela "confiança × acerto" do `medidas.md`).

## 9. Máquina e modelo

| Item | Valor |
| :-- | :-- |
| Processador | Intel Core i5-12450H (12ª geração), 12 threads |
| RAM | 15 GiB |
| GPU | Intel UHD (integrada) e NVIDIA RTX 4050 Mobile, **não usada**: o Ollama roda em Docker sem runtime NVIDIA, só CPU |
| Ollama | 0.12.6 (imagem `ollama/ollama:0.12.6`) |
| Modelo | `qwen3:1.7b` (Q4_K_M, 1,4 GB), raciocínio desligado (`think: false`) |

## 10. Como rodar

```bash
cd modulos/consulta/coleta-emendas && python3 coletor.py          # Etapa 1, a partir do bruto
cd ../enriquecimento-categoria
docker start ollama                                               # ou: docker run -d --name ollama --restart unless-stopped -p 127.0.0.1:11434:11434 ollama/ollama:0.12.6
docker exec ollama ollama pull qwen3:1.7b
python3 agente.py --spec pobre --itens gabarito --saida execucoes/exec1-pobre.jsonl
python3 agente.py --spec boa --itens gabarito --saida execucoes/exec2-boa.jsonl
python3 medir.py execucoes/exec1-pobre.jsonl execucoes/exec2-boa.jsonl --saida execucoes/medidas
python3 agente.py --spec boa --itens corpus --saida dados.jsonl
python3 carregar.py dados.jsonl --banco rastro.db
```

O laço foi escrito do zero em Python, sem partir do `agente.sh` da aula.
