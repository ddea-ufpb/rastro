# Medidas

## exec1-pobre.jsonl

Modelo `qwen3:1.7b`, spec `pobre-1`, teto 6 passos, raciocínio desligado.

| Medida | Valor |
| :-- | --: |
| Formato válido | 40/40 |
| Acurácia | 15/40 = 37.5% |
| Acurácia entre os resolvidos | 37.5% |
| Tempo total | 659.5 s |
| Passos por item | média 3.0, máximo 3 |
| Não resolvidos | 0 |

### Matriz de confusão

| gabarito \ modelo | saude | educacao | infraestrutura | agricultura | outra |
| :-- | --: | --: | --: | --: | --: |
| **saude** | 5 |  |  |  | 1 |
| **educacao** |  |  |  |  | 1 |
| **infraestrutura** |  | 1 | 10 |  | 6 |
| **agua_e_saneamento** |  |  |  |  | 2 |
| **agricultura** |  |  |  |  | 1 |
| **assistencia_social** |  |  |  |  | 1 |
| **esporte_cultura_lazer** |  |  |  |  | 8 |
| **gestao_e_custeio** | 1 |  |  |  | 2 |
| **outra** |  |  |  | 1 |  |

### Confiança declarada × acerto

| confiança | acertou | n |
| :-- | :-- | --: |
| alta | não | 25 |
| alta | sim | 15 |

### Erros (25)

| id | texto | gabarito | modelo | confiança |
| :-- | :-- | :-- | :-- | :-- |
| rastro-sarah-2d79a58c9990 | Pavimentação de ruas, dentro do perímetro urbano. | infraestrutura | outra | alta |
| rastro-sarah-2ffcf551c25b | organização e realização do Festival da Lagosta 2025, no município de Pitimbu, oficialment | esporte_cultura_lazer | outra | alta |
| rastro-sarah-35a2013ee318 | Pavimentação de 02 (duas) ruas em paralelepípedos totalizando 2.220 m², em área urbana, co | infraestrutura | outra | alta |
| rastro-sarah-15644a7767fd | Pavimentação De Estradas Vicinais no Sítio Jacaré conforme coordenadas iniciais: Latitude: | infraestrutura | outra | alta |
| rastro-sarah-19cb1cff5045 | CONSTRUÇÃO DE CAMPO DE FUTEBOL SOCIETY, NO LOTEAMENTO LARA CAROLINA, NO MUNICÍPIO DE PIRPI | esporte_cultura_lazer | outra | alta |
| rastro-sarah-2cb55295881a | Abastecimento de água rural no municipio | agua_e_saneamento | outra | alta |
| rastro-sarah-6c51ce411dbf | Construção do centro de Acolhimento e Desenvolvimento integrado ao centro de Especialidade | assistencia_social | outra | alta |
| rastro-sarah-0b45cc13f47e | Pavimentação em Paralelepípedo na Área Urbana do Município de Mamanguape/PB. O presente ob | infraestrutura | outra | alta |
| rastro-sarah-dfeb45e621d7 | Aquisicao de Patrulha Mecanizada para o municipio de Taperoa PB. | outra | agricultura | alta |
| rastro-sarah-356b219e1ee2 | REFORMA NO ESTÁDIO MUNICIPAL SÍLVIO PORTO, ZONA URBANA, SERVIÇOS PREVISTOS: INATALAÇÃO DE  | esporte_cultura_lazer | outra | alta |
| rastro-sarah-b8375052e651 | REVITALIZACAO DAS IGREJAS DO CENTRO HISTORICO DE JOAO PESSOA - PB. | infraestrutura | educacao | alta |
| rastro-sarah-dc4685b1b2c0 | Construção de Portal Turístico no Município de Taperoá - PB Local da obra: 7º13'18.814S 36 | esporte_cultura_lazer | outra | alta |
| rastro-sarah-6fb50f841118 | Perfuração de 05 poços para o abastecimento de água na zona urbana do municipio de São Jos | agua_e_saneamento | outra | alta |
| rastro-sarah-cbb32fa533b8 | Reforma de Ginásio Poliesportivo | esporte_cultura_lazer | outra | alta |
| rastro-sarah-bc7b0883cd72 | Construção da Secretaria Municipal de Educação | educacao | outra | alta |
| rastro-sarah-5523e58c1fd9 | Construção de teatro | esporte_cultura_lazer | outra | alta |
| rastro-sarah-84e1e024e6a4 | Aquisição de eletrodomésticos (ar-condicionados) para as unidades socioassistenciais do SU | gestao_e_custeio | outra | alta |
| rastro-sarah-d20ed47d4176 | Elaboracao de Plano Diretor para o Municipio de Olivedos-PB. | gestao_e_custeio | outra | alta |
| rastro-sarah-c7e4eac0817d | Reforma da praca de eventos no municipio de Agua Branca-PB. | esporte_cultura_lazer | outra | alta |
| rastro-sarah-20df9c79885c | Pavimentação em vias urbanas | infraestrutura | outra | alta |
| rastro-sarah-ae96ff040ac8 | AQUISICAO DE EQUIPAMENTO E MATERIAL PERMANENTE | gestao_e_custeio | saude | alta |
| rastro-sarah-7a921446165e | Restauração de Prédio no Centro Histórico - Reconstrução do Palacete Francisco Costa | esporte_cultura_lazer | outra | alta |
| rastro-sarah-95ea74cf867e | Aquisição de medicamentos destinados à Farmácia Básica, contemplando o Componente REMUME,  | saude | outra | alta |
| rastro-sarah-0816395a3601 | Implantação de Pavimentação Urbana | infraestrutura | outra | alta |
| rastro-sarah-f506949ceccc | Contrapartida Maquinário Agrícola e Creche | agricultura | outra | alta |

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
