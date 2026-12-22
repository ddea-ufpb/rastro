"""Os números das seções 4 e 5 do RELATORIO.md batem com os arquivos de onde saem (sem rede, sem modelo).

Rodar de modulos/ingestao/enriquecimento-favorecidos/:  python -m unittest discover -s tests
"""
import json
import sys
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

from medir import pct  # noqa: E402

RELATORIO = (AQUI / 'RELATORIO.md').read_text(encoding='utf-8')
META = AQUI / 'dados.meta.json'


def linha_da_tabela(rotulo):
    """Células da linha de tabela cujo primeiro campo é o rótulo."""
    for linha in RELATORIO.splitlines():
        celulas = [c.strip() for c in linha.strip().strip('|').split('|')]
        if celulas and celulas[0] == rotulo:
            return celulas[1:]
    raise AssertionError(f'linha "{rotulo}" não está no RELATORIO.md')


def numero(celula):
    return int(celula.replace(' ', '').split('(')[0])


@unittest.skipUnless(META.exists(), 'dados.meta.json não gerado')
class Entrega(unittest.TestCase):
    def test_contagens_batem_com_dados_meta(self):
        c = json.loads(META.read_text(encoding='utf-8'))['contagens']
        esperado = {'Linhas no `dados.jsonl`': c['total'], 'Natureza pelo parser': c['por_origem']['parser'],
                    'Natureza pelo modelo': c['por_origem']['modelo'], 'Resolvidos': c['resolvidos'],
                    'Com `revisar = true`': c['revisar']}
        esperado |= {f'Não resolvidos: `{m}`': n for m, n in c['nao_resolvidos_por_motivo'].items()}
        for rotulo, valor in esperado.items():
            with self.subTest(rotulo):
                self.assertEqual(numero(linha_da_tabela(rotulo)[0]), valor)
        # nenhum motivo antigo esquecido no relatório
        escritos = {l.split('`')[1] for l in RELATORIO.splitlines() if l.startswith('| Não resolvidos: `')}
        self.assertEqual(escritos, set(c['nao_resolvidos_por_motivo']))

    def test_carga_bate_com_dados(self):
        linhas = [json.loads(t) for t in (AQUI / 'dados.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual(numero(linha_da_tabela('`Favorecido`')[0]), len(linhas))
        self.assertEqual(numero(linha_da_tabela('`RegistroFavorecido`')[0]),
                         sum(l['campos']['quantidade_registros'] for l in linhas))
        self.assertEqual(numero(linha_da_tabela('Soma de `valor_centavos`')[0]),
                         sum(l['campos']['valor_total_centavos'] for l in linhas))


class Medicao(unittest.TestCase):
    def test_acuracias_batem_com_medidas(self):
        m = {s: json.loads((AQUI / 'execucoes' / f'gabarito-{s}' / 'medidas.json').read_text(encoding='utf-8'))
             for s in ('pobre', 'boa')}
        for rotulo, campo in (('Acurácia de natureza', 'acuracia_natureza'),
                              ('Acurácia de mesma entidade', 'acuracia_mesma_entidade')):
            celulas = linha_da_tabela(rotulo)
            for i, s in enumerate(('pobre', 'boa')):
                a = m[s][campo]
                with self.subTest(rotulo, spec=s):
                    self.assertEqual(celulas[i], f'{a["acertos"]}/{a["total"]} = {pct(a["acertos"], a["total"])}')
        nr = linha_da_tabela('Itens não resolvidos')
        self.assertEqual(nr[:2], [f'{m[s]["nao_resolvidos"]["total"]}/{m[s]["n"]}' for s in ('pobre', 'boa')])


if __name__ == '__main__':
    unittest.main()
