# Enterprise Plan Audit Report

**Plan:** .paul/phases/02-ingestao-pb/02-01-PLAN.md
**Audited:** 2026-12-15
**Verdict:** conditionally acceptable (aceitável com as correções abaixo, já aplicadas ao plano)

---

## 1. Executive Verdict

Como estava, não aprovaria: o CI ficaria vermelho, um erro de digitação poderia travar a importação para sempre e um descarte nosso pareceria remoção feita pela fonte. Com as correções aplicadas, aprovo a execução.

## 2. What Is Solid

- **Carga, validação, publicação e troca numa transação:** o leitor não vê estado intermediário.
- **Leitura por nome de coluna:** a fonte ganhou uma coluna no meio em novembro; ler por posição trocaria valores em silêncio.
- **Regras no PostgreSQL, testadas por SQLSTATE:** um erro no importador não publica valor negativo nem município incoerente.
- **Código repetido recusa o lote:** não escolhe uma linha em silêncio.
- **Testes com `SET ROLE rastro_carga`:** provam que os privilégios mínimos bastam.

## 3. Enterprise Gaps Identified

Ver a seção 4. Conferido nesta auditoria no arquivo real de 14/12/2026: o CSV passa em modo estrito, não tem registro de várias linhas, e o maior campo tem 220 caracteres. A leitura planejada é viável.

## 4. Upgrades Applied to Plan

### Must-Have (Release-Blocking)

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | `implantacao/smoke.sh:30` exige a versão `0001`; a migração 0002 derrubaria o check obrigatório `compose` | files_modified, Task 1, boundaries, verification | Arquivo incluído; smoke do Compose na verificação |
| 2 | Descarte só agregado: no `nucleo`, uma emenda descartada por nós viraria "removida" pela fonte. Risco de atribuição, e o ZIP não é guardado | AC-3, AC-6, Task 1 | Tabela `emenda_descartada` por linha, com código, e view por lote |
| 3 | `--data-referencia` errada (ex.: 2062) é publicada, imutável, e bloqueia as importações seguintes | AC-5, Task 3 | Recusa data futura ou anterior à data interna do CSV |

### Strongly Recommended

| # | Finding | Plan Section Modified | Change Applied |
|---|---------|----------------------|----------------|
| 1 | Coluna de valor zerada na fonte passa pela contagem de linhas e faz tudo parecer não pago | AC-4, Task 3 | Recusa se a soma cair a zero; somas no JSON |
| 2 | Hash e leitura em aberturas diferentes: o sha256 pode não ser do conteúdo importado | Task 3 | Um só descritor |
| 3 | Conexão perdida no commit deixa o resultado ambíguo | Task 3 | Reler o status antes de decidir; lock na mesma conexão |
| 4 | Sem timeout; `tempo_esgotado` existia no schema sem uso | Task 3 | `lock_timeout`, `statement_timeout`, Ctrl+C |
| 5 | ZIP corrompido ou cifrado cairia em `erro_interno` | Task 2 | Exceções mapeadas para `formato_inesperado` |
| 6 | Nenhum teste de falha entre COPY e commit | AC-4 | Falha injetada em três pontos |
| 7 | Sem caminho para desfazer uma publicação ruim | Task 3 | SQL documentado e testado |
| 8 | `codigo_oficial` sem regra no banco | Task 1 | CHECK de 12 dígitos |
| 9 | Dono do módulo fora do fluxo | verification | Revisão pedida a João Rafael |

### Deferred (Can Safely Defer)

| # | Finding | Rationale for Deferral |
|---|---------|----------------------|
| 1 | Quedas sucessivas abaixo de 1% não são detectadas em conjunto | Lotes são guardados para sempre; a perda é reconstruível |
| 2 | Corrigido um bug do leitor, o mesmo ZIP não pode ser reprocessado | A CGU publica arquivo novo com frequência; o seguinte corrige |
| 3 | Uma chave `SI-` repetida trava o lote inteiro | Falha fechada; 0 casos na PB em 3 arquivos. Rever na Fase 6, junto dos códigos repetidos |

## 5. Audit & Compliance Readiness

- **Evidência:** sha256, data de referência, contagens e número da linha por registro. O ZIP não é guardado (I-06) e a CGU só publica o atual: a prova depende de o hash ser do conteúdo lido (correção 2).
- **Falha silenciosa:** todo descarte e toda recusa têm motivo gravado. Recusas antes de criar o lote aparecem só na saída do comando.
- **Dados pessoais:** este plano lê só o CSV de emendas, com nomes de autores parlamentares. Favorecidos ficam fora.
- **Responsável:** João Rafael.

## 6. Final Release Bar

- **Antes de mesclar:** AC-1 a AC-6 com teste, importação do ZIP real, quebras deliberadas e os três checks verdes.
- **Risco restante:** valores errados mas plausíveis na fonte não são detectados; o sistema reproduz a fonte e a cita.
- **Assinaria:** sim, com as correções aplicadas e verificadas.

---

**Summary:** Applied 3 must-have + 9 strongly-recommended upgrades. Deferred 3 items.
**Plan status:** Updated and ready for APPLY
