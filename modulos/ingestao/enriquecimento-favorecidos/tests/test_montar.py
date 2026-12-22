"""Testes do montar.py com corpus e execuções sintéticos, sem rede e sem modelo; mais conferência do dados.jsonl real.

Rodar de modulos/ingestao/enriquecimento-favorecidos/:  python -m unittest discover -s tests
"""
import copy
import json
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

import montar  # noqa: E402
import sortear  # noqa: E402


def item(chave, natureza):
    return {'id': f'rastro-fav-{chave}', 'texto': f'ENTIDADE {chave}', 'chave': chave, 'fonte': 'bruto/x.csv:1',
            'coletado_em': '2026-11-22', 'campos': {'cnpj': chave, 'natureza': natureza, 'registros_favorecido': []}}


CORPUS = [item('00000000000001', 'Município'), item('00000000000002', 'Associação Privada'),
          item('00000000000003', 'Associação Privada'), item('00000000000004', 'Associação Privada'),
          item('00000000000005', 'Fundação Privada')]


def saida(chave, nat='osc', motivo=None, mesma=None):
    res = nat is not None
    return json.dumps({'id': chave, 'chave': chave, 'natureza_rastro': nat, 'confianca': 'alta' if res else None,
                       'mesma_entidade_que': mesma, 'justificativa': 'j' if res else None, 'resolvido': res,
                       'motivo': motivo, 'passos': 2, 'segundos': 1.0})


def meta(itens='gabarito', **over):
    m = {c: 'x' for c in montar.IGUAIS}
    m.update(status='concluida', itens=itens, quantidade=1, sha256={c: 'h' for c in montar.IGUAIS_SHA})
    m['sha256']['corpus'] = 'C'
    m.update(over)
    return m


SAIDAS = [saida('00000000000002', mesma='00000000000001'), saida('00000000000003', None, 'teto_de_passos'),
          '{"chave": "00000000000004", "natureza_rastro": "banana"}']


def montar_ok(saidas=SAIDAS, metas=None):
    metas = metas or [('a', meta()), ('b', meta('ambiguas_sem_gabarito'))]
    return montar.montar(CORPUS, saidas, metas, 'C')


class Montar(unittest.TestCase):
    def setUp(self):
        self.linhas, self.cont = montar_ok()
        self.por = {l['chave']: l for l in self.linhas}

    def test_parser(self):
        l = self.por['00000000000001']
        self.assertEqual((l['natureza_rastro'], l['origem_natureza'], l['resolvido'], l['revisar']),
                         ('prefeitura', 'parser', True, False))
        self.assertIsNone(l['confianca'])

    def test_modelo_resolvido_vira_sugestao(self):
        l = self.por['00000000000002']
        self.assertEqual((l['natureza_rastro'], l['origem_natureza'], l['revisar'], l['mesma_entidade_que']),
                         ('osc', 'modelo', True, '00000000000001'))

    def test_nao_resolvido_ausente_e_invalido(self):
        self.assertEqual(self.por['00000000000003']['motivo'], 'teto_de_passos')
        self.assertEqual(self.por['00000000000004']['motivo'], 'formato_invalido')
        self.assertEqual(self.por['00000000000005']['motivo'], 'ausente')
        for ch in ('00000000000003', '00000000000004', '00000000000005'):
            self.assertEqual((self.por[ch]['resolvido'], self.por[ch]['revisar'], self.por[ch]['natureza_rastro']),
                             (False, True, None))

    def test_chave_repetida_e_invalida(self):
        linhas, _ = montar_ok(SAIDAS + [saida('00000000000002', 'hospital')])
        self.assertEqual({l['chave']: l for l in linhas}['00000000000002']['motivo'], 'formato_invalido')

    def test_nenhum_item_some_e_corpus_intacto(self):
        original = copy.deepcopy(CORPUS)
        linhas, _ = montar_ok()
        self.assertEqual([l['chave'] for l in linhas], sorted(i['chave'] for i in CORPUS))
        for l, o in zip(linhas, sorted(original, key=lambda i: i['chave'])):
            self.assertEqual({k: l[k] for k in o}, o)
        self.assertEqual(CORPUS, original)

    def test_contagens(self):
        self.assertEqual(self.cont['total'], 5)
        self.assertEqual(self.cont['revisar'], 4)
        self.assertEqual(self.cont['nao_resolvidos_por_motivo'],
                         {'ausente': 1, 'formato_invalido': 1, 'teto_de_passos': 1})

    def test_recusas(self):
        casos = [[('a', meta(status='em_andamento'))], [('a', meta(itens='fumaca'))],
                 [('a', meta(sha256={**meta()['sha256'], 'corpus': 'OUTRO'}))],
                 [('a', meta()), ('b', meta(spec='pobre'))],
                 [('a', meta()), ('b', meta(sha256={**meta()['sha256'], 'enriquecer.py': 'z'}))], []]
        for metas in casos:
            with self.subTest(metas=metas), self.assertRaises(montar.Recusa):
                montar.montar(CORPUS, SAIDAS, metas, 'C')


@unittest.skipUnless(montar.DADOS.exists() and montar.META.exists(), 'dados.jsonl não gerado')
class DadosReais(unittest.TestCase):
    def test_dados_batem_com_meta(self):
        meta_ = json.loads(montar.META.read_text(encoding='utf-8'))
        linhas = [json.loads(t) for t in montar.DADOS.read_text(encoding='utf-8').splitlines()]
        self.assertEqual(sortear.sha256(montar.DADOS), meta_['sha256']['dados.jsonl'])
        self.assertEqual(len(linhas), 2353)
        self.assertEqual(len({l['chave'] for l in linhas}), 2353)
        modelo = [l for l in linhas if l['origem_natureza'] == 'modelo']
        self.assertEqual(len(modelo), 137)
        self.assertTrue(all(l['revisar'] for l in modelo))
        self.assertTrue(all(l['motivo'] for l in linhas if not l['resolvido']))
        self.assertEqual(meta_['contagens']['total'], 2353)


if __name__ == '__main__':
    unittest.main()
