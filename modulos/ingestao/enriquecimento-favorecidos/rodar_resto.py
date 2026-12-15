"""Roda a spec boa só nas ambíguas fora do gabarito (97 de 137).

As 40 do gabarito já foram feitas com a mesma spec, código e Ollama em execucoes/gabarito-boa;
o montar.py junta as duas. O enriquecer.py fica intacto (congelado em e2d1ba7): aqui só se troca
a seleção de itens e se marca no meta.json que a execução é o resto.
"""

import json
import sys

import enriquecer

SAIDA = enriquecer.AQUI / 'execucoes' / 'ambiguas-resto-boa'
_selecionar = enriquecer.selecionar


def resto(nome, corpus):
    gabarito = {it['chave'] for it in _selecionar('gabarito', corpus)}
    return [it for it in _selecionar('ambiguas', corpus) if it['chave'] not in gabarito]


def main():
    enriquecer.selecionar = resto
    codigo = enriquecer.main(['--spec', 'boa', '--itens', 'ambiguas', '--saida', str(SAIDA), '--timeout', '300'])
    meta_json = SAIDA / 'meta.json'
    if codigo != 2 and meta_json.exists():
        meta = json.loads(meta_json.read_text(encoding='utf-8'))
        meta['itens'] = 'ambiguas_sem_gabarito'
        meta['sha256']['rodar_resto.py'] = enriquecer.sortear.sha256(__file__)
        enriquecer.gravar_meta(meta_json, meta)
    return codigo


if __name__ == '__main__':
    sys.exit(main())
