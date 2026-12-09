"""Medição de uma execução do enriquecedor contra o gabarito (as cinco medidas do §5.4 do tutorial do T2).

Trabalho 2, Etapa 2. Só lê arquivos: não importa nem chama o enriquecedor. O gabarito é conferido pelo
sha256 congelado em gabarito.meta.json antes de qualquer conta.

Uso (desta pasta):
    python medir.py execucoes/gabarito-boa     # grava execucoes/gabarito-boa/medidas.json

Medidas sobre os 40 itens do gabarito, juntados pela chave (o id do gabarito é rastro-fav-…, o da saída é o CNPJ):
formato válido, acurácia (natureza e mesma entidade), tempo total, passos por item, itens não resolvidos.
Item não resolvido ou ausente conta como erro nas duas acurácias.
"""
import json
import statistics
import sys
from datetime import datetime
from pathlib import Path

import sortear
from candidatos import carregar_corpus
from ferramentas import CATEGORIAS, CONFIANCAS

CAMPOS = {'id', 'chave', 'natureza_rastro', 'mesma_entidade_que', 'confianca', 'justificativa',
          'resolvido', 'motivo', 'passos', 'segundos'}
NR = 'nao_resolvido'


class GabaritoAlterado(Exception):
    pass


def pct(acertos, total):
    """Percentual com uma casa e vírgula, como no MEDICAO.md."""
    return '—' if not total else f'{100 * acertos / total:.1f}'.replace('.', ',') + '%'


def razao(a, b):
    return a / b if b else None


def carregar_gabarito(caminho=None, meta=None):
    caminho, meta = caminho or sortear.GABARITO, meta or sortear.META
    esperado = json.loads(Path(meta).read_text(encoding='utf-8'))['gabarito_sha256']
    atual = sortear.sha256(caminho)
    if atual != esperado:
        raise GabaritoAlterado(f'{Path(caminho).name} tem sha256 {atual}; o congelado é {esperado}')
    return [json.loads(l) for l in Path(caminho).read_text(encoding='utf-8').splitlines() if l.strip()]


def linha_valida(s):
    if not isinstance(s, dict) or set(s) != CAMPOS or not isinstance(s['resolvido'], bool):
        return False
    if s['resolvido']:
        mesma = s['mesma_entidade_que']
        return (s['natureza_rastro'] in CATEGORIAS and s['confianca'] in CONFIANCAS
                and (mesma is None or (isinstance(mesma, str) and len(mesma) == 14 and mesma.isdigit())))
    return s['natureza_rastro'] is None and bool(s['motivo'])


def ler_saida(caminho, chaves):
    """{chave: [linhas]} só das chaves do gabarito, mais contagem de linhas ilegíveis e fora do gabarito."""
    por_chave, ilegiveis, fora = {}, 0, 0
    for texto in Path(caminho).read_text(encoding='utf-8').splitlines():
        if not texto.strip():
            continue
        try:
            s = json.loads(texto)
            ch = s['chave']
        except (ValueError, TypeError, KeyError):
            ilegiveis += 1
            continue
        if ch in chaves:
            por_chave.setdefault(ch, []).append(s)
        else:
            fora += 1
    return por_chave, ilegiveis, fora


def medir(pasta, gabarito, corpus):
    pasta = Path(pasta)
    meta = json.loads((pasta / 'meta.json').read_text(encoding='utf-8'))
    texto = {it['chave']: it['campos'] for it in corpus}
    chaves = {g['chave'] for g in gabarito}
    por_chave, ilegiveis, fora = ler_saida(pasta / 'saida.jsonl', chaves)

    matriz = {c: dict.fromkeys(CATEGORIAS + (NR,), 0) for c in CATEGORIAS}
    por_conf = {c: {'suporte': 0, 'acertos': 0} for c in CONFIANCAS}
    motivos, itens, passos = {}, [], []
    validos = repetidas = 0
    for g in sorted(gabarito, key=lambda g: g['chave']):
        linhas = por_chave.get(g['chave'], [])
        s = linhas[0] if linhas else None
        repetidas += max(len(linhas) - 1, 0)
        valido = len(linhas) == 1 and linha_valida(s)
        validos += valido
        resolvido = bool(valido and s['resolvido'])
        saida = s['natureza_rastro'] if resolvido else None
        mesma = s['mesma_entidade_que'] if resolvido else None
        motivo = None if resolvido else ('ausente' if s is None else
                                         (s.get('motivo') if valido else 'formato_invalido'))
        if not resolvido:
            motivos[motivo] = motivos.get(motivo, 0) + 1
        if s is not None and isinstance(s.get('passos'), int):
            passos.append(s['passos'])
        acerto_nat = resolvido and saida == g['natureza_rastro']
        acerto_mesma = resolvido and mesma == g['mesma_entidade_que']
        matriz[g['natureza_rastro']][saida if resolvido else NR] += 1
        if resolvido:
            por_conf[s['confianca']]['suporte'] += 1
            por_conf[s['confianca']]['acertos'] += acerto_nat
        c = texto.get(g['chave'], {})
        itens.append({'chave': g['chave'], 'razao_social': c.get('razao_social'), 'natureza_fonte': c.get('natureza'),
                      'municipio': c.get('municipio_nome'), 'gabarito': g['natureza_rastro'],
                      'gabarito_mesma': g['mesma_entidade_que'], 'saida': saida, 'mesma': mesma,
                      'confianca': s.get('confianca') if resolvido else None,
                      'justificativa': s.get('justificativa') if resolvido else None,
                      'resolvido': resolvido, 'motivo': motivo, 'passos': s.get('passos') if s else None,
                      'acerto_natureza': acerto_nat, 'acerto_mesma': acerto_mesma})

    n = len(gabarito)
    resolvidos = sum(i['resolvido'] for i in itens)
    acertos_nat = sum(i['acerto_natureza'] for i in itens)
    positivos = [i for i in itens if i['gabarito_mesma'] is not None]
    por_cat = {}
    for cat in CATEGORIAS:
        suporte = sum(matriz[cat].values())
        previstos = sum(matriz[g][cat] for g in CATEGORIAS)
        acertos = matriz[cat][cat]
        por_cat[cat] = {'suporte': suporte, 'previstos': previstos, 'acertos': acertos,
                        'precisao': razao(acertos, previstos), 'revocacao': razao(acertos, suporte)}
    try:
        tempo = (datetime.fromisoformat(meta['fim']) - datetime.fromisoformat(meta['inicio'])).total_seconds()
    except (TypeError, ValueError, KeyError):
        tempo = None
    soma = sum(s[0]['segundos'] for s in por_chave.values() if isinstance(s[0].get('segundos'), (int, float)))
    return {
        'execucao': pasta.name, 'selecao': meta.get('itens'), 'quantidade': meta.get('quantidade'),
        'status': meta.get('status'), 'modelo': meta.get('modelo'), 'ollama_versao': meta.get('ollama_versao'), 'spec': meta.get('spec'),
        'temperature': meta.get('temperature'), 'seed': meta.get('seed'), 'num_ctx': meta.get('num_ctx'),
        'max_passos': meta.get('max_passos'), 'timeout_s': meta.get('timeout_s'), 'maquina': meta.get('maquina'),
        'sha256_execucao': meta.get('sha256'), 'n': n,
        'formato_valido': {'itens': validos, 'total': n},
        'linhas_ilegiveis': ilegiveis, 'linhas_repetidas': repetidas, 'linhas_fora_do_gabarito': fora,
        'acuracia_natureza': {'acertos': acertos_nat, 'total': n, 'resolvidos': resolvidos},
        'acuracia_mesma_entidade': {'acertos': sum(i['acerto_mesma'] for i in itens), 'total': n,
                                    'positivos': len(positivos), 'acertos_positivos': sum(i['acerto_mesma'] for i in positivos)},
        'tempo_total_s': tempo, 'soma_segundos_itens': round(soma, 2),
        'passos': {'media': statistics.mean(passos) if passos else None,
                   'mediana': statistics.median(passos) if passos else None, 'maximo': max(passos, default=None)},
        'nao_resolvidos': {'total': n - resolvidos, 'por_motivo': dict(sorted(motivos.items()))},
        'baseline_sempre_osc': {'acertos': sum(g['natureza_rastro'] == 'osc' for g in gabarito), 'total': n},
        'baseline_mesma_vazio': {'acertos': sum(g['mesma_entidade_que'] is None for g in gabarito), 'total': n},
        'por_categoria': por_cat, 'por_confianca': por_conf, 'matriz': matriz, 'itens': itens,
    }


def erro(i):
    return not (i['acerto_natureza'] and i['acerto_mesma'])


def escolher_erros(boa, pobre):
    """Regra fixada antes de ver a lista (audit 04-01): da execução boa, em ordem de chave, um erro por tipo
    (categoria, mesma entidade, não resolvido); tipo sem erro dá lugar ao próximo erro de categoria e depois a
    qualquer erro. Persistente: o primeiro errado nas duas, de preferência fora dos três."""
    itens = boa['itens']
    tipos = {'categoria': lambda i: i['resolvido'] and not i['acerto_natureza'],
             'mesma_entidade': lambda i: i['resolvido'] and not i['acerto_mesma'],
             'nao_resolvido': lambda i: not i['resolvido']}
    escolhidos, usados = [], set()
    for tipo, teste in tipos.items():
        for nome, t in ((tipo, teste), ('categoria', tipos['categoria']), ('erro', erro)):
            ch = next((i['chave'] for i in itens if t(i) and i['chave'] not in usados), None)
            if ch:
                escolhidos.append((tipo if nome == tipo else f'{nome} (no lugar de {tipo})', ch))
                usados.add(ch)
                break
    errados_pobre = {i['chave'] for i in pobre['itens'] if erro(i)}
    ambos = [i['chave'] for i in itens if erro(i) and i['chave'] in errados_pobre]
    persistente = next((c for c in ambos if c not in usados), ambos[0] if ambos else None)
    return escolhidos, persistente


def imprimir(m):
    print(f'{m["execucao"]} (spec {m["spec"]}, {m["modelo"]}, status {m["status"]})')
    print(f'  formato válido   {m["formato_valido"]["itens"]}/{m["n"]}')
    a = m['acuracia_natureza']
    print(f'  acurácia natureza {a["acertos"]}/{a["total"]} = {pct(a["acertos"], a["total"])}  '
          f'(baseline sempre osc {pct(m["baseline_sempre_osc"]["acertos"], m["n"])})')
    b = m['acuracia_mesma_entidade']
    print(f'  mesma entidade   {b["acertos"]}/{b["total"]} = {pct(b["acertos"], b["total"])}  '
          f'(baseline vazio {pct(m["baseline_mesma_vazio"]["acertos"], m["n"])}; positivos {b["acertos_positivos"]}/{b["positivos"]})')
    print(f'  tempo total      {m["tempo_total_s"]} s; passos média {m["passos"]["media"]}, máx {m["passos"]["maximo"]}')
    print(f'  não resolvidos   {m["nao_resolvidos"]["total"]} {m["nao_resolvidos"]["por_motivo"]}')


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print('uso: python medir.py execucoes/<nome>', file=sys.stderr)
        return 2
    pasta = Path(argv[0])
    if not (pasta / 'meta.json').exists() or not (pasta / 'saida.jsonl').exists():
        print(f'{pasta} não tem meta.json e saida.jsonl', file=sys.stderr)
        return 2
    try:
        gabarito = carregar_gabarito()
    except GabaritoAlterado as e:
        print(f'gabarito alterado, não meço: {e}', file=sys.stderr)
        return 2
    m = {'gabarito_sha256': sortear.sha256(sortear.GABARITO), **medir(pasta, gabarito, carregar_corpus())}
    if m['selecao'] != 'gabarito':
        print(f'aviso: a execução selecionou "{m["selecao"]}", não "gabarito"', file=sys.stderr)
    (pasta / 'medidas.json').write_text(json.dumps(m, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    imprimir(m)
    return 0


if __name__ == '__main__':
    sys.exit(main())
