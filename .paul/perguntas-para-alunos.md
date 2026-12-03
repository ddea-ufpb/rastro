# Perguntas para o grupo: continuação do Rastro (Fases 2 a 6)

**Para:** João Vitor Chaves, João Rafael e Sarah Araújo
**Data:** 2026-12-03
**Estado atual:** a Fase 1 (Fundação) está completa na `main`. Já existem:

- os 4 módulos isolados, cada um com teste e cobertura própria;
- o CI, que falha quando deve;
- o schema `ingestao`, com o contrato do lote publicado imposto pelo banco;
- o Docker Compose, sem superusuário;
- a publicação de imagens, que só acontece com o CI verde;
- a `main` protegida.

Detalhes em `.paul/ROADMAP.md` e `.paul/phases/01-fundacao/`.

## Como responder

- Cada pergunta tem um código (ex.: **G-01**). Responda citando o código, num comentário de PR, numa issue ou direto neste arquivo, via PR.
- A coluna **Para** indica quem precisa responder. "Todos" quer dizer que precisamos de um consenso do grupo.
- Quando as specs divergem, as opções de cada uma aparecem lado a lado. Dá para escolher uma, combinar as opções ou propor outra.
- **Bloqueia** diz que fase ou plano não começa sem a resposta. Responda essas primeiro.

---

## 0. Organização do grupo (bloqueia tudo)

| Código | Para | Pergunta | Bloqueia |
|--------|------|----------|----------|
| G-01 | Todos | São 4 módulos (`ingestao`, `nucleo`, `consulta`, `saida`) e 3 pessoas. Quem fica responsável por qual módulo? Algum módulo fica compartilhado, e com que regra de revisão? | Fase 2 |
| G-02 | Todos | Cada módulo terá seu próprio `.paul/` (`modulos/<m>/.paul/`), com ciclo Plan → Audit → Apply → Unify por responsável. O PAUL da raiz continua só coordenando. Concordam? | Fase 2 |
| G-03 | João Vitor | O `CONTRATOS.md` (FI-02) está como rascunho no PR #5. Quando ele sai do rascunho? Quem revisa? Ele passa a ser a fonte única dos contratos entre módulos (lote publicado, views, eventos de mudança)? | Inits por módulo |
| G-04 | Todos | A `main` agora exige PR com os checks `python`, `web` e `compose` verdes, mas não exige aprovação humana. O grupo quer exigir 1 aprovação de outro aluno? | Nada (ajuste de regra) |
| G-05 | João Vitor, João Rafael | Os PRs #3, #4 (João Vitor) e #9 (João Rafael) estão parados até receberem rebase na `main`, porque só assim ganham o check `compose`. Vocês fazem o rebase, ou esses PRs do Trabalho 2 ficam fora da `main`? | Merge do T2 |
| G-06 | Todos | O código do Trabalho 2 entra no produto ou fica só como entrega da disciplina? Hoje ele vive fora do pacote. São eles: `modulos/ingestao/coleta-favorecidos/` e `enriquecimento-favorecidos/` (PR #9), e mudanças entre lotes (PR #3). Se entrar, em que fase e em que módulo? | Fase 2/3 |
| G-07 | Todos | Quais são as datas de entrega da disciplina (por fase ou módulo)? Precisamos encaixar as Fases 2 a 6 no calendário de 2026.2. | Planejamento |

---

## 1. Fase 2: Ingestão PB (`ingestao`)

### 1.1 Fonte e coleta

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| I-01 | Sarah, João Rafael | Qual é a URL exata do ZIP e o nome do(s) CSV(s) dentro dele? Precisamos de um arquivo real de exemplo, recortado para PB, fora do Git, para os testes de contrato. | SA: `fonte-portal.md` §1; JR: `fonte-portal.md`, com o CNPJ em `EmendasParlamentares_PorFavorecido.csv` | Plano 02-01 |
| I-02 | Todos | Como e quando coletar? | JV: `rastro sincronizar` idempotente. SA: diário às 04:00 (America/Recife), com `GET` condicional por ETag. JR: `rastro importar --baixar` diário, asyncio e escritor único | Plano 02-01 |
| I-03 | Sarah | O ETag do portal é estável? Em algum momento o arquivo mudou sem o ETag mudar, ou o contrário? E o `Last-Modified` é confiável como `data_referencia` do lote? | — | Plano 02-01 |
| I-04 | Todos | Que limites fazem um lote ser recusado? O schema já tem os motivos `queda_de_volume` e `descartes_acima_do_limite`. Qual queda de volume em relação ao lote anterior recusa o lote (ex.: −10%)? Qual fração de descartes recusa? | Nenhuma spec fixa números | Plano 02-02 |
| I-05 | Todos | O arquivo é cumulativo (2014–2026). Guardamos todos os lotes publicados para sempre, ou definimos uma retenção? O schema hoje proíbe apagar lote publicado. | — | Fase 2 |
| I-06 | Todos | O ZIP baixado fica guardado, como prova do lote, ou só o `sha256` e os metadados? Se ficar, onde (volume, objeto) e por quanto tempo? | — | Fase 2 |

### 1.2 Recorte e município

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| I-07 | Sarah | 49% das linhas da PB não têm município único: 454 são de nível estadual e 917 aparecem como `MÚLTIPLO`, somando 86% do valor empenhado. Essas linhas são guardadas? Como são atribuídas à cidade: não atribuídas, mostradas como "estado/múltiplos" ou rateadas? | SA: ADR-0008, REQ-09, REQ-54–56 | Plano 02-01 (schema da emenda) |
| I-08 | Todos | O filtro "PB" usa a UF de destino da emenda, a UF do favorecido ou as duas? Uma emenda de outro estado com favorecido na PB entra? | — | Plano 02-01 |
| I-09 | Sarah | Autores coletivos (bancada, comissão) têm código próprio. Relator e 2014 vêm sem autor. Como cada caso aparece no dado e na tela? | SA: REQ-21, REQ-30, REQ-57 | Plano 02-01 |
| I-10 | Todos | Qual é a chave natural da emenda no arquivo (o `codigo` do schema, até 32 caracteres)? Ela é única por linha, ou uma emenda tem várias linhas (por favorecido, por ano de pagamento)? | — | Plano 02-01 |

### 1.3 Favorecidos e LGPD

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| I-11 | Todos | O que fazer com favorecido pessoa física? | JV: agregado por emenda e mês, sem nome e sem CPF (ADR-0007). SA: PF nunca identificada. JR: PF descartada antes de persistir (ADR-0001) | Plano 02-02 |
| I-12 | João Rafael, todos | Empresário individual/MEI: 17 de 190 tinham CPF no nome. Descartamos todo empresário individual (JR ADR-0004), ou só os que têm CPF no nome? Como detectar isso de forma confiável? | JR: descarta todos | Plano 02-02 |
| I-13 | João Rafael | O favorecido é identificado só por CNPJ e um nome parecido vira sugestão que "nunca soma". Na Fase 2 entra só o CNPJ, ou o mecanismo de sugestão também? CNPJ raiz (8 dígitos) agrupa filiais? | JR: ADR-0001 | Plano 02-02 |
| I-14 | João Rafael, todos | Descartes por município ficam visíveis junto do resultado (JR ADR-0009). O que exatamente é contado: linhas, valor ou as duas coisas? E aparece por motivo de descarte? | JR: ADR-0009 | Plano 02-02 e Fase 4 |
| I-15 | João Rafael | O enriquecimento com modelo local (PR #9) entra no produto? Se entrar: qual modelo, onde roda (contêiner? GPU?) e qual é a garantia de que a saída do modelo nunca vira dado "oficial" sem marcação? | — | Fase 2/3 |

### 1.4 Colunas de valor

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| I-16 | Todos | Quais colunas de valor a tabela `emenda` guarda? Empenhado, liquidado, pago e os três de restos a pagar (inscrito, cancelado, pago)? Em que tipo (`numeric(15,2)`), e valor negativo é aceito? | SA: ADR-0003; JV: REQ-15 | Plano 02-01 |
| I-17 | Sarah | O valor pago em restos a pagar nos anos seguintes muda a fase de 63% das linhas. O arquivo já traz esses três campos por linha, ou é preciso juntar com outro arquivo? | SA: ADR-0003 | Plano 02-01 |

---

## 2. Fase 3: Núcleo (`nucleo`)

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| N-01 | Todos | Que modelo de estado de execução usar? | JV: 5 estados (ADR-0006, *proposta*). SA: `fase_simples`, com restos a pagar (ADR-0003). JR: fase derivada dos valores, com restos a pagar (ADR-0005) | Fase 3 |
| N-02 | Todos | Qual é a regra exata de derivação? Por exemplo: "pago > 0 ⇒ pago"; "liquidado > pago ⇒ …". E como entram restos a pagar e cancelamento? Precisamos da tabela de verdade completa, porque o CI vai exigir 100% dos ramos testados. | — | Fase 3 |
| N-03 | Todos | A tabela de tradução (termo técnico → linguagem simples) traz o texto de cada estado, a fonte e a versão. Quem escreve esses textos? Qual fonte oficial é citada (glossário da CGU, Siafi)? Quem aprova uma mudança de texto? | SA: ADR-0003; JV: ADR-0008 | Fase 3 |
| N-04 | Todos | Quais são as "expressões proibidas" (métrica "0 expressões proibidas")? Existe uma lista, por exemplo palavras que sugerem juízo como "desviado" ou "atrasado"? | Brief / PROJECT | Fase 3 |
| N-05 | João Vitor | Como se calculam as mudanças entre lotes (seu T2, PR #3)? Qual é a granularidade (emenda, campo)? Mudança de valor, de fase ou as duas? E como a Fase 5 consome isso (tabela, evento)? | JV: AsyncAPI | Fase 3 e 5 |
| N-06 | Todos | O núcleo lê só a view `ingestao.emenda_vigente`, ou precisa também do lote anterior para calcular diferenças? Se precisar, criamos uma view `ingestao.emenda_por_lote`, com o mesmo controle de acesso por papel? | — | Fase 3 |

---

## 3. Fase 4: Consulta (`consulta`)

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| C-01 | Todos | Que OpenAPI é a base? | JV: 20 operações. JR: 17 operações. SA: OpenAPI + `rotas-html.md`. Precisamos de um `openapi.yaml` único e versionado (`/api/v1`) | Fase 4 |
| C-02 | Todos | Quais telas entram na v0.1? Para cada tela escolhida, qual spec é a referência? | JV: 19 telas (P01–P11, D01, S01–S05, O01–O02). JR: 15 (P01–P10, S01–S03, O01–O02). SA: 15 (A01–A15) | Fase 4 |
| C-03 | Todos | O "previsto" (destinado à cidade) e o "recebido" (por entidades da cidade) ficam em blocos separados e não se somam (3 de 3 specs). Qual é o texto de cada bloco e qual é a definição exata de cada valor? | JV ADR-0010, SA ADR-0008, JR ADR-0010 | Fase 4 |
| C-04 | Todos | Na busca por município, parlamentar e função: quais filtros e ordenações são obrigatórios? Que paginação usar (cursor ou offset)? | — | Fase 4 |
| C-05 | Todos | Que formato de citação da emenda usar (o texto para jornalista copiar)? Deve trazer fonte, lote e data de extração. | — | Fase 4 |
| C-06 | Todos | Metas de desempenho: o p95 fica abaixo de 100 ms no detalhe e de 500 ms na página do município, medido onde (local ou no host) e com quantos usuários simultâneos? | Métrica QA-04 | Fase 4/6 |
| C-07 | Todos | Acessibilidade (WCAG 2.2 AA, axe sem violações graves): quem faz o teste manual com leitor de tela? E no celular, qual tamanho mínimo de tela? | — | Fase 4 |

---

## 4. Fase 5: Saída (`saida`)

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| S-01 | Todos | Que canal de alerta usar? Isso tem impacto de LGPD. | JV: chave anônima de 128 bits, alerta no painel. SA: sem alertas. JR: e-mail com confirmação dupla, token de gestão e entrega única; o e-mail é apagado ao cancelar (ADR-0006) | Fase 5 |
| S-02 | João Rafael | Se o canal for e-mail: que serviço de envio usar (SMTP próprio, SES ou outro)? Quem paga? Com que domínio? E como se testa sem mandar e-mail de verdade? | JR: `email-alerta.md` | Fase 5 |
| S-03 | Todos | Assinatura "por filtro e limiar": quais filtros (município, parlamentar, função) e que limiar (variação mínima em R$ ou %)? | JV | Fase 5 |
| S-04 | Todos | O alerta é entregue uma única vez por (assinatura, mudança). Se um lote é publicado e depois substituído no mesmo dia, o alerta do primeiro lote ainda vale? | — | Fase 5 |

---

## 5. Fase 6: Brasil 2025 + desempenho

| Código | Para | Pergunta | Opções nas specs | Bloqueia |
|--------|------|----------|------------------|----------|
| D-01 | Todos | Que ferramenta de carga usar? | JV: script httpx. SA: Locust. JR: k6 | Fase 6 |
| D-02 | Todos | O ETL do ZIP completo (Brasil) tem a meta de ≤ 10 min. Em que máquina essa meta vale, CI ou host? | — | Fase 6 |
| D-03 | Todos | No recorte "Brasil 2025": entram todos os anos de pagamento de emendas de 2025, ou só os pagamentos feitos em 2025? | — | Fase 6 |

---

## 6. Perguntas específicas por aluno

### Sarah Araújo
- **SA-01:** você validou a fonte contra o arquivo real no T1. Pode deixar o script de validação ou o notebook no repositório (fora do pacote), para a Fase 2 reproduzir a análise (49% sem município, restos a pagar)?
- **SA-02:** a sua spec usa Jinja/HTMX no front-end e o grupo decidiu por Next.js. Algo do `rotas-html.md` precisa ser preservado, como URLs públicas estáveis para citar?
- **SA-03:** a sua spec não tem alertas. Você concorda com manter o módulo `saida` (o README exige 4 módulos)?

### João Vitor Chaves
- **JV-01:** a sua rastreabilidade (`verificar.py`, 112 REQ) pode virar o gate de "100% dos REQ com teste no CI"? Qual conjunto de REQ vale depois da mescla das 3 specs?
- **JV-02:** os 5 estados (ADR-0006) estão como *proposta*. O que falta para virarem decisão? Há dados do arquivo real que sustentem os 5?
- **JV-03:** a AsyncAPI descreve eventos de mudança. Eles são uma tabela no banco (outbox) ou uma fila? A Fase 1 não tem broker; vale manter só no PostgreSQL?

### João Rafael
- **JR-01:** a pasta `modulos/ingestao/coleta-favorecidos/`, citada na sua spec, não existe em nenhum branch remoto. Ela é o PR #9 ou outra coisa?
- **JR-02:** os volumes reais da PB (31 840 pagamentos, 19 647 linhas de PJ, 2 353 CNPJs) são de que data? Podemos usar esses números como referência de teste de volume (`queda_de_volume`)?
- **JR-03:** a sua spec prefere React + Vite (SPA) e o grupo decidiu por Next.js. Alguma tela sua depende de algo que só funciona como SPA?

---

## 7. Perguntas para o professor (fora do grupo, mas bloqueiam)

| Código | Pergunta | Bloqueia |
|--------|----------|----------|
| P-01 | Onde o sistema vai ficar hospedado (servidor da UFPB, nuvem, outro)? Quem dá o acesso? As imagens já estão prontas no GHCR (privadas). | Deploy real |
| P-02 | O sistema precisa ficar público, com domínio e HTTPS, durante a avaliação? | Deploy real |
| P-03 | O e-mail de assinante (canal do João Rafael) é aceitável na disciplina, do ponto de vista de LGPD, ou é preferível o canal anônimo? | Fase 5 |

---

## Prioridade de resposta

1. **Agora (bloqueia a Fase 2):** G-01, G-02, G-03, G-06, I-01, I-02, I-07, I-08, I-10, I-11, I-12, I-16.
2. **Antes do segundo plano da Fase 2:** I-04, I-05, I-06, I-13, I-14, I-15, I-17.
3. **Antes da Fase 3:** N-01 a N-06.
4. **Antes da Fase 4 em diante:** C-*, S-*, D-*, P-*.
