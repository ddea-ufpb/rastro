# Medidas

## exec1-pobre-qwen3-4b-instruct.jsonl

Modelo `qwen3:4b-instruct-2507-q4_K_M`, spec `pobre-1`, teto 6 passos, raciocínio desligado.

| Medida | Valor |
| :-- | --: |
| Formato válido | 40/40 |
| Acurácia | 34/40 = 85.0% |
| Acurácia entre os resolvidos | 85.0% |
| Tempo total | 200.3 s |
| Passos por item | média 3.38, máximo 5 |
| Não resolvidos | 0 |

### Matriz de confusão

| gabarito \ modelo | saude | educacao | infraestrutura | agua_e_saneamento | agricultura | assistencia_social | esporte_cultura_lazer |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| **saude** | 6 |  |  |  |  |  |  |
| **educacao** |  | 1 |  |  |  |  |  |
| **infraestrutura** |  |  | 16 |  |  |  | 1 |
| **agua_e_saneamento** |  |  |  | 2 |  |  |  |
| **agricultura** |  |  |  |  | 1 |  |  |
| **assistencia_social** | 1 |  |  |  |  |  |  |
| **esporte_cultura_lazer** |  |  |  |  |  |  | 8 |
| **gestao_e_custeio** |  |  | 2 |  |  | 1 |  |
| **outra** |  |  | 1 |  |  |  |  |

### Confiança declarada × acerto

| confiança | acertou | n |
| :-- | :-- | --: |
| alta | não | 4 |
| alta | sim | 33 |
| media | não | 2 |
| media | sim | 1 |

### Erros (6)

| id | texto | gabarito | modelo | confiança |
| :-- | :-- | :-- | :-- | :-- |
| rastro-sarah-6c51ce411dbf | Construção do centro de Acolhimento e Desenvolvimento integrado ao centro de Especialidade | assistencia_social | saude | alta |
| rastro-sarah-dfeb45e621d7 | Aquisicao de Patrulha Mecanizada para o municipio de Taperoa PB. | outra | infraestrutura | alta |
| rastro-sarah-b8375052e651 | REVITALIZACAO DAS IGREJAS DO CENTRO HISTORICO DE JOAO PESSOA - PB. | infraestrutura | esporte_cultura_lazer | media |
| rastro-sarah-84e1e024e6a4 | Aquisição de eletrodomésticos (ar-condicionados) para as unidades socioassistenciais do SU | gestao_e_custeio | assistencia_social | alta |
| rastro-sarah-d20ed47d4176 | Elaboracao de Plano Diretor para o Municipio de Olivedos-PB. | gestao_e_custeio | infraestrutura | alta |
| rastro-sarah-ae96ff040ac8 | AQUISICAO DE EQUIPAMENTO E MATERIAL PERMANENTE | gestao_e_custeio | infraestrutura | media |

## exec2-boa-qwen3-4b-instruct.jsonl

Modelo `qwen3:4b-instruct-2507-q4_K_M`, spec `boa-1`, teto 6 passos, raciocínio desligado.

| Medida | Valor |
| :-- | --: |
| Formato válido | 40/40 |
| Acurácia | 35/40 = 87.5% |
| Acurácia entre os resolvidos | 87.5% |
| Tempo total | 168.2 s |
| Passos por item | média 3.0, máximo 3 |
| Não resolvidos | 0 |

### Matriz de confusão

| gabarito \ modelo | saude | educacao | infraestrutura | agua_e_saneamento | agricultura | assistencia_social | esporte_cultura_lazer |
| :-- | --: | --: | --: | --: | --: | --: | --: |
| **saude** | 6 |  |  |  |  |  |  |
| **educacao** |  | 1 |  |  |  |  |  |
| **infraestrutura** |  |  | 17 |  |  |  |  |
| **agua_e_saneamento** |  |  |  | 2 |  |  |  |
| **agricultura** |  |  |  |  | 1 |  |  |
| **assistencia_social** |  |  |  |  |  | 1 |  |
| **esporte_cultura_lazer** |  |  | 1 |  |  |  | 7 |
| **gestao_e_custeio** | 1 |  | 1 |  |  | 1 |  |
| **outra** |  |  |  |  | 1 |  |  |

### Confiança declarada × acerto

| confiança | acertou | n |
| :-- | :-- | --: |
| alta | não | 4 |
| alta | sim | 33 |
| media | não | 1 |
| media | sim | 2 |

### Erros (5)

| id | texto | gabarito | modelo | confiança |
| :-- | :-- | :-- | :-- | :-- |
| rastro-sarah-dfeb45e621d7 | Aquisicao de Patrulha Mecanizada para o municipio de Taperoa PB. | outra | agricultura | alta |
| rastro-sarah-84e1e024e6a4 | Aquisição de eletrodomésticos (ar-condicionados) para as unidades socioassistenciais do SU | gestao_e_custeio | assistencia_social | alta |
| rastro-sarah-d20ed47d4176 | Elaboracao de Plano Diretor para o Municipio de Olivedos-PB. | gestao_e_custeio | infraestrutura | media |
| rastro-sarah-ae96ff040ac8 | AQUISICAO DE EQUIPAMENTO E MATERIAL PERMANENTE | gestao_e_custeio | saude | alta |
| rastro-sarah-7a921446165e | Restauração de Prédio no Centro Histórico - Reconstrução do Palacete Francisco Costa | esporte_cultura_lazer | infraestrutura | alta |

## Erros que persistiram nas duas

- rastro-sarah-84e1e024e6a4
- rastro-sarah-ae96ff040ac8
- rastro-sarah-d20ed47d4176
- rastro-sarah-dfeb45e621d7
