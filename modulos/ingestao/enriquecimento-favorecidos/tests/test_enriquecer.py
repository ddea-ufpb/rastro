"""Testes do enriquecedor com modelo falso (respostas roteirizadas), sem rede.

Rodar de modulos/ingestao/enriquecimento-favorecidos/:  python -m unittest discover -s tests
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

AQUI = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(AQUI))

import enriquecer  # noqa: E402
import ferramentas  # noqa: E402
from candidatos import carregar_corpus  # noqa: E402

ALVO = '11111111000101'
MUNICIPIO = '22222222000102'


def ent(cnpj, nome, municipio='CAMPINA GRANDE', natureza='Fundação Pública de Direito Público Municipal'):
    return {'id': f'rastro-fav-{cnpj}', 'chave': f'k{cnpj}',
            'campos': {'cnpj': cnpj, 'cnpj_raiz': cnpj[:8], 'razao_social': nome, 'natureza': natureza,
                       'uf': 'PB', 'municipio_nome': municipio}}


CORPUS = [ent(ALVO, 'FUNDO MUNICIPAL DE SAUDE DE CAMPINA GRANDE'),
          ent(MUNICIPIO, 'MUNICIPIO DE CAMPINA GRANDE', natureza='Município'),
          ent('33333333000103', 'ASSOCIACAO DOS AMIGOS DE SOUSA', 'SOUSA', 'Associação Privada')]
INDICE = {it['campos']['cnpj']: it for it in CORPUS}


def tc(nome, args):
    return {'function': {'name': nome, 'arguments': args}}


def resp(*chamadas, content=''):
    return {'message': {'role': 'assistant', 'content': content, 'tool_calls': list(chamadas)}, 'prompt_eval_count': 10}


REGISTRO_OK = tc('registrar', {'natureza_rastro': 'prefeitura', 'confianca': 'alta'})


def falso(*roteiro):
    """Modelo falso: devolve as respostas em ordem; uma exceção no roteiro é levantada."""
    fila = list(roteiro)
    historicos = []

    def chamar(historico, tools, timeout=None):
        historicos.append([dict(m) for m in historico])
        r = fila.pop(0)
        if isinstance(r, Exception):
            raise r
        return r
    chamar.historicos = historicos
    return chamar


def rodar(*roteiro, max_passos=6, spec='boa', item=None):
    chamar = falso(*roteiro)
    linha, traco = enriquecer.processar(item or CORPUS[0], ferramentas.carregar_spec(spec), chamar, max_passos, CORPUS, INDICE)
    return linha, traco, chamar


class TestContrato(unittest.TestCase):
    """AC-1, AC-2."""

    def test_tres_ferramentas_tipadas(self):
        for nome in ('pobre', 'boa'):
            ts = ferramentas.tools(ferramentas.carregar_spec(nome))
            self.assertEqual([t['function']['name'] for t in ts], ['consultar_naturezas', 'buscar_semelhante', 'registrar'])
            for t in ts:
                p = t['function']['parameters']
                self.assertEqual(t['type'], 'function')
                self.assertEqual(p['type'], 'object')
                self.assertIn('properties', p)
                self.assertIn('required', p)
        reg = ferramentas.SCHEMA['registrar']
        self.assertEqual(reg['required'], ['natureza_rastro', 'confianca'])
        self.assertEqual(len(reg['properties']['natureza_rastro']['enum']), 8)
        self.assertEqual(reg['properties']['confianca']['enum'], ['alta', 'media', 'baixa'])
        self.assertEqual(reg['properties']['mesma_entidade_que']['type'], 'string')
        self.assertEqual(reg['properties']['justificativa']['type'], 'string')

    def test_specs_mesmo_schema(self):
        pobre, boa = ferramentas.carregar_spec('pobre'), ferramentas.carregar_spec('boa')
        sem_desc = lambda s: [{**t['function'], 'description': None} for t in ferramentas.tools(s)]  # noqa: E731
        self.assertEqual(sem_desc(pobre), sem_desc(boa))
        self.assertEqual(set(pobre), set(boa))
        self.assertNotEqual(pobre['referencia'], boa['referencia'])
        for d in boa['descricoes'].values():
            self.assertRegex(d.lower(), r'\b(use|quando|antes)\b')

    def test_referencia_por_ferramenta(self):
        for nome in ('pobre', 'boa'):
            spec = ferramentas.carregar_spec(nome)
            texto = ferramentas.consultar_naturezas({'spec': spec}, {})
            self.assertEqual(texto, (AQUI / spec['referencia']).read_text(encoding='utf-8'))
            self.assertNotIn('orgao_estadual', spec['sistema'])  # categorias só pela ferramenta
            self.assertNotIn('desempate', spec['sistema'].lower().replace('regras de desempate', ''))

    def test_laco_entrega_referencia(self):
        linha, traco, chamar = rodar(resp(tc('consultar_naturezas', {})), resp(REGISTRO_OK))
        tool_msg = chamar.historicos[1][-1]
        self.assertEqual(tool_msg['role'], 'tool')
        self.assertIn('Desempate', tool_msg['content'])


class TestNormalizacao(unittest.TestCase):
    """AC-4."""
    ctx = ferramentas.contexto(ferramentas.carregar_spec('boa'), CORPUS[0], CORPUS, INDICE)

    def test_normalizar(self):
        a = ferramentas.normalizar('{"natureza_rastro": "  Orgao Estadual ", "confianca": "Média", '
                                   '"mesma_entidade_que": "22.222.222/0001-02", "justificativa": " x "}')
        self.assertEqual(a, {'natureza_rastro': 'orgao_estadual', 'confianca': 'media',
                             'mesma_entidade_que': MUNICIPIO, 'justificativa': 'x'})
        for nulo in ('', 'null', 'Nenhum', ' none ', None):
            self.assertIsNone(ferramentas.normalizar({'mesma_entidade_que': nulo})['mesma_entidade_que'])
        self.assertEqual(ferramentas.normalizar(None), {})
        self.assertEqual(ferramentas.normalizar({'cnpj': 8778276000107})['cnpj'], '08778276000107')
        for ruim in ('{quebrado', '[1, 2]', 3):
            with self.assertRaises(ferramentas.ErroFerramenta):
                ferramentas.normalizar(ruim)

    def test_registrar_valida(self):
        reg = lambda **k: ferramentas.registrar(self.ctx, ferramentas.normalizar(k))  # noqa: E731
        self.assertEqual(reg(natureza_rastro='PREFEITURA', confianca='alta', mesma_entidade_que=MUNICIPIO)['mesma_entidade_que'],
                         MUNICIPIO)
        for k in ({'natureza_rastro': 'orgao_municipal', 'confianca': 'alta'},
                  {'natureza_rastro': 'osc', 'confianca': 'certeza'},
                  {'confianca': 'alta'},
                  {'natureza_rastro': 'osc', 'confianca': 'alta', 'mesma_entidade_que': '33333333000103'}):
            with self.assertRaises(ferramentas.ErroFerramenta):
                reg(**k)

    def test_buscar_semelhante(self):
        achados = ferramentas.buscar_semelhante(self.ctx, {'cnpj': ALVO})
        self.assertEqual([c['cnpj'] for c in achados], [MUNICIPIO])
        for cnpj in ('99999999000199', '123', None):
            with self.assertRaises(ferramentas.ErroFerramenta):
                ferramentas.buscar_semelhante(self.ctx, {'cnpj': cnpj})

    def test_candidatos_do_item_nao_do_pedido(self):
        # pedir candidatos de outra entidade não amplia o que vale em mesma_entidade_que
        linha, traco, _ = rodar(resp(tc('buscar_semelhante', {'cnpj': '33333333000103'})),
                                resp(tc('registrar', {'natureza_rastro': 'prefeitura', 'confianca': 'alta',
                                                      'mesma_entidade_que': MUNICIPIO})))
        self.assertTrue(linha['resolvido'])
        self.assertEqual(linha['mesma_entidade_que'], MUNICIPIO)


class TestLaco(unittest.TestCase):
    """AC-3."""

    def test_registrar_valido_encerra(self):
        linha, traco, chamar = rodar(resp(REGISTRO_OK), resp(REGISTRO_OK))
        self.assertTrue(linha['resolvido'])
        self.assertEqual((linha['natureza_rastro'], linha['confianca'], linha['passos'], linha['motivo']),
                         ('prefeitura', 'alta', 1, None))
        self.assertEqual(len(chamar.historicos), 1)
        self.assertEqual((linha['id'], linha['chave']), (ALVO, f'k{ALVO}'))

    def test_teto(self):
        linha, traco, _ = rodar(*[resp(tc('consultar_naturezas', {}))] * 3, max_passos=3)
        self.assertFalse(linha['resolvido'])
        self.assertEqual((linha['motivo'], linha['passos'], linha['natureza_rastro']), ('teto_de_passos', 3, None))

    def test_ferramenta_fora_da_lista(self):
        with mock.patch.dict(ferramentas.FERRAMENTAS, {k: mock.Mock() for k in ferramentas.FERRAMENTAS}) as fs:
            linha, traco, chamar = rodar(*[resp(tc('os.system', {'cmd': 'rm -rf /'}))] * 2, max_passos=2)
            for f in fs.values():
                f.assert_not_called()
        self.assertEqual(linha['passos'], 2)
        self.assertIn('não existe', json.loads(chamar.historicos[1][-1]['content'])['erro'])
        self.assertIn('erro', traco['passos'][0]['chamadas'][0])

    def test_sem_tool_call(self):
        linha, traco, chamar = rodar(resp(content='acho que é prefeitura'), resp(REGISTRO_OK))
        self.assertEqual(linha['passos'], 2)
        self.assertEqual(chamar.historicos[1][-1], {'role': 'user', 'content': enriquecer.AVISO})
        self.assertEqual(traco['passos'][0]['sem_tool_call'], 'acho que é prefeitura')

    def test_argumentos_em_string_e_bagunçados(self):
        linha, _, _ = rodar(resp(tc('registrar', '{"natureza_rastro": " Prefeitura ", "confianca": "MEDIA", '
                                                 '"mesma_entidade_que": "22.222.222/0001-02"}')))
        self.assertEqual((linha['natureza_rastro'], linha['confianca'], linha['mesma_entidade_que']),
                         ('prefeitura', 'media', MUNICIPIO))

    def test_categoria_invalida_volta_como_erro(self):
        linha, traco, chamar = rodar(resp(tc('registrar', {'natureza_rastro': 'secretaria', 'confianca': 'alta'})),
                                     resp(REGISTRO_OK))
        self.assertTrue(linha['resolvido'])
        self.assertEqual(linha['passos'], 2)
        self.assertIn('secretaria', json.loads(chamar.historicos[1][-1]['content'])['erro'])

    def test_mesma_entidade_fora_dos_candidatos(self):
        linha, _, chamar = rodar(resp(tc('registrar', {'natureza_rastro': 'prefeitura', 'confianca': 'alta',
                                                       'mesma_entidade_que': '33333333000103'})), resp(REGISTRO_OK))
        self.assertIn('não é candidato', chamar.historicos[1][-1]['content'])
        self.assertIsNone(linha['mesma_entidade_que'])

    def test_erro_do_modelo(self):
        for exc in (TimeoutError('t'), OSError('conexão'), ValueError('json')):
            linha, traco, _ = rodar(exc)
            self.assertFalse(linha['resolvido'])
            self.assertEqual(linha['motivo'], f'erro_modelo: {type(exc).__name__}')

    def test_varias_tool_calls_registrar_primeiro(self):
        linha, traco, chamar = rodar(resp(REGISTRO_OK, tc('registrar', {'natureza_rastro': 'osc', 'confianca': 'baixa'})))
        self.assertEqual((linha['natureza_rastro'], linha['passos']), ('prefeitura', 1))
        self.assertTrue(traco['passos'][0]['chamadas'][1]['ignorada'])

    def test_varias_tool_calls_em_ordem(self):
        linha, traco, _ = rodar(resp(tc('consultar_naturezas', {}), tc('buscar_semelhante', {'cnpj': ALVO}), REGISTRO_OK))
        self.assertEqual(linha['passos'], 1)
        self.assertTrue(linha['resolvido'])
        self.assertEqual([c['ferramenta'] for c in traco['passos'][0]['chamadas']],
                         ['consultar_naturezas', 'buscar_semelhante', 'registrar'])


class TestExecucao(unittest.TestCase):
    """AC-5, AC-7: main() com modelo falso e Ollama simulado, no corpus real."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        p = mock.patch.object(enriquecer, 'verificar_ollama', return_value='0.0-teste')
        p.start()
        self.addCleanup(p.stop)

    def main(self, chamar, itens='fumaca', *extra):
        with mock.patch.object(enriquecer, 'chamar', chamar):
            return enriquecer.main(['--spec', 'boa', '--itens', itens, '--saida', str(self.tmp), *extra])

    def ler(self, nome):
        return [json.loads(x) for x in (self.tmp / nome).read_text(encoding='utf-8').splitlines()]

    def test_uma_linha_por_item(self):
        roteiro = [resp(REGISTRO_OK), resp(content='?'), resp(content='?'), OSError('x')]  # 1 resolve, 2 teto, 3 erro
        self.assertEqual(self.main(falso(*roteiro), 'fumaca', '--max-passos', '2'), 0)
        saida, traco = self.ler('saida.jsonl'), self.ler('traco.jsonl')
        self.assertEqual(len(saida), 3)
        self.assertEqual(len(traco), 3)
        self.assertEqual([s['motivo'] for s in saida], [None, 'teto_de_passos', 'erro_modelo: OSError'])
        campos = {'id', 'chave', 'natureza_rastro', 'mesma_entidade_que', 'confianca', 'justificativa',
                  'resolvido', 'motivo', 'passos', 'segundos'}
        for s in saida:
            self.assertEqual(set(s), campos)
            self.assertRegex(s['id'], r'^\d{14}$')
        meta = json.loads((self.tmp / 'meta.json').read_text(encoding='utf-8'))
        self.assertEqual((meta['status'], meta['itens_feitos'], meta['resolvidos']), ('concluida', 3, 1))
        self.assertEqual((meta['modelo'], meta['temperature'], meta['seed'], meta['num_ctx'], meta['think']),
                         ('qwen3:1.7b', 0, 42, 8192, False))
        for k in ('spec', 'referencia', 'corpus', 'enriquecer.py', 'ferramentas.py'):
            self.assertRegex(meta['sha256'][k], r'^[0-9a-f]{64}$')
        for k in ('processador', 'ram_gb', 'gpu'):
            self.assertIn(k, meta['maquina'])
        self.assertTrue(meta['inicio'] and meta['fim'])

    def test_recusa_sobrescrever(self):
        (self.tmp / 'saida.jsonl').write_text('antigo\n', encoding='utf-8')
        self.assertEqual(self.main(falso()), 2)
        self.assertEqual((self.tmp / 'saida.jsonl').read_text(encoding='utf-8'), 'antigo\n')
        self.assertFalse((self.tmp / 'meta.json').exists())
        self.assertEqual(self.main(falso(*[resp(REGISTRO_OK)] * 3), 'fumaca', '--sobrescrever'), 0)

    def test_aborta_apos_3_erros(self):
        self.assertEqual(self.main(falso(*[OSError('caiu')] * 3), 'gabarito'), 3)
        meta = json.loads((self.tmp / 'meta.json').read_text(encoding='utf-8'))
        self.assertEqual((meta['status'], meta['itens_feitos'], meta['quantidade']), ('abortada', 3, 40))
        self.assertEqual(len(self.ler('saida.jsonl')), 3)

    def test_precondicao(self):
        with mock.patch.object(enriquecer, 'verificar_ollama', side_effect=enriquecer.PreCondicao('sem modelo')):
            self.assertEqual(self.main(falso()), 2)
        self.assertFalse((self.tmp / 'saida.jsonl').exists())


class TestSelecaoEVazamento(unittest.TestCase):
    """AC-5 (seleção) e AC-8. Só este teste lê gabarito.jsonl; o enriquecedor não."""

    @classmethod
    def setUpClass(cls):
        cls.corpus = carregar_corpus()
        cls.gabarito = [json.loads(x) for x in (AQUI / 'gabarito.jsonl').read_text(encoding='utf-8').splitlines()]

    def test_selecoes(self):
        gab = enriquecer.selecionar('gabarito', self.corpus)
        self.assertEqual({it['id'] for it in gab}, {g['id'] for g in self.gabarito})
        self.assertEqual(len(enriquecer.selecionar('ambiguas', self.corpus)), 137)
        fum = enriquecer.selecionar('fumaca', self.corpus)
        self.assertEqual(len(fum), 3)
        self.assertFalse({it['id'] for it in fum} & {g['id'] for g in self.gabarito})
        self.assertNotIn('_candidatos', self.corpus[0])

    def test_sem_vazamento(self):
        nome = {it['id']: it['campos']['razao_social'] for it in self.corpus}
        norm = lambda s: ' '.join(ferramentas.sem_acento(s).upper().split())  # noqa: E731
        textos = {p.name: norm(p.read_text(encoding='utf-8'))
                  for d in ('referencias', 'specs') for p in sorted((AQUI / d).iterdir())}
        self.assertEqual(len(textos), 4)
        for g in self.gabarito:
            for arq, t in textos.items():
                self.assertNotIn(norm(nome[g['id']]), t, arq)


if __name__ == '__main__':
    unittest.main()
