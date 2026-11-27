"""Testes do parser de natureza, da busca de candidatos e do sorteio/consolidação do gabarito.

Rodar de modulos/ingestao/enriquecimento-favorecidos/:  python -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from candidatos import buscar_semelhante, carregar_corpus, tokens  # noqa: E402
from regras_natureza import CATEGORIAS, ambiguas, categoria_por_parser  # noqa: E402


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


if __name__ == '__main__':
    unittest.main()
