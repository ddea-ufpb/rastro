# Guia de rotulagem do gabarito

Quem rotula: **Sarah, à mão**, antes de qualquer execução do enriquecedor. Nenhum modelo sugere
rótulo.

## Passo a passo

1. `python3 sortear.py` gera `rotular.csv` com 40 itens sorteados (semente 20261201) e a coluna
   `categoria` vazia.
2. Para cada linha, leia o `texto` e escreva na coluna `categoria` **uma** das categorias de
   `referencia/categorias_boa.json`, seguindo as regras de desempate R1–R9 desse arquivo. Use a
   coluna `nota` para dúvida ou para dizer qual regra decidiu (ex.: `R6: cita pavimentação e UBS`).
3. `python3 sortear.py --fechar` confere que as 40 categorias são válidas e grava
   `gabarito.jsonl` e `gabarito.meta.json`.
4. Commit de `rotular.csv`, `gabarito.jsonl` e `gabarito.meta.json` **antes** de rodar
   `agente.py`. O agente confere isso e não roda se o gabarito não estiver commitado.

## Categorias

`saude`, `educacao`, `infraestrutura`, `agua_e_saneamento`, `agricultura`,
`assistencia_social`, `esporte_cultura_lazer`, `gestao_e_custeio`, `outra`, `sem_informacao`.
A descrição de cada uma e as regras de desempate estão em `referencia/categorias_boa.json`: é o
mesmo texto que o agente recebe na execução 2, para que o gabarito e a especificação boa meçam a
mesma coisa.

## Por que o rótulo é a categoria do morador, e não a função oficial

A função oficial já está no CSV (`funcao_oficial` no corpus): copiá-la é trabalho de parser. O
gabarito mede outra coisa: **para que o dinheiro serve, segundo o texto do objeto**. Nos planos de
transferência especial a função oficial é sempre "Encargos especiais" e não diz nada; nos
convênios ela pode divergir do texto (função Urbanismo com objeto de quadra esportiva).
