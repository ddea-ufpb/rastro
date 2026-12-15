"""Testes do medir.py com gabarito e saídas sintéticos, sem rede e sem modelo.

Rodar de modulos/ingestao/enriquecimento-favorecidos/:  python -m unittest discover -s tests
"""
import json
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

import medir  # noqa: E402

GAB = [{'id': 'rastro-fav-11111111000101', 'chave': 'a1', 'natureza_rastro': 'osc', 'mesma_entidade_que': None},
       {'id': 'rastro-fav-22222222000102', 'chave': 'b2', 'natureza_rastro': 'osc', 'mesma_entidade_que': None},
       {'id': 'rastro-fav-33333333000103', 'chave': 'c3', 'natureza_rastro': 'prefeitura', 'mesma_entidade_que': '99999999000199'},
       {'id': 'rastro-fav-44444444000104', 'chave': 'd4', 'natureza_rastro': 'hospital', 'mesma_entidade_que': None}]
CORPUS = [{'chave': g['chave'], 'campos': {'razao_social': f'ENTIDADE {g["chave"]}', 'natureza': 'Associação Privada',
                                           'municipio_nome': 'SOUSA'}} for g in GAB]


def L(ch, nat=None, conf='alta', mesma=None, motivo=None, passos=2):
    """Linha de saida.jsonl; nat None = não resolvido. O id é o CNPJ, como no enriquecer.py."""
    ok = nat is not None
    return {'id': '12345678000199', 'chave': ch, 'natureza_rastro': nat, 'mesma_entidade_que': mesma if ok else None,
            'confianca': conf if ok else None, 'justificativa': 'x' if ok else None, 'resolvido': ok,
            'motivo': None if ok else (motivo or 'teto_de_passos'), 'passos': passos, 'segundos': 10.0}


CERTO = [L('a1', 'osc'), L('b2', 'osc'), L('c3', 'prefeitura', mesma='99999999000199'), L('d4', 'hospital')]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)

    def medir(self, linhas, nome='x', fim='2026-12-02T10:10:00-03:00'):
        pasta = self.tmp / nome
        pasta.mkdir()
        (pasta / 'saida.jsonl').write_text(
            ''.join((l if isinstance(l, str) else json.dumps(l)) + '\n' for l in linhas), encoding='utf-8')
        (pasta / 'meta.json').write_text(json.dumps({'itens': 'gabarito', 'quantidade': 4, 'status': 'concluida', 'spec': 'boa',
                                                     'inicio': '2026-12-02T10:00:00-03:00', 'fim': fim}), encoding='utf-8')
        return medir.medir(pasta, GAB, CORPUS)


class TestMedidas(Base):
    def test_tudo_certo(self):
        m = self.medir(CERTO)
        self.assertEqual(m['formato_valido'], {'itens': 4, 'total': 4})
        self.assertEqual(m['acuracia_natureza'], {'acertos': 4, 'total': 4, 'resolvidos': 4})
        self.assertEqual(m['acuracia_mesma_entidade'], {'acertos': 4, 'total': 4, 'positivos': 1, 'acertos_positivos': 1})
        self.assertEqual(m['nao_resolvidos'], {'total': 0, 'por_motivo': {}})
        self.assertEqual(m['tempo_total_s'], 600.0)
        self.assertEqual(m['passos'], {'media': 2, 'mediana': 2, 'maximo': 2})
        self.assertEqual(m['por_categoria']['osc'], {'suporte': 2, 'previstos': 2, 'acertos': 2, 'precisao': 1, 'revocacao': 1})

    def test_nao_resolvido_e_erro_nas_duas(self):
        m = self.medir([L('a1'), *CERTO[1:]])  # a1 não resolvido; gabarito de a1 tem mesma null
        self.assertEqual(m['acuracia_natureza']['acertos'], 3)
        self.assertEqual(m['acuracia_mesma_entidade']['acertos'], 3)  # o vazio do não resolvido não vira acerto
        self.assertEqual(m['formato_valido']['itens'], 4)
        self.assertEqual(m['nao_resolvidos'], {'total': 1, 'por_motivo': {'teto_de_passos': 1}})
        self.assertEqual(m['matriz']['osc'][medir.NR], 1)

    def test_ausente_quebrada_repetida_e_enum(self):
        m = self.medir(['{quebrado', CERTO[0], CERTO[0], L('c3', 'secretaria'), CERTO[3], L('zz', 'osc')])
        self.assertEqual(m['linhas_ilegiveis'], 1)
        self.assertEqual(m['linhas_repetidas'], 1)
        self.assertEqual(m['linhas_fora_do_gabarito'], 1)
        self.assertEqual(m['formato_valido']['itens'], 1)  # a1 repetida, b2 ausente, c3 fora do enum
        self.assertEqual(m['nao_resolvidos']['por_motivo'], {'ausente': 1, 'formato_invalido': 2})
        self.assertEqual(m['acuracia_natureza']['acertos'], 1)

    def test_juncao_pela_chave(self):
        m = self.medir(list(reversed(CERTO)))  # ids diferentes do gabarito e ordem trocada
        self.assertEqual(m['acuracia_natureza']['acertos'], 4)

    def test_matriz_e_categoria_vazia(self):
        m = self.medir([L('a1', 'outro'), *CERTO[1:]])
        self.assertEqual(set(m['matriz']), set(medir.CATEGORIAS))
        self.assertEqual(set(m['matriz']['osc']), set(medir.CATEGORIAS) | {medir.NR})
        self.assertEqual(m['matriz']['osc']['outro'], 1)
        self.assertIsNone(m['por_categoria']['consorcio']['precisao'])
        self.assertIsNone(m['por_categoria']['consorcio']['revocacao'])
        self.assertEqual(m['por_categoria']['outro']['precisao'], 0)

    def test_confianca(self):
        m = self.medir([L('a1', 'outro', conf='baixa'), *CERTO[1:]])
        self.assertEqual(m['por_confianca']['baixa'], {'suporte': 1, 'acertos': 0})
        self.assertEqual(m['por_confianca']['alta'], {'suporte': 3, 'acertos': 3})

    def test_meta_sem_fim(self):
        self.assertIsNone(self.medir(CERTO, fim=None)['tempo_total_s'])

    def test_pct(self):
        self.assertEqual(medir.pct(31, 40), '77,5%')
        self.assertEqual(medir.pct(0, 0), '—')


class TestGabaritoReal(unittest.TestCase):
    def test_baselines_do_gabarito(self):
        gab = medir.carregar_gabarito()
        self.assertEqual(len(gab), 40)
        m = {'osc': sum(g['natureza_rastro'] == 'osc' for g in gab), 'vazio': sum(g['mesma_entidade_que'] is None for g in gab)}
        self.assertEqual((medir.pct(m['osc'], 40), medir.pct(m['vazio'], 40)), ('77,5%', '85,0%'))

    def test_gabarito_alterado(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp)
        copia = tmp / 'g.jsonl'
        copia.write_bytes((AQUI / 'gabarito.jsonl').read_bytes() + b'\n')
        with self.assertRaises(medir.GabaritoAlterado):
            medir.carregar_gabarito(copia)


class TestEscolherErros(Base):
    def test_um_por_tipo_e_persistente(self):
        boa = self.medir([L('a1', 'outro'), L('b2', 'osc', mesma='99999999000199'), L('c3'), CERTO[3]], 'boa')
        pobre = self.medir([L('a1', 'outro'), *CERTO[1:]], 'pobre')
        escolhidos, persistente = medir.escolher_erros(boa, pobre)
        self.assertEqual(escolhidos, [('categoria', 'a1'), ('mesma_entidade', 'b2'), ('nao_resolvido', 'c3')])
        self.assertEqual(persistente, 'a1')  # único errado nas duas, mesmo já escolhido

    def test_tipo_faltando_usa_reserva(self):
        boa = self.medir([L('a1', 'outro'), L('b2', 'prefeitura'), *CERTO[2:]], 'boa')
        escolhidos, persistente = medir.escolher_erros(boa, self.medir(CERTO, 'pobre'))
        self.assertEqual(escolhidos, [('categoria', 'a1'), ('categoria (no lugar de mesma_entidade)', 'b2')])
        self.assertIsNone(persistente)


class TestIsolamento(unittest.TestCase):
    """AC-5: a medição lê o gabarito; o enriquecedor não."""

    def test_enriquecedor_nao_le_gabarito(self):
        for arq in ('enriquecer.py', 'ferramentas.py'):
            t = (AQUI / arq).read_text(encoding='utf-8')
            self.assertNotIn('gabarito.jsonl', t, arq)
            self.assertNotIn('rotular.csv', t, arq)

    def test_medir_nao_chama_enriquecedor(self):
        t = (AQUI / 'medir.py').read_text(encoding='utf-8')
        self.assertIsNone(re.search(r'^\s*(import|from)\s+(enriquecer|ferramentas\s+import\s+(executar|normalizar))', t, re.M))
        self.assertNotIn('urllib', t)


class TestMedicaoConfere(unittest.TestCase):
    """O MEDICAO.md não conta número que os medidas.json versionados não sustentam."""

    def test_numeros_e_erros_do_medicao(self):
        texto = (AQUI / 'MEDICAO.md').read_text(encoding='utf-8')
        m = {s: json.loads((AQUI / f'execucoes/gabarito-{s}/medidas.json').read_text(encoding='utf-8'))
             for s in ('pobre', 'boa')}
        for s, x in m.items():
            for chave in ('acuracia_natureza', 'acuracia_mesma_entidade'):
                a = x[chave]
                self.assertIn(f'{a["acertos"]}/{a["total"]} = {medir.pct(a["acertos"], a["total"])}', texto, (s, chave))
            nr = x['nao_resolvidos']
            self.assertIn(f'{nr["total"]}/{x["n"]}, todos por `teto_de_passos`', texto, s)
            self.assertEqual(set(nr['por_motivo']), {'teto_de_passos'}, s)
            self.assertIn(f'{x["formato_valido"]["itens"]}/{x["n"]}', texto, s)
            self.assertIn(f'{x["tempo_total_s"]:.0f} s', texto, s)
        n = m['boa']['n']
        self.assertIn(f'sempre `osc`: {m["boa"]["baseline_sempre_osc"]["acertos"]}/{n} = '
                      f'{medir.pct(m["boa"]["baseline_sempre_osc"]["acertos"], n)}', texto)
        self.assertIn(f'sempre vazio: {m["boa"]["baseline_mesma_vazio"]["acertos"]}/{n} = '
                      f'{medir.pct(m["boa"]["baseline_mesma_vazio"]["acertos"], n)}', texto)
        escolhidos, persistente = medir.escolher_erros(m['boa'], m['pobre'])
        for _, chave in escolhidos:
            self.assertIn(f'(`{chave}`)', texto)
        self.assertIn(f'## 7. Erro persistente (`{persistente}`)', texto)


if __name__ == '__main__':
    unittest.main()
