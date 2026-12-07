# Enterprise Plan Audit Report

**Plan:** .paul/phases/01-fundacao/01-03-PLAN.md
**Audited:** 2026-12-03
**Verdict:** Conditionally acceptable → aceitável após as melhorias aplicadas

---

## 1. Executive Verdict

**Conditionally acceptable.** O desenho está certo: há papéis de login sem superusuário, a publicação é gated por `workflow_run` e o ruleset não tem bypass. Duas falhas, porém, quebrariam o plano na prática:

1. **Segredos ilegíveis.** O Compose sem swarm monta o segredo por bind e mantém dono e modo do host. Um arquivo 0600 do operador fica ilegível para o uid 10001 da API, e o `docker compose up` falha.
2. **Gate de publicação contornável por fork.** O filtro `branches: [main]` do `workflow_run` compara só o nome do branch. Um fork com branch `main` casa com ele, e só a checagem de evento segura isso hoje. Falta amarrar o repositório de origem.

Com as correções, eu aprovaria.

## 2. What Is Solid

- **Superusuário fora da aplicação.** Fecha o risco residual registrado na auditoria do 01-02.
- **O `smoke.sh` é o mesmo no CI e local.** Ele prova o privilégio por SQLSTATE, não só o "sobe".
- **"Deploy" sem host definido virou publicação de imagem pelo SHA testado.** É honesto quanto ao estado (hospedagem a definir) e não inventa infraestrutura.
- **Ruleset sem bypass, com o `compose` como check obrigatório.** Fecha o buraco visto no PR #11 (merge antes do check).
- **Contêineres read-only, sem capabilities e não root.**

## 3. Enterprise Gaps Identified

1. Permissão dos segredos com bind mount (falha de subida).
2. `workflow_run` de fork com branch `main`.
3. Check obrigatório só por nome: outro app (ou um status manual via API) poderia satisfazê-lo.
4. Sem bypass e sem procedimento, uma falha externa no CI (Docker Hub, runner) trava a main para todos.
5. `read_only: true` quebra o cache do Next (`.next/cache`) e a escrita de `.pyc`.
6. `docker compose up --wait` com serviço one-shot: algumas versões tratam o exit 0 como falha.
7. A prova de "push direto recusado" tentava empurrar commit para a main. Se a proteção falhar, o commit fica na main.
8. Segredos efêmeros do CI podiam aparecer em log.
9. `01-papeis.sh` só roda em volume novo, e a troca de senha não estava documentada.
10. Sem atestação de proveniência (SLSA) das imagens.
11. Sem backup do volume do banco.

## 4. Upgrades Applied to Plan

### Must-Have (Release-Blocking)

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | Segredos ilegíveis no contêiner | AC-2; Task 1 | Pasta 0700 e arquivos 0644, com o porquê no README |
| 2 | Fork aciona a publicação | AC-3; Task 2 | `head_repository.full_name == github.repository` no `if` |

### Strongly Recommended

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | Check amarrado só por nome | AC-5 | `integration_id` 15368 (GitHub Actions) |
| 2 | Lockout sem procedimento | AC-5; README | Procedimento de emergência documentado |
| 3 | `read_only` × caches | AC-2; Task 1 | `PYTHONDONTWRITEBYTECODE`; tmpfs em `.next/cache` |
| 4 | `--wait` com one-shot | Task 1 | Conferir e usar `run --rm migrar` como alternativa registrada |
| 5 | Prova empurrando commit na main | AC-5 | Prova por `rules/branches/main` + merge recusado |
| 6 | Segredos em log | Task 2 | `::add-mask::` antes do uso |
| 7 | initdb só em volume novo | Task 1 | Documentado; troca de senha por `ALTER ROLE` |

### Deferred (Can Safely Defer)

| # | Finding | Rationale for Deferral |
|---|---------|----------------------|
| 1 | Atestação de proveniência das imagens | Sem consumidor das imagens até haver host. Entra com o passo de host |
| 2 | Backup do volume | Não há dado real até a Fase 2. Planejar com a primeira carga |

## 5. Audit & Compliance Readiness

- **Evidência**: o smoke falha por SQLSTATE e `rolsuper`, e 2 quebras deliberadas provam isso. O ruleset é conferido por API.
- **Rastreabilidade**: cada imagem leva a tag do SHA testado e os labels OCI (source, revision).
- **Responsabilidade**: o migrador é dono do schema, a API só lê pela view, e a carga só faz DML. Nenhum login é superusuário.
- **Risco aceito**: o ruleset não exige aprovação humana (decisão do plano). A revisão da turma segue por convenção.

## 6. Final Release Bar

- AC-1 a AC-6 verdes, o job `compose` verde no PR, o ruleset ativo e conferido, e o `publicar.yml` executado após o merge.
- Assinaria com as correções aplicadas.

---

**Summary:** Applied 2 must-have + 7 strongly-recommended upgrades. Deferred 2 items.
**Plan status:** Updated and ready for APPLY

---
*Audit performed by PAUL Enterprise Audit Workflow*
*Audit template version: 1.0*
