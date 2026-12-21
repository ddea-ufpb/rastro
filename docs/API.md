# API do Rastro (v0.1)

A API devolve, em JSON, as emendas parlamentares federais destinadas aos 223 municípios da Paraíba.
É a mesma API que as telas usam. Ela é pública e só lê dados, com uma exceção: as assinaturas de
aviso, que são anônimas.

| | Local (Compose) | Público (Render) |
|---|---|---|
| Base | `http://127.0.0.1:8000/api/v1` | `https://rastro-api.onrender.com/api/v1` |
| Documentação interativa | <http://127.0.0.1:8000/docs> (Swagger) · `/redoc` | `/docs` · `/redoc` |
| Contrato | [`contratos/openapi.json`](../contratos/openapi.json) (OpenAPI 3.1) | `/openapi.json` |

O contrato versionado no repositório é a referência. O CI falha quando o código e o
`contratos/openapi.json` divergem (`app/tests/test_contrato.py`), e o Schemathesis gera requisições
para cada rota a partir dele. Depois de mudar uma rota, regenere o contrato com
`uv run python -m rastro_app.contrato`.

Os exemplos abaixo usam os dados reais de 18/12/2026. Os de saúde, mudanças e avisos são ilustrativos. Listas longas aparecem cortadas (`…`).

## Convenções

**Dinheiro.** Valores em reais vêm como texto decimal com duas casas: `"448500.00"`. Nunca como
número, para não perder centavos em ponto flutuante. No banco ficam em centavos (`bigint`). A
exceção está em [O que mudou](#o-que-mudou): ali `antes` e `depois` de uma mudança de valor vêm em
centavos.

**Datas.** Datas no formato `AAAA-MM-DD`, instantes em ISO 8601 UTC (`2026-12-21T01:18:43Z`) e meses
de pagamento como `AAAA-MM`.

**Identificadores.**
- Município: código IBGE de 7 dígitos começando por `25` (`2507507` é João Pessoa).
- Emenda: os 12 dígitos do código oficial (`202641410005`). Emendas que a CGU publica sem código
  recebem um identificador `SI-AAAA-xxxxxxxx`, estável entre lotes. Nesse caso, `codigo_oficial` vale
  `false`.

**Versão dos dados (lote).** Cada atualização diária que muda alguma coisa publica um lote novo.
Toda resposta vem do lote vigente. As listas paginadas devolvem `versao` e aceitam `?versao=N` para
continuar a paginação no mesmo lote. Se esse lote já saiu do ar, a API responde `303` para a mesma
URL sem `versao`, e quem consulta volta ao lote vigente.

**Erros.** O corpo de erro é `{"detail": "mensagem em português"}`. Erros de validação (`422`) usam
o formato padrão do FastAPI, com `detail` como lista.

| Código | Quando |
|---|---|
| `400` | Corpo JSON inválido (assinaturas) |
| `404` | Município, emenda, termo, lote ou assinatura inexistente |
| `422` | Parâmetro fora do formato, por exemplo código IBGE errado, `q` com menos de 2 letras ou ano fora de 2014–2100 |
| `503` | O banco ainda não tem nenhum lote publicado |

**Sem autenticação.** As rotas de consulta não pedem chave. As de assinatura usam a chave que a
própria assinatura devolve (cabeçalho `Chave-Assinatura`). A chave nunca vai na URL.

### Vocabulário

**`estado`: fase do dinheiro**, calculada a cada leitura a partir dos valores do lote (regra N-02):

| Código | O que a tela diz |
|---|---|
| `paga` | Todo o dinheiro reservado foi pago |
| `paga_em_parte` | Uma parte do dinheiro já foi paga |
| `liquidada` | A entrega foi conferida, falta pagar |
| `empenhada` | Dinheiro reservado, ainda sem pagamento |
| `cancelada` | A reserva foi cancelada e nada foi pago |
| `sem_execucao` | Ainda não há dinheiro reservado |

A tradução e a explicação de cada estado vêm de [`/termos`](#termos), em tabela versionada e com
fonte. Não ficam escondidas no código.

**`abrangencia`:**
- `municipal`: a emenda tem um município de destino.
- `estadual`: a emenda é para o estado todo.
- `multiplo`: a emenda é para várias cidades.

As duas últimas não entram nas contas do município e aparecem em
[`/emendas-sem-municipio`](#emendas-sem-um-município-único).

**`autor_tipo`:** `individual`, `bancada`, `comissao`, `relator` ou `nao_informado`.

**`categoria` do favorecido.** Só pessoas jurídicas e unidades gestoras aparecem com nome:
- `prefeitura_ou_fundo_municipal`
- `governo_estadual`
- `orgao_federal`
- `intermediario_financeiro`: banco público que repassa o dinheiro. O destino final não aparece nos
  dados.
- `entidade_sem_fins_lucrativos`
- `empresa`
- `outro`

Pagamentos a `pessoa_fisica` e a `empresario_individual` vêm só somados, sem nome nem documento.

**Valores de uma emenda** (`valores` no detalhe):

| Campo | Significado |
|---|---|
| `empenhado` | Reservado no ano da emenda |
| `liquidado` | Conferido para pagar |
| `pago` | Pago no próprio ano da emenda |
| `rap_inscrito`, `rap_cancelado`, `rap_pago` | Restos a pagar: o que passou para os anos seguintes, o que foi cancelado e o que foi pago depois |
| `valor_final` | Reservado, descontados os cancelamentos (`empenhado − rap_cancelado`) |
| `valor_pago_total` | Tudo o que foi pago (`pago + rap_pago`) |

---

## Rotas

| Método e caminho | Para quê | Tela |
|---|---|---|
| `GET /saude` | Teste de vida e versão implantada | — |
| `GET /municipios` | Buscar ou listar municípios | Início, Municípios |
| `GET /municipios/{codigo_ibge}` | Resumo do município | Município |
| `GET /municipios/{codigo_ibge}/emendas` | Lista paginada e filtrada | Emendas do município |
| `GET /emendas-sem-municipio` | Emendas estaduais ou de várias cidades | Sem município |
| `GET /emendas?codigo=` | Achar uma emenda pelo código | Início (busca por código) |
| `GET /emendas/{id_emenda}` | Detalhe, favorecidos e origem | Emenda |
| `GET /emendas/{id_emenda}/citacao` | Texto pronto para citar | Citar |
| `GET /termos` · `GET /termos/{slug}` | Glossário versionado | Termos |
| `GET /mudancas` | O que mudou no último lote | O que mudou |
| `GET /dados/versao-ativa` · `GET /dados/verificacoes` | Origem e frescor dos dados | Origem dos dados |
| `POST /assinaturas` · `GET /assinaturas/avisos` · `DELETE /assinaturas` | Avisos por município | Avisos |

### Saúde

`GET /saude` não consulta o banco. `versao` é o commit da imagem (`RASTRO_VERSAO`). O deploy espera
essa versão antes de dar a implantação por concluída.

```json
{"status": "ok", "versao": "3f2c1a9"}
```

### Municípios

`GET /municipios?q=joao&limite=3`

| Parâmetro | Regra |
|---|---|
| `q` | Opcional, de 2 a 60 caracteres. Ignora acentos e maiúsculas. Os nomes que começam com `q` vêm primeiro. |
| `limite` | De 1 a 223. O padrão é 223. |

Sem `q`, devolve os 223 municípios em ordem alfabética.

```json
{"itens": [
  {"codigo_ibge": "2507507", "nome": "João Pessoa", "uf": "PB"},
  {"codigo_ibge": "2514008", "nome": "São João do Cariri", "uf": "PB"}
]}
```

### Resumo do município

`GET /municipios/2507507?ano=2026`. O parâmetro `ano` é opcional e restringe todos os blocos a
emendas desse ano.

```json
{
  "codigo_ibge": "2507507", "nome": "João Pessoa", "uf": "PB", "versao": 2, "ano": null,
  "anos_disponiveis": [2026, 2025, "…"],
  "manchete": "Desde 2014, 263 emendas tiveram João Pessoa como destino: R$ 192.706.767,94 reservados, R$ 140.175.058,86 já pagos.",
  "destinadas": {"quantidade": 263, "valor_final": "192706767.94", "valor_pago_total": "140175058.86"},
  "por_estado": [{"estado": "paga", "quantidade": 206}, {"estado": "paga_em_parte", "quantidade": 34}, "…"],
  "areas": [{"funcao": "Saúde", "quantidade": 196, "valor_final": "95636063.28"}, "…"],
  "funcoes_disponiveis": [{"funcao": "Agricultura", "quantidade": 3, "valor_final": "3400000.00"}, "…"],
  "principais_favorecidos": [
    {"nome": "BANCO DO BRASIL SA", "categoria": "intermediario_financeiro",
     "favorecido_codigo": "00000000000191", "valor_recebido": "29111476.00", "pagamentos": 100}, "…"],
  "sem_municipio_unico": 1380
}
```

- **`destinadas`:** só as emendas com este município como destino. Na v0.1 não existe o bloco
  "recebido", que somaria os pagamentos a favorecidos da cidade vindos de emendas de outro destino.
- **`areas`:** as cinco áreas com mais dinheiro reservado, mais uma linha "Outras áreas".
  `funcoes_disponiveis` traz todas as áreas em ordem alfabética, para o filtro da lista.
- **`principais_favorecidos`:** os cinco que mais receberam. Pessoas físicas e empresários
  individuais entram somados numa linha sem nome.
- **`sem_municipio_unico`:** quantas emendas da Paraíba são estaduais ou de várias cidades.

Responde `404` para município fora da Paraíba e `422` para código mal formado.

### Emendas do município

`GET /municipios/2507507/emendas?funcao=Saúde&ano=2026&estado=paga&pagina=1`

| Parâmetro | Regra |
|---|---|
| `funcao` | Nome da área, como vem em `funcoes_disponiveis` |
| `ano` | De 2014 a 2100 |
| `estado` | Um dos códigos de `estado` |
| `pagina` | A partir de 1, com 50 itens por página |
| `versao` | Lote da primeira página. Veja [Versão dos dados](#convenções). |

```json
{
  "versao": 2, "pagina": 1, "por_pagina": 50, "total": 1,
  "itens": [{
    "id_emenda": "202642700001", "codigo_oficial": true, "ano": 2026,
    "autor_nome": "EFRAIM FILHO", "autor_tipo": "individual", "funcao": "Saúde",
    "abrangencia": "municipal", "municipio_codigo_ibge": "2507507",
    "localidade": "JOÃO PESSOA - PB", "estado": "paga",
    "valor_final": "300000.00", "valor_pago_total": "300000.00"
  }]
}
```

A ordem é do ano mais recente para o mais antigo e, dentro do ano, do maior valor reservado para o
menor.

### Emendas sem um município único

`GET /emendas-sem-municipio?abrangencia=multiplo` aceita os mesmos filtros da lista do município e
mais `abrangencia`, que pode ser `estadual` ou `multiplo`. Sem esse filtro, devolve as duas. A
resposta tem o mesmo formato da lista do município, com `municipio_codigo_ibge` nulo.

### Achar pelo código

`GET /emendas?codigo=202641410005` devolve `{"itens": [...]}` com zero ou um item no formato da
lista. A tela inicial usa essa rota quando alguém cola um código na busca.

### Detalhe da emenda

`GET /emendas/202641410005` (ou `/emendas/SI-2024-1a2b3c4d`)

```json
{
  "id_emenda": "202641410005", "codigo_oficial": true, "ano": 2026,
  "autor_nome": "DANIELLA RIBEIRO", "autor_tipo": "individual", "autor_codigo": "4141",
  "tipo_emenda": "individual_finalidade_definida",
  "funcao": "Saúde", "subfuncao": "Assistência hospitalar e ambulatorial",
  "acao": "ESTRUTURACAO DE UNIDADES DE ATENCAO ESPECIALIZADA EM SAUDE",
  "abrangencia": "municipal", "municipio_codigo_ibge": "2507507", "municipio_nome": "João Pessoa",
  "localidade": "JOÃO PESSOA - PB",
  "estado": "paga_em_parte", "valor_final": "500000.00", "valor_pago_total": "448500.00",
  "resposta": "R$ 448.500,00 desta emenda já foram pagos a INSTITUTO SAO JOSE, em nov/2026. Faltam R$ 51.500,00.",
  "fase": {
    "estado": "paga_em_parte", "traducao": "Uma parte do dinheiro já foi paga",
    "explicacao": "O governo federal pagou parte do valor reservado. O resto continua reservado ou foi cancelado.",
    "termo_slug": "paga-em-parte"
  },
  "valores": {
    "empenhado": "500000.00", "liquidado": "448500.00", "pago": "448500.00",
    "rap_inscrito": "0.00", "rap_cancelado": "0.00", "rap_pago": "0.00",
    "valor_final": "500000.00", "valor_pago_total": "448500.00"
  },
  "favorecidos": [{
    "favorecido_codigo": "08667206000181", "nome": "INSTITUTO SAO JOSE",
    "categoria": "entidade_sem_fins_lucrativos", "uf": "PB", "municipio": "JOÃO PESSOA",
    "valor_recebido": "448500.00", "pagamentos": 1,
    "primeiro_mes": "2026-11", "ultimo_mes": "2026-11"
  }],
  "nao_identificados": [],
  "origem": {
    "fonte": "Portal da Transparência (CGU)", "arquivo": "EmendasParlamentares.csv",
    "linha": 90559, "lote": 2, "data_referencia": "2026-12-18",
    "extraido_em": "2026-12-21T01:18:43.296915Z",
    "url_fonte": "https://portaldatransparencia.gov.br/emendas/detalhe?codigoEmenda=202641410005"
  },
  "aviso": "Pago quer dizer que o dinheiro saiu do governo federal. Não diz nada sobre o que foi comprado ou contratado com ele: para isso, confira no Portal da Transparência e no município."
}
```

- **`resposta`:** a frase que responde "para onde foi o dinheiro", montada só com os dados (REQ-64 e
  REQ-70). Ela nunca afirma obra, entrega ou conclusão. Um teste barra as expressões proibidas da
  regra N-04.
- **`favorecidos`:** um item por favorecido, somando todos os pagamentos a ele, do maior para o
  menor. `nao_identificados` traz as somas de pessoas físicas e empresários individuais.
- **`origem`:** aponta o arquivo, a linha e o lote de onde o dado veio. `url_fonte` abre a emenda no
  Portal da Transparência. Para emendas `SI-`, aponta para o arquivo de download.

Responde `404` se a emenda não está no lote vigente e `422` se o identificador está mal formado.

### Citação

`GET /emendas/202641410005/citacao`

```json
{
  "id_emenda": "202641410005",
  "texto": "Emenda 202641410005 (2026), de DANIELLA RIBEIRO, para JOÃO PESSOA - PB: R$ 500.000,00 reservados (descontados cancelamentos) e R$ 448.500,00 pagos até agora, segundo dados do Portal da Transparência de 18/12/2026, consultados via Rastro. https://rastro-web.onrender.com/emendas/202641410005",
  "url_permanente": "https://rastro-web.onrender.com/emendas/202641410005",
  "url_fonte": "https://portaldatransparencia.gov.br/emendas/detalhe?codigoEmenda=202641410005",
  "dados_de": "Dados publicados pela fonte em 18/12/2026"
}
```

`url_permanente` usa `RASTRO_URL_PUBLICA`, o endereço da web. Sem essa variável, usa o endereço da
própria API.

### Termos

`GET /termos` devolve a versão vigente do glossário, com quem fez e quem aprovou. `GET /termos/{slug}`
devolve um termo; slugs: `paga`, `paga-em-parte`, `liquidada`, `empenhada`, `cancelada`,
`sem-execucao`, `empenhado`, `liquidado`, `pago` e `restos-a-pagar`.

```json
{
  "versao": 1, "publicada_em": "2026-12-21T00:02:40Z",
  "responsavel": "professor com agente (suprido; N-03 previa João Vitor)", "aprovada_por": "professor",
  "nota": "Primeira versão: seis estados da N-02 e quatro valores.",
  "itens": [{
    "slug": "paga", "estado": "paga", "termo_oficial": "Paga",
    "traducao": "Todo o dinheiro reservado foi pago",
    "explicacao": "O governo federal pagou todo o valor que tinha reservado para esta emenda. …",
    "fonte_titulo": "Glossário de Termos Orçamentários do Congresso Nacional: Pagamento",
    "fonte_url": "https://www.congressonacional.leg.br/…/termo/pagamento"
  }, "…"]
}
```

Os termos de valor (`empenhado`, `pago`…) têm `estado` nulo.

### O que mudou

`GET /mudancas?lote=2&municipio=2507507`. Os dois parâmetros são opcionais. Sem `lote`, compara o
lote vigente com o anterior.

```json
{
  "lote_id": 2, "lote_anterior_id": 1, "data_referencia": "2026-12-18",
  "itens": [
    {"id_emenda": "202641410005", "ano": 2026, "municipio_antes": "2507507", "municipio_depois": "2507507",
     "tipo": "estado", "campo": "estado", "antes": "empenhada", "depois": "paga_em_parte"},
    {"id_emenda": "202641410005", "ano": 2026, "municipio_antes": "2507507", "municipio_depois": "2507507",
     "tipo": "valor", "campo": "pago", "antes": "0", "depois": "44850000"}
  ]
}
```

| `tipo` | `campo` | `antes` / `depois` |
|---|---|---|
| `nova` | `emenda` | `null` / estado |
| `removida` | `emenda` | estado / `null` |
| `estado` | `estado` | código do estado |
| `local` | `local` | código IBGE e localidade |
| `valor` | `empenhado`, `liquidado`, `pago`, `rap_inscrito`, `rap_cancelado` ou `rap_pago` | **centavos**, como texto de inteiro |

O primeiro lote não tem anterior. Nele, `lote_anterior_id` é nulo e todas as emendas vêm como
`nova`. Responde `404` para lote inexistente e `503` sem dados.

### Origem dos dados

`GET /dados/versao-ativa`

```json
{"lote": 2, "data_referencia": "2026-12-18", "publicado_em": "2026-12-21T01:18:46Z",
 "emendas": 2800, "ultima_verificacao": "2026-12-21T01:18:37Z", "ultimo_resultado": "nova_versao"}
```

`GET /dados/verificacoes?limite=10` lista as últimas verificações diárias da fonte (no máximo 50),
com o `resultado` de cada uma:
- `nova_versao`: publicou um lote.
- `sem_mudanca`: a fonte não mudou.
- `falhou`: o arquivo foi recusado ou o download falhou. O campo `motivo` diz por quê, e o lote anterior continua no ar.
- `ocupado`: outra carga já estava rodando.

```json
{"itens": [{"iniciada_em": "2026-12-21T01:18:37Z", "resultado": "nova_versao", "motivo": null, "lote_id": 2}]}
```

### Avisos (assinaturas)

A assinatura é anônima. Quem assina recebe uma chave e guarda essa chave. Cada leitura do painel
compara os lotes publicados depois da assinatura e grava como aviso as mudanças nas emendas do
município. Cada mudança vira aviso uma vez só por assinante: o campo `novo` marca o que apareceu
nesta leitura. O Rastro não envia e-mail nem mensagem: quem assina consulta o painel.

**Criar:** `POST /assinaturas`

```json
{"municipio_codigo_ibge": "2507507", "limiar_reais": 100000}
```

`limiar_reais` é opcional, de 1 a 1.000.000.000. As mudanças de emenda nova, removida, de estado e de
local sempre geram aviso. As mudanças de valor só geram aviso quando a assinatura tem limiar e a
diferença chega a ele (regra S-03). Sem limiar, mudanças de valor não avisam. A resposta é `201`:

```json
{"chave": "jhmIgFrxjysTrV5b7tVcDA", "municipio_codigo_ibge": "2507507", "limiar_reais": 100000}
```

Erros: `400` para JSON inválido, `404` para município inexistente, `422` para formato errado e `503`
sem dados.

**Ler o painel:** `GET /assinaturas/avisos` com o cabeçalho `Chave-Assinatura: <chave>` (de 16 a 64
caracteres).

```json
{"municipio_codigo_ibge": "2507507", "limiar_reais": 100000, "criada_em": "2026-12-21T01:19:30Z",
 "avisos": [{"lote_id": 3, "id_emenda": "202641410005", "campo": "estado", "tipo": "estado",
             "antes": "paga_em_parte", "depois": "paga", "gerado_em": "2026-12-22T07:03:10Z", "novo": true}]}
```

**Cancelar:** `DELETE /assinaturas` com o mesmo cabeçalho. Responde `204` e encerra a
assinatura: a chave deixa de abrir o painel. A chave desconhecida ou já cancelada recebe `404`.

---

## Exemplos com curl

```bash
API=http://127.0.0.1:8000/api/v1

curl -s "$API/municipios?q=campina"
curl -s "$API/municipios/2504009" | jq '.manchete'
curl -s "$API/municipios/2507507/emendas?estado=empenhada&ano=2026" | jq '.total'
curl -s "$API/emendas/202641410005" | jq '.resposta, .favorecidos'

CHAVE=$(curl -s -X POST "$API/assinaturas" -H 'content-type: application/json' \
  -d '{"municipio_codigo_ibge":"2507507"}' | jq -r .chave)
curl -s "$API/assinaturas/avisos" -H "Chave-Assinatura: $CHAVE"
curl -s -X DELETE "$API/assinaturas" -H "Chave-Assinatura: $CHAVE" -o /dev/null -w '%{http_code}\n'
```

Os parâmetros com acento precisam ir codificados: `funcao=Sa%C3%BAde`. Com o curl, use
`--data-urlencode` junto de `-G`.

## Desempenho e limites

O baseline está em [`qualidade/README.md`](../qualidade/README.md): 20 usuários simultâneos durante
60 s geraram 889 requisições, com 0 erros e p95 de 11 ms, na stack local. Não há limite de
requisições por cliente na v0.1. No Render gratuito, o primeiro acesso depois de 15 minutos parado
leva cerca de 1 minuto, até a máquina acordar.

## Por dentro

As rotas ficam nos módulos e o `app/` só as junta:

| Rotas | Módulo | Arquivo |
|---|---|---|
| `/saude`, `/municipios*`, `/emendas*`, `/dados/*` | consulta | `modulos/consulta/src/rastro_consulta/api.py` |
| `/termos*`, `/mudancas` | nucleo | `modulos/nucleo/src/rastro_nucleo/api.py` |
| `/assinaturas*` | saida | `modulos/saida/src/rastro_saida/api.py` |

Nenhum módulo importa outro. Eles leem os dados uns dos outros só por views e funções SQL, como
descreve o [`CONTRATOS.md`](../CONTRATOS.md). A API conecta ao banco com o papel `rastro_api`, que
só lê, com uma exceção: pode gravar nas tabelas de assinatura.
