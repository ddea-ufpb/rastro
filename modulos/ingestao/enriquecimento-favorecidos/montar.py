"""Monta o corpus enriquecido (dados.jsonl): parser nas não ambíguas, modelo nas ambíguas, sob a regra C4.

Trabalho 2, Etapa 2. Só lê arquivos: não chama o modelo. O corpus entra inteiro e sem alteração; cada linha
ganha os campos novos. Regra C4 (decidida em 2026-12-09 pela medição do MEDICAO.md): o modelo só sugere.
Todo item decidido pelo modelo leva revisar = true, e mesma_entidade_que nunca soma nem remove CNPJ.

Uso (desta pasta):
    python montar.py                      # execucoes/gabarito-boa + execucoes/ambiguas-resto-boa
    python montar.py --execucao execucoes/gabarito-boa    # só as 40; as 97 entram com motivo "ausente"

Recusa (código 2, nada gravado) execução que não esteja "concluida", com corpus, spec, código ou modelo
diferentes entre si ou do corpus atual.
"""
import argparse
import json
import sys
from pathlib import Path

import sortear
from candidatos import CORPUS, carregar_corpus
from medir import linha_valida
from regras_natureza import ambiguas, categoria_por_parser

AQUI = Path(__file__).resolve().parent
EXECUCOES = [AQUI / 'execucoes' / 'gabarito-boa', AQUI / 'execucoes' / 'ambiguas-resto-boa']
DADOS = AQUI / 'dados.jsonl'
META = AQUI / 'dados.meta.json'
ITENS_ACEITOS = {'ambiguas', 'gabarito', 'ambiguas_sem_gabarito'}
# Campos da execução que precisam ser iguais em todas, para as 137 serem uma execução só.
IGUAIS = ('modelo', 'ollama_versao', 'think', 'temperature', 'seed', 'num_ctx', 'max_passos', 'timeout_s', 'spec')
IGUAIS_SHA = ('spec', 'referencia', 'corpus', 'enriquecer.py', 'ferramentas.py')
NOVOS = ('natureza_rastro', 'origem_natureza', 'confianca', 'mesma_entidade_que', 'justificativa',
         'resolvido', 'motivo', 'revisar')
REGRA_C4 = ('O modelo só sugere: todo item decidido pelo modelo tem revisar = true e não vai para a tela sem revisão '
            'humana; a confiança do modelo não é filtro e mesma_entidade_que nunca soma nem remove CNPJ.')


class Recusa(Exception):
    pass


def conferir(metas, sha_corpus):
    """Recusa execuções que não podem ser juntadas numa só."""
    if not metas:
        raise Recusa('nenhuma execução')
    for pasta, m in metas:
        if m.get('status') != 'concluida':
            raise Recusa(f'{pasta}: status {m.get("status")!r}, esperado "concluida"')
        if m.get('itens') not in ITENS_ACEITOS:
            raise Recusa(f'{pasta}: itens {m.get("itens")!r} fora de {sorted(ITENS_ACEITOS)}')
        if m['sha256'].get('corpus') != sha_corpus:
            raise Recusa(f'{pasta}: sha256 do corpus difere do corpus atual')
    _, m0 = metas[0]
    for pasta, m in metas[1:]:
        dif = [c for c in IGUAIS if m.get(c) != m0.get(c)] + [f'sha256.{c}' for c in IGUAIS_SHA
                                                              if m['sha256'].get(c) != m0['sha256'].get(c)]
        if dif:
            raise Recusa(f'{pasta} difere de {metas[0][0]} em {", ".join(dif)}')


def ler_linhas(saidas):
    """{chave: linha} das saídas; chave repetida ou linha ilegível vira formato_invalido."""
    por_chave, invalidas = {}, set()
    for texto in saidas:
        try:
            s = json.loads(texto)
            ch = s['chave']
        except (ValueError, TypeError, KeyError):
            continue  # sem chave não há a que item atribuir; o item fica "ausente"
        if ch in por_chave or not linha_valida(s):
            invalidas.add(ch)
        por_chave[ch] = s
    return por_chave, invalidas


def enriquecer_item(item, por_chave, invalidas, ambiguo):
    novo = dict.fromkeys(NOVOS)
    if not ambiguo:
        novo.update(natureza_rastro=categoria_por_parser(item['campos']['natureza']), origem_natureza='parser',
                    resolvido=True, revisar=False)
        return {**item, **novo}
    novo.update(origem_natureza='modelo', resolvido=False, revisar=True)
    s = por_chave.get(item['chave'])
    if s is None:
        novo['motivo'] = 'ausente'
    elif item['chave'] in invalidas:
        novo['motivo'] = 'formato_invalido'
    else:
        novo.update({c: s[c] for c in ('natureza_rastro', 'confianca', 'mesma_entidade_que', 'justificativa',
                                       'resolvido', 'motivo')})
    return {**item, **novo}


def contar(linhas):
    def por(campo, ls):
        c = {}
        for l in ls:
            k = str(l[campo]) if l[campo] is not None else 'null'
            c[k] = c.get(k, 0) + 1
        return dict(sorted(c.items()))
    nr = [l for l in linhas if not l['resolvido']]
    return {'total': len(linhas), 'por_origem': por('origem_natureza', linhas),
            'por_natureza': por('natureza_rastro', linhas), 'resolvidos': len(linhas) - len(nr),
            'nao_resolvidos_por_motivo': por('motivo', nr), 'revisar': sum(l['revisar'] for l in linhas)}


def montar(corpus, saidas, metas, sha_corpus):
    """(linhas, contagens). saidas = textos das linhas de todas as execuções; metas = [(pasta, meta)]."""
    conferir(metas, sha_corpus)
    por_chave, invalidas = ler_linhas(saidas)
    amb = {it['chave'] for it in ambiguas(corpus)}
    linhas = [enriquecer_item(it, por_chave, invalidas, it['chave'] in amb)
              for it in sorted(corpus, key=lambda it: it['chave'])]
    return linhas, contar(linhas)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--execucao', type=Path, action='append', help='pasta de execução (repetível)')
    a = p.parse_args(argv)
    pastas = [x if x.is_absolute() else AQUI / x for x in a.execucao] if a.execucao else EXECUCOES

    corpus, sha_corpus = carregar_corpus(), sortear.sha256(CORPUS)
    try:
        metas, saidas = [], []
        for pasta in pastas:
            if not (pasta / 'meta.json').exists():
                raise Recusa(f'{pasta}: sem meta.json')
            metas.append((pasta.relative_to(AQUI).as_posix(), json.loads((pasta / 'meta.json').read_text(encoding='utf-8'))))
            saidas += [t for t in (pasta / 'saida.jsonl').read_text(encoding='utf-8').splitlines() if t.strip()]
        linhas, contagens = montar(corpus, saidas, metas, sha_corpus)
    except Recusa as e:
        print(f'recusado: {e}', file=sys.stderr)
        return 2

    DADOS.write_text(''.join(json.dumps(l, ensure_ascii=False) + '\n' for l in linhas), encoding='utf-8', newline='\n')
    m0 = metas[0][1]
    meta = {
        'gerado_por': {'script': 'montar.py', 'sha256': sortear.sha256(__file__)},
        'modelo': {c: m0.get(c) for c in IGUAIS},
        'execucoes': [{'pasta': nome, 'itens': m['itens'], 'quantidade': m['quantidade'],
                       'sha256_saida': sortear.sha256(AQUI / nome / 'saida.jsonl'),
                       'sha256_meta': sortear.sha256(AQUI / nome / 'meta.json')} for nome, m in metas],
        'sha256': {'corpus': sha_corpus, 'dados.jsonl': sortear.sha256(DADOS), **m0['sha256']},
        'contagens': contagens,
        'regra_c4': REGRA_C4,
    }
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(contagens, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
