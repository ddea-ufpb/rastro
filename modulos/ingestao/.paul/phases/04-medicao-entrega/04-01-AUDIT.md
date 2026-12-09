# Enterprise Plan Audit Report

**Plan:** .paul/phases/04-medicao-entrega/04-01-PLAN.md
**Audited:** 2026-12-02
**Verdict:** conditionally acceptable; com as emendas aplicadas, aceitável

---

## 1. Executive Verdict

Condicionalmente aceitável. A estrutura está certa: as specs congeladas, a medição separada do enriquecedor, o dado bruto commitado antes da análise e as medidas calculadas a partir de arquivo. Sem emendas, porém, três pontos deixariam o número contestável:

- **Mesma entidade.** A métrica pontuava o não resolvido como acerto sempre que o gabarito era null.
- **Gabarito.** Nada impedia medir contra um gabarito alterado.
- **Execução interrompida.** Não havia regra para ela, e a saída natural (`--sobrescrever`) apaga evidência.

Os três erros comentados também podiam ser escolhidos a dedo. Com as emendas, eu aprovaria.

## 2. What Is Solid (Do Not Change)

- **Specs e código congelados em `e2d1ba7`, com os sha256 conferidos nas duas metas.** É a condição para a comparação pobre × boa medir a spec e não uma edição no meio.
- **Junção pela `chave`.** Elimina a armadilha do `id` (`rastro-fav-…` × CNPJ) registrada no 03-01.
- **Item ausente contado como não resolvido.** Nenhum item some da conta.
- **Baselines calculados do gabarito, não fixados no código.** Se o gabarito mudar, o teste do sha256 pega.
- **Commit das execuções antes do MEDICAO.md.** A data do dado precede a do texto.
- **Teste que confere MEDICAO.md × medidas.json.** Impede "contar uma história que os arquivos não sustentam" (§7 do tutorial).

## 3. Enterprise Gaps Identified

1. **Mesma entidade inflada.** Um não resolvido tem `mesma_entidade_que` null. Com 34 de 40 null no gabarito, cada não resolvido virava acerto, e uma execução que não resolvesse nada marcaria 85%.
2. **Gabarito sem verificação de integridade na medição.** O `medir.py` lia o gabarito sem conferir o sha256 congelado. O zero do B4 ("resultado não reproduzível") começa aqui.
3. **Aborto e interrupção sem regra.** O plano deixava "decidir com o João entre repetir com --sobrescrever ou outra pasta". Em 1 a 2 h de CPU, uma suspensão do notebook é provável, e sobrescrever destrói a evidência da tentativa.
4. **Timeout de 120 s por chamada.** A fumaça teve item de 174 s em 4 passos, cerca de 45 s por chamada. Com a spec pobre, ou com o contexto crescendo, uma chamada pode passar de 120 s e virar `erro_modelo`. Isso mede infraestrutura, não modelo, e três seguidos abortam a execução.
5. **Escolha dos 3 erros a dedo.** Quem escolhe depois de ver tudo pode pegar só os erros que contam a história desejada. Para auditoria, precisa de regra prévia.
6. **Reprodutibilidade sem evidência.** O §6 manda declarar que pode variar, e o B4 zera com "resultado não reproduzível". O plano não tinha nenhuma repetição.
7. **Confiança ignorada na medição.** O §5.2 justifica o campo de confiança ("item com confiança baixa não entra no módulo sem revisão"), e a C4 da 04-02 depende de saber se a confiança separa acerto de erro. O plano não media isso.
8. **Comparabilidade das duas metas.** Conferia o sha256 do código, mas não a versão do Ollama, o `max_passos` e o `timeout`.
9. **Formato do percentual no teste de conferência.** Não estava definido, e o teste ficaria frágil ou frouxo.

## 4. Upgrades Applied to Plan

### Must-Have (Release-Blocking)

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | Mesma entidade inflada por não resolvido | AC-1, Task 1 | Não resolvido ou ausente é erro em mesma entidade, com teste próprio |
| 2 | Gabarito sem integridade na medição | AC-1, Task 1, verification | sha256 contra `gabarito.meta.json`; divergência sai com código 2 sem gravar; teste |
| 3 | Aborto e interrupção sem regra | AC-3, Task 2, verification | Nunca usar `--sobrescrever`; renomear para `-abortada-N`, commitar e citar no MEDICAO.md |

### Strongly Recommended

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | Timeout de 120 s mede infraestrutura | Task 2 | `--timeout 300` igual nas duas; o timeout vai no meta |
| 2 | Erros escolhidos a dedo | AC-4, Task 1, Task 3 | Regra escrita (um por tipo, da boa, primeiro em ordem de chave) em `escolher_erros()`, com teste |
| 3 | Sem evidência de reprodutibilidade | AC-3, Task 2, Task 3, frontmatter | Repetir a fumaça (3 itens fora do gabarito, ~6 min) e comparar no MEDICAO.md |
| 4 | Confiança não medida | AC-1, Task 1, Task 3 | Acurácia por nível de confiança no medidas.json e no MEDICAO.md |
| 5 | Comparabilidade das metas | AC-3, Task 2 verify | Mesma versão do Ollama, `max_passos` e `timeout` nas duas |
| 6 | Formato do percentual | Task 1 | `pct()` única, com uma casa e vírgula, usada pela impressão, pelo MEDICAO.md e pelo teste |

### Deferred (Can Safely Defer)

| # | Finding | Rationale for Deferral |
|---|---------|----------------------|
| 1 | Segundo modelo na execução 2 | É opcional no §5.4 e custa mais 1 a 2 h. Fica para depois das duas medições, se o João pedir |
| 2 | Efeito de ordem (pobre roda antes da boa, com o servidor "quente") | Com temperature 0 e seed fixa, o efeito na decisão é desprezível. Afeta só o tempo do primeiro item, e o tempo total já declara isso |
| 3 | Repetir as execuções inteiras para medir variância | Custa de 2 a 4 h. A fumaça repetida dá a evidência mínima que o §6 pede |
| 4 | Intervalo de confiança da acurácia (n = 40) | O MEDICAO.md já declara que 1 item vale 2,5 pontos percentuais. Bootstrap seria refinamento, não requisito |

## 5. Audit & Compliance Readiness

- **Evidência defensável:** gabarito com sha256 conferido na medição, código e spec com sha256 nas duas metas, dado bruto commitado antes do texto e números do texto conferidos por teste.
- **Falhas silenciosas:** item ausente conta; não resolvido conta como erro nas duas métricas; aborto vira pasta preservada, nunca sobrescrita; timeout maior evita aborto falso.
- **Reconstrução:** `traco.jsonl` por item e regra de escolha dos erros em código, então um terceiro chega às mesmas 3 chaves.
- **O que reprovaria numa auditoria real:** o gabarito é pré-rótulo de LLM revisado por humano. Está declarado, e o MEDICAO.md repete a declaração junto da acurácia, mas é uma limitação estrutural que nenhuma emenda deste plano remove.

## 6. Final Release Bar

- **Antes de entregar:**
  - testes passando, inclusive o do sha256 e o de conferência do texto;
  - duas pastas de 40 linhas com status `concluida` e metas comparáveis;
  - fumaça repetida;
  - nenhuma pasta sobrescrita.
- **Riscos que ficam:**
  - o modelo pode ficar abaixo do baseline, o que é resultado legítimo pelo §7;
  - variação entre rodadas fica só parcialmente medida (3 itens);
  - o gabarito tem a limitação declarada.
- **Assino com as emendas.**

---

**Summary:** Applied 3 must-have + 6 strongly-recommended upgrades. Deferred 4 items.
**Plan status:** Updated and ready for APPLY

---
*Audit performed by PAUL Enterprise Audit Workflow*
*Audit template version: 1.0*
