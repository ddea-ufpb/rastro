"""Sorteio do gabarito (40 entidades ambíguas) e consolidação da planilha rotulada à mão.

Trabalho 2, Etapa 2 (DINF00071). Nenhum modelo entra aqui.

Uso (desta pasta):
    python sortear.py               # gera rotular.csv (rótulos vazios) e gabarito.meta.json
    python sortear.py --consolidar  # valida o rotular.csv preenchido e gera gabarito.jsonl

O sorteio é estratificado e determinístico: semente fixa, população em ordem de chave.
"""
import csv
import hashlib
import io
import json
import random
import sys
from pathlib import Path

from candidatos import CORPUS, buscar_semelhante, carregar_corpus
from regras_natureza import CATEGORIAS, ambiguas

AQUI = Path(__file__).resolve().parent
PLANILHA = AQUI / 'rotular.csv'
META = AQUI / 'gabarito.meta.json'
GABARITO = AQUI / 'gabarito.jsonl'

SEMENTE = 20261127
TAMANHO = 40
COM_CANDIDATO = 15   # meta do estrato "com candidato"; se houver menos, entram todos
LIMIAR = 0.25        # similaridade mínima do melhor candidato para o estrato "com candidato"
K = 5
ROTULOS = ['natureza_rastro', 'mesma_entidade_que', 'nota']


def sortear(corpus):
    """Devolve (itens sorteados com candidatos, estatística dos estratos). Mesma entrada, mesma saída."""
    pop = sorted(ambiguas(corpus), key=lambda it: it['chave'])
    for it in pop:
        it['_candidatos'] = buscar_semelhante(it, corpus, K)
    com = [it for it in pop if it['_candidatos'] and it['_candidatos'][0]['similaridade'] >= LIMIAR]
    sem = [it for it in pop if it not in com]
    rnd = random.Random(SEMENTE)
    n_com = min(COM_CANDIDATO, len(com))
    escolhidos = [(it, 'com_candidato') for it in rnd.sample(com, n_com)]
    escolhidos += [(it, 'sem_candidato') for it in rnd.sample(sem, TAMANHO - n_com)]
    escolhidos.sort(key=lambda par: par[0]['chave'])
    estratos = {'populacao': {'com_candidato': len(com), 'sem_candidato': len(sem)},
                'amostra': {'com_candidato': n_com, 'sem_candidato': TAMANHO - n_com}}
    return escolhidos, estratos


def linha_planilha(n, it, estrato):
    c = it['campos']
    # sem estrato nem similaridade na planilha: a marca não deve puxar o rótulo (audit 02-01)
    linha = {'n': n, 'id': it['id'], 'chave': it['chave'], 'razao_social': c['razao_social'],
             'natureza_fonte': c['natureza'] or '', 'uf': c['uf'] or '', 'municipio_nome': c['municipio_nome'] or '',
             'quantidade_registros': c['quantidade_registros']}
    for i in range(K):
        cand = it['_candidatos'][i] if i < len(it['_candidatos']) else {}
        linha[f'cand{i + 1}_cnpj'] = cand.get('cnpj', '')
        linha[f'cand{i + 1}_nome'] = cand.get('razao_social', '')
        linha[f'cand{i + 1}_natureza'] = cand.get('natureza') or ''
    return linha | {r: '' for r in ROTULOS}


def sha256(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def gerar():
    if PLANILHA.exists():  # protege o trabalho manual: não sobrescreve planilha com rótulo
        for linha in ler_planilha():
            if any((linha.get(r) or '').strip() for r in ROTULOS):
                raise SystemExit(f'{PLANILHA.name} já tem rótulo preenchido; não sobrescrevo. Apague à mão se for mesmo refazer.')
    corpus = carregar_corpus()
    escolhidos, estratos = sortear(corpus)
    linhas = [linha_planilha(n, it, e) for n, (it, e) in enumerate(escolhidos, start=1)]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(linhas[0]), delimiter=';', lineterminator='\r\n')
    w.writeheader()
    w.writerows(linhas)
    PLANILHA.write_bytes(buf.getvalue().encode('utf-8-sig'))  # BOM: o Excel abre com acento certo
    meta = {
        'regra': f'{TAMANHO} entidades entre as que o parser não classifica (regras_natureza.py), em ordem de chave; '
                 f'random.Random({SEMENTE}).sample de até {COM_CANDIDATO} do estrato com_candidato '
                 f'(melhor candidato com similaridade >= {LIMIAR}) e o resto do estrato sem_candidato.',
        'semente': SEMENTE, 'limiar': LIMIAR, 'k_candidatos': K, 'estratos': estratos,
        'corpus': {'arquivo': '../coleta-favorecidos/corpus.jsonl', 'sha256': sha256(CORPUS),
                   'coletado_em': corpus[0]['coletado_em'], 'entidades': len(corpus)},
        'categorias': list(CATEGORIAS),
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(linhas)} itens: {estratos}')


def ler_planilha():
    dados = PLANILHA.read_bytes()
    try:
        texto = dados.decode('utf-8-sig')
    except UnicodeDecodeError:  # salva pelo Excel em ANSI
        texto = dados.decode('cp1252')
    # só o separador vem do Sniffer: ele devolve doublequote=False e quebraria aspas "" (padrão do Excel) nas notas
    sep = csv.Sniffer().sniff(texto.splitlines()[0], delimiters=';,').delimiter
    return list(csv.DictReader(io.StringIO(texto), delimiter=sep))


def consolidar():
    escolhidos, estratos = sortear(carregar_corpus())
    linhas = ler_planilha()
    if len(linhas) != len(escolhidos):
        raise SystemExit(f'a planilha tem {len(linhas)} linhas; o sorteio tem {len(escolhidos)}')
    por_n = {}
    for i, linha in enumerate(linhas, start=2):  # linha 1 é o cabeçalho
        try:
            por_n[int(str(linha['n']).strip())] = (i, linha)
        except (KeyError, ValueError):
            raise SystemExit(f'linha {i}: coluna n ausente ou não numérica')
    saida = []
    for n, (it, estrato) in enumerate(escolhidos, start=1):
        if n not in por_n:
            raise SystemExit(f'item n={n} não está na planilha')
        i, linha = por_n[n]
        if (linha.get('razao_social') or '').strip() != it['campos']['razao_social']:
            raise SystemExit(f'linha {i}: razao_social não bate com o item n={n} do sorteio')
        cat = (linha.get('natureza_rastro') or '').strip().lower()
        if cat not in CATEGORIAS:
            raise SystemExit(f'linha {i}: natureza_rastro "{cat}" não é uma de {", ".join(CATEGORIAS)}')
        marca = (linha.get('mesma_entidade_que') or '').strip()
        cnpj = None
        if marca:
            if not marca.isdigit() or not 1 <= int(marca) <= len(it['_candidatos']):
                raise SystemExit(f'linha {i}: mesma_entidade_que "{marca}" tem que ser vazio ou 1..{len(it["_candidatos"])}')
            cnpj = it['_candidatos'][int(marca) - 1]['cnpj']
        saida.append({'id': it['id'], 'chave': it['chave'], 'estrato': estrato, 'natureza_rastro': cat,
                      'mesma_entidade_que': cnpj, 'nota': (linha.get('nota') or '').strip() or None})
    with open(GABARITO, 'w', encoding='utf-8', newline='\n') as f:
        for g in saida:
            f.write(json.dumps(g, ensure_ascii=False) + '\n')
    meta = json.loads(META.read_text(encoding='utf-8'))
    meta['rotulado_por'] = 'pré-rótulo por Claude (Opus 5.5) em 2026-11-29, revisado linha a linha por João Rafael; ver ROTULAGEM.md'
    meta['contagem'] = {'por_categoria': {c: sum(g['natureza_rastro'] == c for g in saida) for c in CATEGORIAS},
                        'mesma_entidade_positivos': sum(g['mesma_entidade_que'] is not None for g in saida)}
    meta['gabarito_sha256'] = sha256(GABARITO)
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(f'{len(saida)} itens no gabarito; sha256 {meta["gabarito_sha256"]}; {meta["contagem"]}')


if __name__ == '__main__':
    consolidar() if '--consolidar' in sys.argv[1:] else gerar()
