# Relatório de auditoria do plano

**Plano:** `modulos/ingestao/.paul/phases/02-gabarito/02-01-PLAN.md`
**Auditado em:** 2026-11-27
**Veredito:** aceitável com condições → pronto para APPLY depois das melhorias abaixo

---

## 1. Veredito

Aceitável com condições. A separação entre parser e modelo é boa, e a proibição de LLM nesta fase é explícita. Mas o plano tinha dois defeitos que poderiam invalidar o B4, que vale 15 pontos:

1. **A planilha pedia que o rotulador digitasse o CNPJ e casava as linhas por `id`/`chave`.** Ao salvar, o Excel transforma o CNPJ em número (`8,76112E+12`) e uma chave hexadecimal como `1234e567` em notação científica. Na prática, o `--consolidar` falharia ou casaria a linha errada depois do trabalho manual.
2. **A prova de "rotulado antes" dependia só da data do commit**, que o próprio autor define.

## 2. O que está sólido (não mudar)

- A regra "nenhuma chamada a LLM nesta fase, nem para conferir" e a proibição de o Claude sugerir rótulos protegem a independência do gabarito.
- O sorteio é determinístico (semente fixa, ordem por chave, data fixa no meta), então o professor consegue refazer a amostra.
- A estratificação foi declarada antes de rotular e vai ser reportada por estrato, então não infla a acurácia em silêncio.
- `buscar_semelhante` é determinístico e restrito ao mesmo município (REQ-36 do T1), e é a mesma função que vira ferramenta na Fase 3. Assim, o rotulador e o modelo veem os mesmos candidatos.
- A proteção contra sobrescrever uma planilha já rotulada evita perder o trabalho manual.
- Uma natureza desconhecida vai para "ambígua" e nunca gera exceção.

## 3. Lacunas encontradas

1. A planilha não sobrevive ao Excel: CNPJ, chave, codificação e separador mudam.
2. A data do commit não basta como prova. O sha256 do gabarito não estava ancorado num lugar visível (PR).
3. O histórico não mostrava a planilha vazia antes da preenchida. Não ficava evidente que os rótulos foram acrescentados depois do sorteio.
4. A coluna de similaridade na planilha poderia ancorar o rotulador (viés).
5. Há um só rotulador, sem medida de concordância.
6. A tag git do gabarito não é criada.

## 4. Melhorias aplicadas ao plano

### Obrigatórias (bloqueiam a entrega)

| # | Lacuna | Seção do plano | Mudança aplicada |
|---|---------|----------------------|----------------|
| 1 | A planilha não sobrevive ao Excel | AC-6, Tasks 2 e 4, checkpoint, verificação | Casamento por `n` + `razao_social`; candidato pelo **número** 1–5; leitura UTF-8/cp1252 e `;`/`,`; teste com uma planilha "salva pelo Excel" |
| 2 | A prova depende da data do commit | AC-7, Task 4 | sha256 do `gabarito.jsonl` no meta, na mensagem do commit e no PR rascunho (data do servidor do GitHub) |

### Fortemente recomendadas

| # | Lacuna | Seção do plano | Mudança aplicada |
|---|---------|----------------------|----------------|
| 1 | Planilha vazia não aparece no histórico | AC-7, Task 2 (verify), Task 4 | O commit 1 com a planilha vazia é feito **antes** do checkpoint; o commit 2 traz os rótulos |
| 2 | A similaridade pode ancorar o rotulador | Task 2 | A planilha não tem coluna de similaridade |

### Adiadas (podem esperar)

| # | Lacuna | Por que pode esperar |
|---|---------|----------------------|
| 1 | Rotulador único, sem concordância | O tutorial pede rotulagem pelo aluno, que é um só. Isso vai registrado como limite no relatório da Fase 4 |
| 2 | Tag git do gabarito | O sha256 no PR e no commit já ancora o arquivo, e uma tag no repositório do grupo seria ruído |

## 5. Prontidão para auditoria

- **Evidência:** semente, população, estratos e sha256 do corpus no meta; planilha vazia → preenchida em dois commits; sha256 do gabarito no PR.
- **Falha silenciosa:** o `--consolidar` falha com o número da linha e não grava nada parcial.
- **Reconstrução:** qualquer pessoa refaz o sorteio a partir do corpus versionado e confere o sha256.
- **Responsabilidade:** os rótulos são do João, e isso está declarado no `ROTULAGEM.md` e no meta.

## 6. Critério final de entrega

- Antes do push: testes passando (incluindo o do Excel), 40 itens válidos, nenhum rastro de Ollama na branch, varredura de CPF limpa.
- Risco que fica: estrato "com candidato" pequeno. Se tiver menos de 15 entidades, a amostra usa todas, e isso fica registrado no meta.
- Com essas mudanças, eu assinaria.

---

**Resumo:** aplicadas 2 melhorias obrigatórias e 2 fortemente recomendadas. 2 adiadas.
**Situação do plano:** atualizado e pronto para APPLY

---
*Auditoria feita pelo PAUL Enterprise Audit Workflow*
*Versão do modelo de auditoria: 1.0*
