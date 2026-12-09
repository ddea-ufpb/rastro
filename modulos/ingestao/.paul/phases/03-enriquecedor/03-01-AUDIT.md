# Enterprise Plan Audit Report

**Plan:** .paul/phases/03-enriquecedor/03-01-PLAN.md
**Audited:** 2026-11-30
**Verdict:** conditionally acceptable, e aceitável depois das emendas aplicadas

---

## 1. Executive Verdict

O plano é condicionalmente aceitável. A arquitetura está certa: um laço escrito à mão, lista branca por dict, `chamar` injetável, só stdlib e o gabarito isolado. Sem emendas, havia quatro problemas que tornariam a medição da Fase 4 contestável ou perderiam evidência:

- a semântica de `buscar_semelhante` era ambígua;
- a contagem de passos com várias `tool_calls` não estava definida;
- uma execução podia sobrescrever outra em silêncio;
- não havia prova automática de que a spec boa não vazou o gabarito.

Com as emendas, eu aprovaria.

## 2. What Is Solid (Do Not Change)

- **Lista branca por dict e nenhum `eval`/`exec`/`subprocess`, verificados por grep.** Cobre o zero automático do B3 de forma demonstrável.
- **`chamar` injetável com modelo falso.** Os testes do laço rodam sem rede e são determinísticos. É a única forma barata de provar teto, ferramenta desconhecida e falta de tool_call.
- **Seleção "gabarito" refeita por `sortear()` só pelos ids.** O enriquecedor nunca abre `gabarito.jsonl`. O isolamento é estrutural, não depende de disciplina.
- **Flush item a item em `saida.jsonl`.** Uma queda não apaga o trabalho já feito.
- **Tag fixa como constante e conferência de `/api/tags` antes de começar.** Cobre o zero do B4 e o problema do servidor errado na porta 11434.
- **Fumaça fora do gabarito.** O modelo real roda sem contaminar a medição.

## 3. Enterprise Gaps Identified

1. **`buscar_semelhante(cnpj)` ambíguo.** O parâmetro `cnpj` existia, mas a ferramenta devolvia o item corrente. Não estava claro se o modelo podia consultar outra entidade nem o que acontecia com um CNPJ inválido. Além disso, a validação de `mesma_entidade_que` dependia de estado mutável ("guarda os CNPJs devolvidos").
2. **Passo × várias tool_calls.** O Ollama pode devolver mais de uma chamada por resposta. Sem regra, a contagem de passos (uma das 5 medidas do §5.4) e o término ficam indefinidos.
3. **Sobrescrita silenciosa de execução.** Rodar duas vezes com o mesmo `--saida` destrói a evidência de uma medição. É perda de dados.
4. **Vazamento do gabarito para a spec boa.** O plano dizia "exemplos genéricos", mas não tinha verificação. Um nome do gabarito na referência invalida o B4.
5. **Falha silenciosa em massa.** Com o Ollama fora no meio da execução, os 137 itens viram `erro_modelo` em segundos, a execução "termina", e o meta parece normal.
6. **Truncamento de contexto.** O `num_ctx` padrão do Ollama pode cortar o histórico sem erro. O modelo erra, e ninguém vê por quê.
7. **Reconstrução pós-incidente.** O `saida.jsonl` só tem o resultado final. Sem o traço das chamadas, não dá para comentar os 3 erros nem explicar os passos por item (Fase 4).
8. **Versão do código.** O meta tinha hash de spec e corpus, mas não do código que rodou.

## 4. Upgrades Applied to Plan

### Must-Have (Release-Blocking)

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | `buscar_semelhante` ambíguo | Task 1 action | Índice {cnpj: item} só leitura; CNPJ inválido ou ausente devolve erro; a validação usa sempre os candidatos do item corrente, calculados uma vez |
| 2 | Passo × várias tool_calls | Task 2 action | Passo = resposta do modelo; execução em ordem; registrar válido encerra; o resto vai ao traço; teste próprio |
| 3 | Sobrescrita de execução | AC-7, Task 2 | Código 2 sem `--sobrescrever`; teste |
| 4 | Vazamento do gabarito | AC-8, Task 1 verify, verification | Teste varre `referencias/` e `specs/` pelas 40 razões sociais (sem acento e em maiúsculas) |

### Strongly Recommended

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | Falha silenciosa em massa | AC-7, Task 2 | 3 `erro_modelo` seguidos abortam (código 3, status "abortada"); fim normal com status "concluida" |
| 2 | Truncamento de contexto | Task 2 | `num_ctx: 8192` fixo; `prompt_eval_count` por chamada no traço |
| 3 | Reprodutibilidade declarada | Task 2, verification | `seed: 42` em options; seed e num_ctx no meta |
| 4 | Sem traço | AC-7, Task 2, Task 3 files | `traco.jsonl` por item com cada chamada, argumento normalizado e resultado |
| 5 | Versão do código | Task 2, verification | sha256 de `enriquecer.py` e `ferramentas.py` no meta, sem subprocess de git |

### Deferred (Can Safely Defer)

| # | Finding | Rationale for Deferral |
|---|---------|----------------------|
| 1 | `consultar_naturezas` repetido incha o contexto | O teto de 6 passos e o `num_ctx` de 8192 limitam o efeito. Se a fumaça mostrar o problema, entra na Fase 4. |
| 2 | Seed e temperatura 0 não garantem o mesmo resultado em outra máquina | O tutorial §6 só pede declarar. O meta declara a máquina e a versão do Ollama. |
| 3 | Resíduo de `<think>` no content com `think:false` | O Ollama 0.40 trata isso. Se ocorrer, a resposta sem tool_call já volta como aviso e conta passo. |
| 4 | RAM fora do Windows | A entrega roda no Windows. Fora dele, o meta grava null. |

## 5. Audit & Compliance Readiness

- **Evidência defensável:** o meta tem hashes de código, spec, referência e corpus, mais modelo, versão, options e máquina. O gabarito tem sha256 anterior ao modelo. Uma execução fica reconstituível.
- **Falhas silenciosas:** cobertas pelo status no meta, pelo código de saída, pelo aborto por erros seguidos, pelo item não resolvido com motivo e pelo `prompt_eval_count`.
- **Reconstrução pós-incidente:** `traco.jsonl` mostra cada decisão do modelo por item.
- **Responsabilidade:** a pré-condição do Ollama é do João e está explícita. O plano não baixa nada sozinho.
- **Ponto que reprovaria numa auditoria real, fora do escopo deste plano:** o gabarito é pré-rótulo de LLM revisado por humano. Está declarado (02-01), mas toda métrica da Fase 4 herda essa limitação.

## 6. Final Release Bar

- **Antes de entregar:**
  - os 8 ACs passam, com os testes sem rede;
  - a varredura de vazamento fica limpa;
  - a fumaça tem 3 linhas e status "concluida";
  - não há `:latest`, `eval`, `exec`, `subprocess` nem `os.system`.
- **Riscos que permanecem:** o `qwen3:1.7b` pode não seguir o contrato de ferramentas (0 resolvidos). O plano registra isso em vez de mascarar, mas a Fase 4 pode ter de ajustar só a spec, nunca olhando o gabarito. Há também o baseline "sempre osc" de 77,5%.
- **Assinatura:** com as emendas, sim.

---

**Summary:** Applied 4 must-have + 5 strongly-recommended upgrades. Deferred 4 items.
**Plan status:** Updated and ready for APPLY. A Task 3 depende do Ollama do Windows com `qwen3:1.7b`.

---
*Audit performed by PAUL Enterprise Audit Workflow*
*Audit template version: 1.0*
