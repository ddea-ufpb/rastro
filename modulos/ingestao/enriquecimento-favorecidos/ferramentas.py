"""Ferramentas do enriquecedor: contrato (schema), normalização de argumentos e execução por lista branca.

Trabalho 2, Etapa 2. O schema é o mesmo nas duas specs; mudam só as descriptions, o prompt de sistema e o
arquivo de referência, que o modelo só vê chamando consultar_naturezas. Nenhum argumento do modelo é
executado: cada ferramenta é uma função Python escolhida pelo nome num dict.
"""
import json
import re
import unicodedata
from pathlib import Path

from candidatos import buscar_semelhante as candidatos_de
from regras_natureza import CATEGORIAS

AQUI = Path(__file__).resolve().parent
CONFIANCAS = ('alta', 'media', 'baixa')
K = 5
NULOS = {'', 'null', 'none', 'nenhum', 'nenhuma'}
ENUMS = {'natureza_rastro', 'confianca'}
CNPJS = {'cnpj', 'mesma_entidade_que'}

SCHEMA = {
    'consultar_naturezas': {'type': 'object', 'properties': {}, 'required': []},
    'buscar_semelhante': {
        'type': 'object',
        'properties': {'cnpj': {'type': 'string', 'description': 'CNPJ da entidade, 14 dígitos'}},
        'required': ['cnpj'],
    },
    'registrar': {
        'type': 'object',
        'properties': {
            'natureza_rastro': {'type': 'string', 'enum': list(CATEGORIAS)},
            'confianca': {'type': 'string', 'enum': list(CONFIANCAS)},
            'mesma_entidade_que': {'type': 'string', 'description': 'CNPJ de um candidato de buscar_semelhante, ou vazio'},
            'justificativa': {'type': 'string', 'description': 'Motivo da decisão, em uma frase'},
        },
        'required': ['natureza_rastro', 'confianca'],
    },
}


class ErroFerramenta(Exception):
    """Erro que volta ao modelo como resultado da ferramenta; o item continua."""


def carregar_spec(nome):
    return json.loads((AQUI / 'specs' / f'{nome}.json').read_text(encoding='utf-8'))


def tools(spec):
    """Lista de ferramentas no formato do /api/chat do Ollama."""
    return [{'type': 'function', 'function': {'name': nome, 'description': spec['descricoes'][nome], 'parameters': params}}
            for nome, params in SCHEMA.items()]


def sem_acento(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()


def normalizar(bruto):
    """Argumentos do modelo (dict ou string JSON) → dict com enums em minúsculas, CNPJ só com dígitos e nulos em None."""
    if bruto is None:
        bruto = {}
    if isinstance(bruto, str):
        try:
            bruto = json.loads(bruto) if bruto.strip() else {}
        except ValueError:
            raise ErroFerramenta('argumentos não são JSON válido')
    if not isinstance(bruto, dict):
        raise ErroFerramenta('argumentos têm que ser um objeto JSON')
    args = {}
    for k, v in bruto.items():
        if isinstance(v, str):
            v = v.strip()
            if v.lower() in NULOS:
                v = None
        if k in ENUMS and isinstance(v, str):
            v = re.sub(r'\s+', '_', sem_acento(v).lower())
        if k in CNPJS and v is not None:
            v = str(v).zfill(14) if isinstance(v, int) else re.sub(r'\D', '', str(v))
        args[k] = v
    return args


def contexto(spec, item, corpus, indice):
    """Estado de um item. Os candidatos que validam mesma_entidade_que são calculados uma vez, aqui (audit 03-01)."""
    return {'spec': spec, 'item': item, 'corpus': corpus, 'indice': indice,
            'candidatos': {c['cnpj'] for c in candidatos_de(item, corpus, K)}}


def consultar_naturezas(ctx, args):
    return (AQUI / ctx['spec']['referencia']).read_text(encoding='utf-8')


def buscar_semelhante(ctx, args):
    cnpj = args.get('cnpj')
    if not cnpj or len(cnpj) != 14:
        raise ErroFerramenta('cnpj tem que ter 14 dígitos')
    if cnpj not in ctx['indice']:
        raise ErroFerramenta(f'cnpj {cnpj} não está no corpus')
    return candidatos_de(ctx['indice'][cnpj], ctx['corpus'], K)


def registrar(ctx, args):
    cat, conf, mesma = args.get('natureza_rastro'), args.get('confianca'), args.get('mesma_entidade_que')
    if cat not in CATEGORIAS:
        raise ErroFerramenta(f'natureza_rastro "{cat}" não é uma de: {", ".join(CATEGORIAS)}')
    if conf not in CONFIANCAS:
        raise ErroFerramenta(f'confianca "{conf}" não é uma de: {", ".join(CONFIANCAS)}')
    if mesma is not None and mesma not in ctx['candidatos']:
        validos = ', '.join(sorted(ctx['candidatos'])) or 'nenhum (deixe vazio)'
        raise ErroFerramenta(f'mesma_entidade_que {mesma} não é candidato desta entidade; válidos: {validos}')
    just = args.get('justificativa')
    return {'natureza_rastro': cat, 'confianca': conf, 'mesma_entidade_que': mesma,
            'justificativa': str(just) if just is not None else None}


# Lista branca: só estes nomes executam alguma coisa.
FERRAMENTAS = {'consultar_naturezas': consultar_naturezas, 'buscar_semelhante': buscar_semelhante, 'registrar': registrar}


def executar(nome, args, ctx):
    """Resultado da ferramenta `nome` com argumentos já normalizados; ErroFerramenta se o nome está fora da lista."""
    if nome not in FERRAMENTAS:
        raise ErroFerramenta(f'ferramenta "{nome}" não existe; use uma de: {", ".join(FERRAMENTAS)}')
    return FERRAMENTAS[nome](ctx, args)
