# Regras do normalizador (Etapa 1 · Sarah · módulo `consulta`)

Bruto de 2026-12-01 (`bruto/manifesto-2026-12-01.json`). A coluna "item que motivou" aponta
arquivo e linha em `bruto/` (a linha 1 é o cabeçalho). As contagens saem da execução
`python3 coletor.py` e são impressas no final dela.

Linhas lidas: 2 424 de convênios + 1 974 de planos de transferência especial = 4 398.
Resultado: **3 090 itens** em `corpus.jsonl` e **1 308 descartes** em `descartes.jsonl`.

| Regra | O que faz | Item que motivou | Itens afetados |
| :-- | :-- | :-- | :-- |
| R01 | Lê o CSV como Windows-1252, separador `;`, com o módulo `csv` (sem regex no formato) | Todo o bruto: "Código" vem com o byte `0xF3` no cabeçalho de `emendas-pb-2026-12-01.csv:1` | 7 188 linhas (2 790 emendas + 4 398 objetos) |
| R02 | Colapsa espaços, tira quebra de linha e espaço das pontas do texto do objeto | `convenios-pb-2026-12-01.csv:512` ("sistemas simplificados de abastecimento" com espaço duplo); `planos-te-pb-2026-12-01.csv:50` | 84 |
| R03 | Objeto vazio ou `Sem informação` → DESCARTE `objeto_ausente` | `convenios-pb-2026-12-01.csv:2183` (objeto vazio) | 54 |
| R04 | Objeto com menos de 3 letras → DESCARTE `objeto_sem_texto` (é um valor, não uma descrição) | `planos-te-pb-2026-12-01.csv:269` (objeto = `339.365,00`) | 2 |
| R04b | Objeto igual ao texto fixo "Esse Plano de Trabalho possui mais de um executor e objeto. Consulte o Transferegov.br…" → DESCARTE `objeto_remete_ao_transferegov` | `planos-te-pb-2026-12-01.csv:100` | 40 |
| R05 | Valor `250000,00` → inteiro em centavos (`*_centavos`, unidade do CONTRATOS.md §4); formato diferente → DESCARTE `valor_invalido` | `convenios-pb-2026-12-01.csv:2` (`180748,26`) | 3 090 valores de objeto + 6 valores × 2 790 linhas de emenda; 0 descartes |
| R06 | Data `dd/mm/aaaa` → `aaaa-mm-dd` | `convenios-pb-2026-12-01.csv:3` (`04/01/2016`) | 1 237 (só convênio tem data) |
| R07 | Destino estadual (`PARAÍBA (UF)` no convênio, `ESTADO DA PARAIBA` no plano) → DESCARTE `destino_estadual`: o recorte é município | `convenios-pb-2026-12-01.csv:2` | 242 |
| R08 | Município pelo nome, sem acento e sem o prefixo `MUNICIPIO DE/DO/DA`, contra a lista oficial do IBGE (`municipios-pb-ibge-2026-12-01.json`); dá `municipio_codigo_ibge` e o nome oficial | `planos-te-pb-2026-12-01.csv:2` (`MUNICIPIO DE TRIUNFO` → Triunfo, 2516805) | 3 090 identificados; 1 423 com prefixo retirado |
| R08b | Nome que não está na lista do IBGE → DESCARTE `municipio_nao_identificado` | `convenios-pb-2026-12-01.csv:413` (`SERIDÓ`, nome antigo de São Vicente do Seridó) | 9 |
| R09 | Convênio sem código de emenda → DESCARTE `codigo_emenda_ausente`: sem código não há como ligar à execução | `convenios-pb-2026-12-01.csv:2194` | 230 |
| R10 | Chave = sha256 de `origem_objeto`, `codigo_emenda`, `municipio_codigo_ibge` e número do convênio ou do plano; chave repetida → DESCARTE `duplicado`. O código da emenda entra porque o mesmo convênio é pago por várias emendas | Convênio 824090 (R$ 800 mil, Campina Grande) pago pelas emendas 201524490001, 201529460014 e 201535300010: são três itens, não duplicatas | 3 090 chaves; 0 duplicados neste bruto |
| R11 | `estado_execucao` pela regra do contrato do grupo: pagamento = `pago + rap_pago`, devido = `empenhado − rap_cancelado`; `paga` se pagamento ≥ devido, senão `paga_em_parte`; sem pagamento: `liquidada`, `empenhada` ou `sem_execucao` | `convenios-pb-2026-12-01.csv:3` (emenda 201512680003) | 3 090 (2 347 `paga`, 743 `paga_em_parte`) |
| R12 | Usa os valores das linhas da emenda **no município** quando a fonte separa; senão soma todas as linhas da emenda na PB e marca `estado_execucao_escopo = "emenda"` | Transferência especial vem com localidade `MÚLTIPLO`: `planos-te-pb-2026-12-01.csv:2`; convênio com linha no município: `convenios-pb-2026-12-01.csv:19` | 316 `municipio`, 2 774 `emenda` |
| R13 | Emenda sem linha com UF Paraíba em `EmendasParlamentares.csv` → DESCARTE `execucao_sem_linha_da_pb` | `convenios-pb-2026-12-01.csv:729` (emenda de relator 201912710013, UF `Múltiplo`: os valores são nacionais e não dá para atribuir à cidade) | 731 |

## O que foi mantido como veio, de propósito

- **Caixa e acento do objeto** (457 itens em caixa alta; convênios antigos sem acento, como
  "Pavimentacao"). A Etapa 2 lê o texto como está na fonte, e a tela mostra o texto oficial
  (ADR-0009). Mudar a caixa não ajuda o parser e apagaria a forma original.
- **Situação do plano** `IMPEDIDO` / `IMPEDIDO_REJEICAO_PLANO_TRABALHO` (132 itens): o objeto
  existe e a emenda foi destinada; o campo `situacao_plano` diz que há impedimento.

## Limites conhecidos

- Só 316 itens (10%) têm a execução separada por município; os outros mostram o estado da
  emenda inteira (R12). A tela tem que dizer isso, senão afirma pela cidade algo que é da emenda.
- `SERIDÓ` (9 itens) poderia virar São Vicente do Seridó com uma tabela de nomes antigos; ficou
  como descarte porque é um caso só e a tabela seria uma fonte a mais para manter.
