"""Testes do carregar.py (SQLite em pasta temporária, sem rede) e da cobertura do ESQUEMA.md.

Rodar de modulos/ingestao/enriquecimento-favorecidos/:  python -m unittest discover -s tests
"""
import json
import re
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

import carregar  # noqa: E402

DADOS = AQUI / 'dados.jsonl'
ESQUEMA = AQUI / 'ESQUEMA.md'


def linha(cnpj='11111111000101', origem='modelo', nat='osc', revisar=True, valores=(100, -20)):
    regs = [{'codigo_emenda': '202400000001', 'ano_mes': '202401', 'valor_centavos': v, 'fonte': f'b.csv:{cnpj}:{i}'}
            for i, v in enumerate(valores)]
    return {'id': f'rastro-fav-{cnpj}', 'chave': cnpj[:4], 'texto': 'X', 'fonte': 'b.csv:1', 'coletado_em': '2026-11-22',
            'campos': {'cnpj': cnpj, 'cnpj_raiz': cnpj[:8], 'razao_social': 'X', 'natureza': 'Associação Privada',
                       'uf': 'PB', 'municipio_nome': 'SOUSA', 'registros_favorecido': regs,
                       'quantidade_registros': len(regs), 'valor_total_centavos': sum(valores)},
            'natureza_rastro': nat, 'origem_natureza': origem, 'confianca': 'alta' if nat else None,
            'mesma_entidade_que': None, 'justificativa': None, 'resolvido': nat is not None,
            'motivo': None if nat else 'teto_de_passos', 'revisar': revisar}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.banco = self.dir / 'teste.db'

    def tearDown(self):
        self.tmp.cleanup()

    def escrever(self, linhas):
        p = self.dir / 'dados.jsonl'
        p.write_text(''.join(json.dumps(l, ensure_ascii=False) + '\n' for l in linhas), encoding='utf-8')
        return p

    def contar(self):
        con = sqlite3.connect(self.banco)
        try:
            return carregar.contagens(con)
        finally:
            con.close()


class Sintetico(Base):
    def test_carga_e_recarga(self):
        p = self.escrever([linha(), linha('22222222000102', 'parser', 'prefeitura', False, (5,))])
        self.assertEqual(carregar.main([str(p), '--banco', str(self.banco)]), 0)
        primeira = self.contar()
        self.assertEqual(carregar.main([str(p), '--banco', str(self.banco)]), 0)
        self.assertEqual(self.contar(), primeira)
        self.assertEqual(primeira, {'favorecidos': 2, 'registros': 3, 'valor_centavos': 85, 'revisar': 1})

    def test_linha_invalida_nao_grava_nada(self):
        casos = {
            'cnpj': linha('123'),
            'natureza': linha(nat='banana'),
            'valor': {**linha(), 'campos': {**linha()['campos'], 'valor_total_centavos': 80.0}},
            'revisar': linha(revisar=False),
            'soma': {**linha(), 'campos': {**linha()['campos'], 'valor_total_centavos': 1}},
        }
        for nome, ruim in casos.items():
            with self.subTest(nome):
                self.banco.unlink(missing_ok=True)
                p = self.escrever([linha('33333333000103'), ruim])
                self.assertEqual(carregar.main([str(p), '--banco', str(self.banco)]), 2)
                self.assertFalse(self.banco.exists())


@unittest.skipUnless(DADOS.exists(), 'dados.jsonl não gerado')
class Real(Base):
    def test_dados_reais_e_consulta_do_esquema(self):
        linhas = [json.loads(t) for t in DADOS.read_text(encoding='utf-8').splitlines()]
        self.assertIn(carregar.main([str(DADOS), '--banco', str(self.banco)]), (0,))
        c = self.contar()
        self.assertEqual(c['favorecidos'], 2353)
        self.assertEqual(c['registros'], sum(l['campos']['quantidade_registros'] for l in linhas))
        self.assertEqual(c['valor_centavos'], sum(l['campos']['valor_total_centavos'] for l in linhas))
        sql = re.search(r'```sql\n(.*?)```', ESQUEMA.read_text(encoding='utf-8'), re.S).group(1)
        con = sqlite3.connect(self.banco)
        try:
            for consulta in filter(str.strip, sql.split(';')):
                self.assertTrue(con.execute(consulta).fetchall())
        finally:
            con.close()

    def test_esquema_cobre_todo_campo(self):
        texto = ESQUEMA.read_text(encoding='utf-8')
        campos = set()
        for t in DADOS.read_text(encoding='utf-8').splitlines():
            l = json.loads(t)
            campos |= set(l) | set(l['campos'])
            for r in l['campos']['registros_favorecido']:
                campos |= set(r)
        faltam = sorted(c for c in campos if f'| `{c}` |' not in texto)
        self.assertEqual(faltam, [])


if __name__ == '__main__':
    unittest.main()
