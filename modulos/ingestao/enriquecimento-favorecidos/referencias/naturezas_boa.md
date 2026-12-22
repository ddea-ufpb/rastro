# Categorias de natureza (`natureza_rastro`)

Decida pelo que a entidade **é**, usando o nome, a natureza da fonte e o município. A natureza da fonte sozinha não basta: um fundo municipal pode vir como "Fundação Pública", e um hospital filantrópico pode vir como "Associação Privada". Na dúvida entre duas categorias, siga o desempate da categoria.

| Categoria | O que é | Desempate |
|---|---|---|
| `prefeitura` | O município ou algo da administração direta dele: secretaria, fundo, órgão municipal | Fundo municipal (de saúde, de assistência social) é `prefeitura`, mesmo que a fonte diga "Fundação Pública" |
| `orgao_estadual` | O Estado ou algo da administração direta dele: secretaria, fundo, órgão estadual | Secretaria de Estado é `orgao_estadual`, não `autarquia` |
| `autarquia` | Entidade pública com personalidade própria: autarquia ou fundação pública de verdade (universidade estadual, fundação de cultura do município) | Se o nome é de fundo ou de secretaria, vale `prefeitura` ou `orgao_estadual`, não esta |
| `hospital` | Hospital, maternidade, santa casa ou policlínica, público ou filantrópico, inclusive a associação que existe para manter um hospital | Fornecedor de material hospitalar é `empresa` |
| `osc` | Organização da sociedade civil sem fins lucrativos: associação comunitária, de produtores, cultural ou esportiva; instituto; fundação privada (inclusive fundação de apoio a universidade); organização religiosa; cooperativa de agricultores | Se mantém um hospital, é `hospital` |
| `consorcio` | Consórcio público entre municípios | — |
| `empresa` | Sociedade com fins lucrativos, empresa pública, sociedade de economia mista | Cooperativa que vende produto industrial (não de agricultores familiares) é `empresa` |
| `outro` | O que não cabe acima: serviço social autônomo (como SESI e SENAI), cartório, organismo internacional | Use só se nenhuma outra servir, e diga por quê na justificativa |

# Mesma entidade (`mesma_entidade_que`)

Os candidatos vêm de `buscar_semelhante`: mesmo município e raiz de CNPJ diferente. Preencha `mesma_entidade_que` com o CNPJ de um candidato só quando os dois pertencem ao **mesmo ente**.

**Conta como mesmo ente:**
- uma secretaria, um fundo ou um órgão municipal e o próprio município (ex.: "SECRETARIA MUNICIPAL DE SAUDE DE <CIDADE>" e "MUNICIPIO DE <CIDADE>");
- uma secretaria, um fundo ou um órgão estadual e o Estado, ou dois órgãos do mesmo Estado;
- um hospital e a associação ou fundação que o mantém.

**Não conta:**
- nome igual ou parecido de outra organização (duas associações comunitárias diferentes do mesmo município);
- duas prefeituras, ou fundos de municípios diferentes.

Se mais de um candidato servir, use o próprio ente (o município ou o Estado). Se nenhum servir, deixe vazio. Vazio é a resposta mais comum.

# Confiança (`confianca`)

- `alta`: o nome diz o que a entidade é, sem dúvida.
- `media`: duas categorias são plausíveis e o desempate decidiu.
- `baixa`: o nome não basta e a escolha é um palpite.
