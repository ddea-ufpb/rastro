# Enterprise Plan Audit Report

**Plan:** .paul/phases/01-fundacao/01-02-PLAN.md
**Audited:** 2026-12-03
**Verdict:** Conditionally acceptable → aceitável após as melhorias aplicadas

---

## 1. Executive Verdict

**Conditionally acceptable.** A direção está correta: as regras ficam no banco, e o contrato de leitura usa view e um papel só de leitura. Mas o plano tinha três falhas que derrubariam a promessa central de "lote publicado imutável e auditável":

1. Uma corrida de concorrência deixava emenda entrar num lote durante a publicação.
2. Um lote publicado podia ser apagado, apagando a trilha de auditoria.
3. O downgrade de um módulo apagaria papéis do cluster que os outros módulos vão usar.

Com as correções, eu aprovaria.

## 2. What Is Solid

- **Regras no PostgreSQL, testadas pelo SQLSTATE e não pela mensagem**: o teste não quebra se a mensagem mudar, e a regra não depende do código Python.
- **CHECKs condicionais com nome** (`publicado ⇔ publicado_em`, `falhou ⇔ motivo_falha`): o estado inválido não é representável.
- **Índice único parcial `WHERE status <> 'falhou'`**: dá idempotência sem impedir retentativa.
- **`lote_vigente` com `id = 1` e trigger de status**: um único vigente, e sempre publicado.
- **View + papel só de leitura**: o contrato do README ("ninguém sabe como o CSV é lido") passa a ser imposto por privilégio, não por convenção.
- **Escopo**: colunas de valor ficam para depois da pesquisa no arquivo real, então o plano não congela um schema especulativo.

## 3. Enterprise Gaps Identified

1. **Corrida de publicação.** O trigger de `emenda` lia o status do lote sem lock. Em READ COMMITTED, T1 insere emenda enquanto T2 publica o lote. Os dois passam e o lote "imutável" acaba com dado que entrou depois da publicação. A falha é silenciosa e é exatamente o risco de atribuição do projeto.
2. **DELETE de lote publicado.** A FK só bloqueia se houver emendas, e não havia trigger. Um lote publicado sem emendas, ou o histórico depois de uma limpeza manual, podia sumir. Isso perde a trilha de auditoria.
3. **TRUNCATE contorna triggers de linha.** Sem um trigger de instrução, `TRUNCATE ingestao.emenda` apaga um lote publicado sem nenhuma barreira.
4. **Papéis apagados no downgrade.** Papéis são do cluster. Quando nucleo, consulta e saida concederem algo a `rastro_leitura`, o downgrade de ingestao falha, ou apaga um papel que os outros usam.
5. **`search_path` das funções de trigger não fixado.** Isso permite sequestro por um objeto homônimo em outro schema.
6. **Privilégios de `rastro_carga` não testados.** O plano só testava `rastro_leitura`. Se a carga fosse dona das tabelas, poderia `DISABLE TRIGGER`.
7. **Leitura em várias consultas.** O teste de troca só cobria uma consulta por vez, cuja consistência é trivial. A consulta da Fase 4 vai fazer várias consultas por resposta e precisa de REPEATABLE READ. Nada provava isso.
8. **Downgrade pela CLI sem trava.** Um operador que erra o comando apaga o banco.
9. **Migração concorrente.** O Alembic não tem lock. No 01-03, dois contêineres migrando ao subir disputariam o mesmo banco.
10. **Imagem Ryuk do testcontainers sem fixação por digest.**
11. **Sem `lock_timeout`/`statement_timeout` nas migrações.**

## 4. Upgrades Applied to Plan

### Must-Have (Release-Blocking)

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | Corrida de publicação | Novo AC-4b; Task 2 (trigger com `FOR SHARE`); Task 3 (teste + quebra d) | Lock de linha no trigger; teste com duas conexões ordenadas |
| 2 | DELETE de lote publicado | AC-2; Task 2 | Trigger `BEFORE DELETE` recusa lote publicado |
| 3 | Papéis apagados no downgrade | AC-1; Task 2 | Papéis sobrevivem ao downgrade; o downgrade só revoga grants e apaga o schema |

### Strongly Recommended

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | TRUNCATE | AC-2; Task 2 | `BEFORE TRUNCATE` (de instrução) em `lote`, `lote_vigente` e `emenda`; `rastro_carga` sem TRUNCATE |
| 2 | `search_path` | Task 2; verification | `SET search_path = pg_catalog, ingestao` em toda função; sem SECURITY DEFINER |
| 3 | Privilégios de `rastro_carga` | AC-5; Task 2; Task 3 | Só DML, sem posse; testes de TRUNCATE, DISABLE TRIGGER e DROP |
| 4 | Leitura em várias consultas | AC-6; Task 3 | Leitor REPEATABLE READ com duas consultas por transação |
| 5 | Downgrade sem trava | AC-1; Task 1 | `--sim-apagar-dados` obrigatório na CLI |
| 6 | Migração concorrente | AC-1; Task 1 | `pg_advisory_xact_lock` no `env.py`; teste com duas threads |

### Deferred (Can Safely Defer)

| # | Finding | Rationale for Deferral |
|---|---------|----------------------|
| 1 | Imagem Ryuk sem digest | Só afeta o ambiente de teste e sai com o contêiner. Revisar junto com o Dependabot (01-03) |
| 2 | `lock_timeout`/`statement_timeout` nas migrações | Sem dado nem tráfego ainda. Entra quando o 01-03 rodar migração em ambiente com leitores |

## 5. Audit & Compliance Readiness

- **Evidência**: cada regra tem um teste negativo por SQLSTATE, e 4 quebras deliberadas provam que os testes pegam regressão. É evidência defensável.
- **Falhas silenciosas**: a corrida de publicação e o TRUNCATE eram as duas falhas silenciosas reais. As duas agora têm teste.
- **Reconstrução**: o lote publicado é imutável e não pode ser apagado, e toda emenda carrega proveniência. Dá para reconstruir o que foi exibido em qualquer data.
- **Responsabilidade**: a posse está no papel que migra, o DML no `rastro_carga` e a leitura no `rastro_leitura`. Ainda não há papéis com login (fica para o 01-03).

## 6. Final Release Bar

- **Antes de entregar**: AC-1 a AC-7 (com o AC-4b) verdes localmente e no CI, mais as 4 quebras deliberadas pegas.
- **Risco restante**: o superusuário ainda consegue tudo (`session_replication_role`, DROP). É aceitável porque nenhum processo da aplicação vai usar superusuário, e o 01-03 precisa garantir isso.
- **Sign-off**: assinaria com as correções aplicadas.

---

**Summary:** Applied 3 must-have + 6 strongly-recommended upgrades. Deferred 2 items.
**Plan status:** Updated and ready for APPLY

---
*Audit performed by PAUL Enterprise Audit Workflow*
*Audit template version: 1.0*
