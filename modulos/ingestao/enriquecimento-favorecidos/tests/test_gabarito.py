"""Testes do parser de natureza, da busca de candidatos e do sorteio/consolidação do gabarito.

Rodar de modulos/ingestao/enriquecimento-favorecidos/:  python -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from candidatos import buscar_semelhante, carregar_corpus, tokens  # noqa: E402
from regras_natureza import CATEGORIAS, ambiguas, categoria_por_parser  # noqa: E402
import sortear  # noqa: E402


def ent(cnpj, nome, municipio='SOUSA', natureza='Associação Privada'):
    return {'campos': {'cnpj': cnpj, 'cnpj_raiz': cnpj[:8], 'razao_social': nome, 'natureza': natureza,
                       'municipio_nome': municipio}}


class TestParser(unittest.TestCase):
    def test_corpus_real(self):
        corpus = carregar_corpus()
        for it in corpus:  # toda natureza resolvida: categoria válida ou None, nunca exceção
            cat = categoria_por_parser(it['campos']['natureza'])
            self.assertTrue(cat is None or cat in CATEGORIAS)
        self.assertEqual(len(ambiguas(corpus)), 137)

    def test_inequivocas_e_ambiguas(self):
        self.assertEqual(categoria_por_parser('Município'), 'prefeitura')
        self.assertEqual(categoria_por_parser('Sociedade Empresária Limitada'), 'empresa')
        self.assertIsNone(categoria_por_parser('Associação Privada'))
        self.assertIsNone(categoria_por_parser('Fundação Pública de Direito Público Municipal'))
        self.assertIsNone(categoria_por_parser(None))
        self.assertIsNone(categoria_por_parser('Natureza que nunca apareceu'))


class TestCandidatos(unittest.TestCase):
    def setUp(self):
        self.alvo = ent('11111111000101', 'CAMPINA GRANDE SECRETARIA DE ADMINISTRACAO', 'CAMPINA GRANDE')
        self.corpus = [
            self.alvo,
            ent('22222222000102', 'MUNICIPIO DE CAMPINA GRANDE', 'CAMPINA GRANDE', 'Município'),
            ent('11111111000282', 'CAMPINA GRANDE SECRETARIA DE ADMINISTRACAO', 'CAMPINA GRANDE'),  # mesma raiz: fora
            ent('33333333000103', 'MUNICIPIO DE CAMPINA GRANDE', 'SOUSA', 'Município'),  # outro município: fora
            ent('44444444000104', 'PADARIA DO ZE', 'CAMPINA GRANDE', 'Sociedade Empresária Limitada'),  # sem token comum
        ]

    def test_mesmo_municipio_raiz_diferente(self):
        c = buscar_semelhante(self.alvo, self.corpus)
        self.assertEqual([x['cnpj'] for x in c], ['22222222000102'])
        self.assertEqual(c, buscar_semelhante(self.alvo, self.corpus))  # determinístico

    def test_municipio_nulo(self):
        self.assertEqual(buscar_semelhante(ent('55555555000105', 'X', None), self.corpus), [])

    def test_tokens(self):
        self.assertEqual(tokens('Fundação de Saúde - PB'), {'FUNDACAO', 'SAUDE'})


class TestConsolidar(unittest.TestCase):
    """AC-4 e AC-6: consolida a planilha real reescrita como o Excel salvaria, em pasta temporária."""

    def setUp(self):
        import shutil
        import tempfile
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.orig = (sortear.PLANILHA, sortear.GABARITO, sortear.META)
        self.addCleanup(lambda: setattr(sortear, 'PLANILHA', self.orig[0]) or setattr(sortear, 'GABARITO', self.orig[1])
                        or setattr(sortear, 'META', self.orig[2]))
        self.linhas = sortear.ler_planilha()
        sortear.GABARITO, sortear.META = self.tmp / 'g.jsonl', self.tmp / 'm.json'
        shutil.copy(self.orig[2], sortear.META)

    def consolidar(self, mexe=lambda rs: None, enc='utf-8-sig', sep=';'):
        import csv
        import io
        import json
        rs = [dict(r) for r in self.linhas]
        mexe(rs)
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=list(rs[0]), delimiter=sep, lineterminator='\r\n')
        w.writeheader()
        w.writerows(rs)
        sortear.PLANILHA = self.tmp / 'p.csv'
        sortear.PLANILHA.write_bytes(buf.getvalue().encode(enc))
        sortear.consolidar()
        return [json.loads(x) for x in sortear.GABARITO.read_text(encoding='utf-8').splitlines()]

    def test_nota_com_aspas(self):
        g = self.consolidar(lambda rs: rs[0].update(nota='sem candidato "Estado"; marquei o 1o'))
        self.assertEqual(g[0]['nota'], 'sem candidato "Estado"; marquei o 1o')

    def test_salva_pelo_excel(self):
        def excel(rs):
            for r in rs:
                r['natureza_rastro'] = '  ' + r['natureza_rastro'].upper() + ' '
                r['cand1_cnpj'], r['chave'] = '8,9171E+12', '4,9E+15'
        base = self.consolidar()
        self.assertEqual(self.consolidar(excel, enc='cp1252', sep=','), base)

    def test_erros_com_linha(self):
        for mexe, msg in [(lambda rs: rs[4].update(natureza_rastro='orgao_municipal'), 'linha 6'),
                          (lambda rs: rs[9].update(natureza_rastro=''), 'linha 11'),
                          (lambda rs: rs[0].update(mesma_entidade_que='9'), 'linha 2')]:
            with self.assertRaises(SystemExit) as e:
                self.consolidar(mexe)
            self.assertIn(msg, str(e.exception))


if __name__ == '__main__':
    unittest.main()
