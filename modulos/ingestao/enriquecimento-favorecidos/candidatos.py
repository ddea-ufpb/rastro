"""Busca determinística de favorecidos parecidos, no mesmo município e com raiz de CNPJ diferente.

É a ferramenta `buscar_semelhante` do agente (Fase 3) e a fonte dos candidatos da planilha do gabarito:
quem rotula e o modelo veem os mesmos candidatos. Raiz de CNPJ igual é a mesma pessoa jurídica (regra,
não decisão), por isso fica fora. Município diferente nunca é candidato (REQ-36 e ADR-0001 do T1).
"""
import json
import re
import unicodedata
from pathlib import Path

CORPUS = Path(__file__).resolve().parent.parent / 'coleta-favorecidos' / 'corpus.jsonl'
STOPWORDS = {'DE', 'DA', 'DO', 'DAS', 'DOS', 'E', 'PB'}


def carregar_corpus(caminho=CORPUS):
    with open(caminho, encoding='utf-8') as f:
        return [json.loads(l) for l in f]


def tokens(nome: str) -> frozenset:
    sem_acento = unicodedata.normalize('NFKD', nome).encode('ascii', 'ignore').decode().upper()
    return frozenset(t for t in re.split(r'[^A-Z0-9]+', sem_acento) if t and t not in STOPWORDS)


def similaridade(a: frozenset, b: frozenset) -> float:
    return round(len(a & b) / len(a | b), 3) if a | b else 0.0


def buscar_semelhante(item, corpus, k=5):
    """Até k candidatos {cnpj, razao_social, natureza, similaridade}, do mais parecido ao menos; desempate por CNPJ."""
    c = item['campos']
    if not c['municipio_nome']:
        return []
    alvo = tokens(c['razao_social'])
    achados = []
    for outro in corpus:
        o = outro['campos']
        if o['municipio_nome'] != c['municipio_nome'] or o['cnpj_raiz'] == c['cnpj_raiz']:
            continue
        s = similaridade(alvo, tokens(o['razao_social']))
        if s > 0:
            achados.append({'cnpj': o['cnpj'], 'razao_social': o['razao_social'], 'natureza': o['natureza'], 'similaridade': s})
    achados.sort(key=lambda a: (-a['similaridade'], a['cnpj']))
    return achados[:k]
