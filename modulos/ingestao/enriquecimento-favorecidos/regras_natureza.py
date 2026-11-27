"""O que o parser decide sozinho sobre a natureza do favorecido, e o que fica para o modelo.

Trabalho 2, Etapa 2. Regra do tutorial: se uma regra acerta sempre, escreva a regra.
A natureza jurídica da fonte resolve quase todo o corpus. Fica ambíguo o que esconde no nome
um hospital, um fundo ou uma secretaria (ex.: "FUNDO MUNICIPAL DE ASSISTENCIA SOCIAL" registrado
como Fundação Pública; um hospital filantrópico registrado como Associação Privada).
"""

CATEGORIAS = ('prefeitura', 'autarquia', 'hospital', 'osc', 'consorcio', 'empresa', 'orgao_estadual', 'outro')

# Natureza jurídica da fonte (texto exato do Portal) → categoria. Só o que não depende do nome.
PARSER = {
    'Município': 'prefeitura',
    'Fundo Público da Administração Direta Municipal': 'prefeitura',
    'Estado ou Distrito Federal': 'orgao_estadual',
    'Fundo Público da Administração Direta Estadual ou do Distrito Federal': 'orgao_estadual',
    'Autarquia Municipal': 'autarquia',
    'Autarquia Estadual ou do Distrito Federal': 'autarquia',
    'Consórcio Público de Direito Público (Associação Pública)': 'consorcio',
    'Sociedade Empresária Limitada': 'empresa',
    'Sociedade Anônima Aberta': 'empresa',
    'Sociedade Anônima Fechada': 'empresa',
    'Sociedade Simples Limitada': 'empresa',
    'Empresa Individual de Responsabilidade Limitada (de Natureza Empresária)': 'empresa',
    'Empresa Pública': 'empresa',
    'Sociedade de Economia Mista': 'empresa',
    'Estabelecimento, no Brasil, de Sociedade Estrangeira': 'empresa',
    'Serviço Notarial e Registral (Cartório)': 'outro',
    'Condomínio Edilício': 'outro',
}
assert set(PARSER.values()) <= set(CATEGORIAS)


def categoria_por_parser(natureza):
    """Categoria fixa da natureza, ou None quando é ambígua (inclusive nula ou nunca vista): vai para o modelo."""
    return PARSER.get(natureza)


def ambiguas(corpus):
    """Entidades do corpus cuja categoria o parser não decide."""
    return [it for it in corpus if categoria_por_parser(it['campos']['natureza']) is None]
