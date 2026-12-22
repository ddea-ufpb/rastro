# Medidas

## exec2-boa.jsonl

Modelo `qwen3:1.7b`, spec `boa-1`, teto 6 passos, raciocínio desligado.

| Medida | Valor |
| :-- | --: |
| Formato válido | 40/40 |
| Acurácia | 26/40 = 65.0% |
| Acurácia entre os resolvidos | 65.0% |
| Tempo total | 1677.8 s |
| Passos por item | média 4.08, máximo 5 |
| Não resolvidos | 0 |

### Matriz de confusão

| gabarito \ modelo | saude | infraestrutura | agua_e_saneamento | agricultura | gestao_e_custeio | outra |
| :-- | --: | --: | --: | --: | --: | --: |
| **saude** | 6 |  |  |  |  |  |
| **educacao** |  | 1 |  |  |  |  |
| **infraestrutura** |  | 17 |  |  |  |  |
| **agua_e_saneamento** |  |  | 2 |  |  |  |
| **agricultura** |  |  |  |  |  | 1 |
| **assistencia_social** |  | 1 |  |  |  |  |
| **esporte_cultura_lazer** | 1 | 7 |  |  |  |  |
| **gestao_e_custeio** | 2 |  |  |  | 1 |  |
| **outra** |  |  |  | 1 |  |  |

### Confiança declarada × acerto

| confiança | acertou | n |
| :-- | :-- | --: |
| alta | sim | 5 |
| media | não | 14 |
| media | sim | 21 |

### Erros (14)

| id | texto | gabarito | modelo | confiança |
| :-- | :-- | :-- | :-- | :-- |
| rastro-sarah-2ffcf551c25b | organização e realização do Festival da Lagosta 2025, no município de Pitimbu, oficialment | esporte_cultura_lazer | saude | media |
| rastro-sarah-19cb1cff5045 | CONSTRUÇÃO DE CAMPO DE FUTEBOL SOCIETY, NO LOTEAMENTO LARA CAROLINA, NO MUNICÍPIO DE PIRPI | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-6c51ce411dbf | Construção do centro de Acolhimento e Desenvolvimento integrado ao centro de Especialidade | assistencia_social | infraestrutura | media |
| rastro-sarah-dfeb45e621d7 | Aquisicao de Patrulha Mecanizada para o municipio de Taperoa PB. | outra | agricultura | media |
| rastro-sarah-356b219e1ee2 | REFORMA NO ESTÁDIO MUNICIPAL SÍLVIO PORTO, ZONA URBANA, SERVIÇOS PREVISTOS: INATALAÇÃO DE  | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-dc4685b1b2c0 | Construção de Portal Turístico no Município de Taperoá - PB Local da obra: 7º13'18.814S 36 | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-cbb32fa533b8 | Reforma de Ginásio Poliesportivo | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-bc7b0883cd72 | Construção da Secretaria Municipal de Educação | educacao | infraestrutura | media |
| rastro-sarah-5523e58c1fd9 | Construção de teatro | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-84e1e024e6a4 | Aquisição de eletrodomésticos (ar-condicionados) para as unidades socioassistenciais do SU | gestao_e_custeio | saude | media |
| rastro-sarah-c7e4eac0817d | Reforma da praca de eventos no municipio de Agua Branca-PB. | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-ae96ff040ac8 | AQUISICAO DE EQUIPAMENTO E MATERIAL PERMANENTE | gestao_e_custeio | saude | media |
| rastro-sarah-7a921446165e | Restauração de Prédio no Centro Histórico - Reconstrução do Palacete Francisco Costa | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-f506949ceccc | Contrapartida Maquinário Agrícola e Creche | agricultura | outra | media |

## exec2-boa-gpu.jsonl

Modelo `qwen3:1.7b`, spec `boa-1`, teto 6 passos, raciocínio desligado.

| Medida | Valor |
| :-- | --: |
| Formato válido | 40/40 |
| Acurácia | 26/40 = 65.0% |
| Acurácia entre os resolvidos | 65.0% |
| Tempo total | 100.7 s |
| Passos por item | média 4.03, máximo 5 |
| Não resolvidos | 0 |

### Matriz de confusão

| gabarito \ modelo | saude | infraestrutura | agua_e_saneamento | agricultura | gestao_e_custeio | outra |
| :-- | --: | --: | --: | --: | --: | --: |
| **saude** | 6 |  |  |  |  |  |
| **educacao** |  | 1 |  |  |  |  |
| **infraestrutura** |  | 17 |  |  |  |  |
| **agua_e_saneamento** |  |  | 2 |  |  |  |
| **agricultura** |  |  |  |  |  | 1 |
| **assistencia_social** |  | 1 |  |  |  |  |
| **esporte_cultura_lazer** |  | 7 |  |  | 1 |  |
| **gestao_e_custeio** | 2 |  |  |  | 1 |  |
| **outra** |  |  |  | 1 |  |  |

### Confiança declarada × acerto

| confiança | acertou | n |
| :-- | :-- | --: |
| alta | não | 1 |
| alta | sim | 5 |
| media | não | 13 |
| media | sim | 21 |

### Erros (14)

| id | texto | gabarito | modelo | confiança |
| :-- | :-- | :-- | :-- | :-- |
| rastro-sarah-2ffcf551c25b | organização e realização do Festival da Lagosta 2025, no município de Pitimbu, oficialment | esporte_cultura_lazer | gestao_e_custeio | media |
| rastro-sarah-19cb1cff5045 | CONSTRUÇÃO DE CAMPO DE FUTEBOL SOCIETY, NO LOTEAMENTO LARA CAROLINA, NO MUNICÍPIO DE PIRPI | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-6c51ce411dbf | Construção do centro de Acolhimento e Desenvolvimento integrado ao centro de Especialidade | assistencia_social | infraestrutura | media |
| rastro-sarah-dfeb45e621d7 | Aquisicao de Patrulha Mecanizada para o municipio de Taperoa PB. | outra | agricultura | alta |
| rastro-sarah-356b219e1ee2 | REFORMA NO ESTÁDIO MUNICIPAL SÍLVIO PORTO, ZONA URBANA, SERVIÇOS PREVISTOS: INATALAÇÃO DE  | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-dc4685b1b2c0 | Construção de Portal Turístico no Município de Taperoá - PB Local da obra: 7º13'18.814S 36 | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-cbb32fa533b8 | Reforma de Ginásio Poliesportivo | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-bc7b0883cd72 | Construção da Secretaria Municipal de Educação | educacao | infraestrutura | media |
| rastro-sarah-5523e58c1fd9 | Construção de teatro | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-84e1e024e6a4 | Aquisição de eletrodomésticos (ar-condicionados) para as unidades socioassistenciais do SU | gestao_e_custeio | saude | media |
| rastro-sarah-c7e4eac0817d | Reforma da praca de eventos no municipio de Agua Branca-PB. | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-ae96ff040ac8 | AQUISICAO DE EQUIPAMENTO E MATERIAL PERMANENTE | gestao_e_custeio | saude | media |
| rastro-sarah-7a921446165e | Restauração de Prédio no Centro Histórico - Reconstrução do Palacete Francisco Costa | esporte_cultura_lazer | infraestrutura | media |
| rastro-sarah-f506949ceccc | Contrapartida Maquinário Agrícola e Creche | agricultura | outra | media |

## Erros que persistiram nas duas

- rastro-sarah-19cb1cff5045
- rastro-sarah-2ffcf551c25b
- rastro-sarah-356b219e1ee2
- rastro-sarah-5523e58c1fd9
- rastro-sarah-6c51ce411dbf
- rastro-sarah-7a921446165e
- rastro-sarah-84e1e024e6a4
- rastro-sarah-ae96ff040ac8
- rastro-sarah-bc7b0883cd72
- rastro-sarah-c7e4eac0817d
- rastro-sarah-cbb32fa533b8
- rastro-sarah-dc4685b1b2c0
- rastro-sarah-dfeb45e621d7
- rastro-sarah-f506949ceccc
